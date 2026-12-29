"""Application wiring: chooses the extractor, then runs the pipeline.

This is the only place that decides between the LLM reader and the static
fallback, which keeps :mod:`twtrust_catalogue.core` free of any dependency on
the network or the ``llm`` package.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from .core.config import ScanConfig
from .core.exceptions import CatalogueError
from .core.extractor import AttributeExtractor, StaticExtractor
from .core.hi_orchestrator import HiOrchestrator, HiResult
from .core.orchestrator import ScanOrchestrator, ScanResult
from .core.preflight import ensure_target
from .core.rules import load_ruleset


def build_extractor(config: ScanConfig) -> AttributeExtractor:
    if not config.use_llm:
        return StaticExtractor(load_ruleset())
    from .llm.client import LlmClient
    from .llm.extractor import LlmExtractor

    client = LlmClient(config.llm)
    client.ping()  # fail fast instead of burning the 300 s budget
    return LlmExtractor(client)


def run_scan(
    config: ScanConfig, *, extractor: AttributeExtractor | None = None
) -> ScanResult | None:
    if not config.is_active:
        return None
    if extractor is None:
        # Validate the target before contacting a model, so a bad path reports
        # AC-18/AC-19 rather than an endpoint error.
        ensure_target(config.target)
        extractor = build_extractor(config)
    return ScanOrchestrator(config, extractor=extractor).run()


def new_scan_instance_id(moment: datetime | None = None) -> str:
    """Ruling H10: the system generates the scan instance identifier."""
    moment = moment or datetime.now()
    return "SCAN-" + moment.strftime("%Y%m%d-%H%M%S")


@dataclass(frozen=True)
class HandOff:
    scan_instance_identifier: str
    cataloguing: ScanResult | None
    assessment: HiResult | None


def run_scan_with_assessment(
    config: ScanConfig,
    *,
    extractor: AttributeExtractor | None = None,
    scan_instance_id: str | None = None,
    cataloguing: Callable[[ScanConfig], ScanResult | None] | None = None,
) -> HandOff | None:
    """Cataloguing, then the human-involvement assessment on every exit (ruling H1).

    If cataloguing failed, the assessment still runs in standalone mode with a warning,
    and then the original cataloguing error is raised so exit codes are unchanged.
    ``cataloguing`` lets a front door pass the function it wants to run; the default is
    :func:`run_scan`.
    """
    if not config.is_active:
        return None
    scan_id = scan_instance_id or new_scan_instance_id()
    run_cataloguing = cataloguing or (lambda cfg: run_scan(cfg, extractor=extractor))

    cataloguing_result: ScanResult | None = None
    failure: Exception | None = None
    try:
        cataloguing_result = run_cataloguing(config)
    except Exception as exc:  # re-raised below, after the hand-off
        failure = exc

    try:
        assessment = HiOrchestrator(
            config,
            scan_instance_id=scan_id,
            cataloguing_report=cataloguing_result.json_path if cataloguing_result else None,
            expect_report=True,
        ).run()
    except CatalogueError:
        if failure is None:
            raise
        assessment = None  # the cataloguing failure is the one the caller must see

    if failure is not None:
        raise failure
    return HandOff(scan_id, cataloguing_result, assessment)


def run_standalone_assessment(
    config: ScanConfig, *, scan_instance_id: str | None = None
) -> HiResult | None:
    """Manual start (AC-15 in the spec): new scan instance, no cataloguing report."""
    if not config.is_active:
        return None
    return HiOrchestrator(
        config,
        scan_instance_id=scan_instance_id or new_scan_instance_id(),
        cataloguing_report=None,
        expect_report=False,
    ).run()
