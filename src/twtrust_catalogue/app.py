"""Application wiring: chooses the extractor, then runs the pipeline.

This is the only place that decides between the LLM reader and the static
fallback, which keeps :mod:`twtrust_catalogue.core` free of any dependency on
the network or the ``llm`` package.
"""

from __future__ import annotations

from .core.config import ScanConfig
from .core.extractor import AttributeExtractor, StaticExtractor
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
