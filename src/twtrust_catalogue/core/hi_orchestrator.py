"""The human-involvement pipeline: activation -> target check -> link -> survey -> report.

Like the cataloguing orchestrator, this module never builds a network client and never
prints. The scan instance identifier is created by the caller (the wiring layer), so the
same identifier can be shared with the cataloguing run (ruling H10).

Still to come in later stories: the 300-second deadline and the lock with its own name
(stories 3, rulings H4 and H7).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .config import ScanConfig
from .exceptions import ReportCollision
from .hi_assess import build_report, read_catalogue, survey
from .hi_models import HiReport
from .hi_render import render_json, render_markdown
from .hi_rules import load_hi_rules
from .preflight import ensure_target
from .reporter import ensure_output_dir, probe_writable, write_pair
from .timestamps import display_timestamp, duration_seconds, filename_timestamp

PREFIX_STEM = "gdpr_human_involvement_audit"


@dataclass(frozen=True)
class HiResult:
    report: HiReport
    json_path: Path
    markdown_path: Path
    scan_instance_identifier: str


def _prefix_for(moment: datetime) -> str:
    return f"{PREFIX_STEM}_{filename_timestamp(moment)}"


class HiOrchestrator:
    def __init__(
        self,
        config: ScanConfig,
        *,
        scan_instance_id: str,
        cataloguing_report: Path | None = None,
        expect_report: bool = False,
        clock: Callable[[], float] = time.monotonic,
        now: Callable[[], datetime] = datetime.now,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._config = config
        self._scan_instance_id = scan_instance_id
        self._report = cataloguing_report
        self._expect_report = expect_report
        self._clock = clock
        self._now = now
        self._sleep = sleep

    def run(self) -> HiResult | None:
        """Run one assessment. Returns ``None`` when the agent is inactive."""
        if not self._config.is_active:
            return None

        started = self._clock()
        start_moment = self._now()
        ensure_target(self._config.target)

        link = read_catalogue(self._report, expect_report=self._expect_report)
        rules = load_hi_rules()
        output = self._config.output_dir
        survey_result = survey(self._config.target, rules, exclude=(output,))
        elapsed = duration_seconds(self._clock() - started)

        out = ensure_output_dir(output)
        probe_writable(out)
        moment, prefix = self._resolve_prefix(out, start_moment)

        report = build_report(
            survey_result=survey_result,
            link=link,
            scan_instance_id=self._scan_instance_id,
            assessment_timestamp=display_timestamp(moment),
            file_name_prefix=prefix,
            target_identifier=self._config.target_identifier,
            duration_seconds=elapsed,
        )
        json_path, markdown_path = write_pair(
            out, prefix, render_json(report), render_markdown(report)
        )
        return HiResult(
            report=report,
            json_path=json_path,
            markdown_path=markdown_path,
            scan_instance_identifier=self._scan_instance_id,
        )

    def _resolve_prefix(self, output: Path, moment: datetime) -> tuple[datetime, str]:
        """Never overwrite: wait for the next wall-clock second, as the cataloguing agent does."""
        waited = 0.0
        while True:
            prefix = _prefix_for(moment)
            if not (output / f"{prefix}.json").exists() and not (output / f"{prefix}.md").exists():
                return moment, prefix
            if waited >= 5.0:
                raise ReportCollision()
            self._sleep(0.05)
            waited += 0.05
            moment = self._now()
