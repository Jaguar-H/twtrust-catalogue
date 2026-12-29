"""The scan pipeline: preflight -> lock -> inspect -> records -> report.

Pure orchestration. It never prints, never builds a network client, and never
decides which extractor to use: the caller injects one. Front doors wire the LLM
extractor in :mod:`twtrust_catalogue.app`.

Ordering is load bearing and follows ``plan/03-solutioning/execution-and-trigger-flow.md``:

* activation gate first (AC-17),
* target preflight before any traversal (AC-18/19),
* output-folder creation and write probe *after* inspection (AC-20),
* one deadline covering inspection and both writes (AC-08/R7).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import messages as m
from .config import ScanConfig
from .exceptions import ScanTimeout
from .extractor import FIELD_KEYS, Extraction, StaticExtractor
from .ids import AgentIdSequence, WarningIdSequence
from .lock import ScanLock
from .preflight import ensure_target
from .reporter import (
    ensure_output_dir,
    probe_writable,
    render_json,
    render_markdown,
    resolve_prefix,
    write_pair,
)
from .rules import load_ruleset
from .scanner import FileRef, read_text, should_extract, syntax_error, walk
from .schemas import AgentRecord, AuditReport, WarningRecord
from .timestamps import display_timestamp, duration_seconds

EXTRACT_BATCH = 4


@dataclass
class ScanResult:
    report: AuditReport
    json_path: Path
    markdown_path: Path
    reader: str


class Deadline:
    def __init__(self, limit: float, clock: Callable[[], float], started: float) -> None:
        self._limit = limit
        self._clock = clock
        self._started = started

    def check(self) -> None:
        if self._clock() - self._started > self._limit:
            raise ScanTimeout(self._limit)

    def elapsed(self) -> float:
        return self._clock() - self._started


class ScanOrchestrator:
    def __init__(
        self,
        config: ScanConfig,
        *,
        extractor=None,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], datetime] = datetime.now,
    ) -> None:
        self._config = config
        self._extractor = extractor if extractor is not None else StaticExtractor()
        self._clock = clock
        self._sleep = sleep
        self._now = now

    # ------------------------------------------------------------------
    def run(self) -> ScanResult | None:
        """Run one scan. Returns ``None`` when the agent is inactive (AC-17)."""
        if not self._config.is_active:
            return None

        started = self._clock()
        start_moment = self._now()
        deadline = Deadline(self._config.timeout, self._clock, started)

        ensure_target(self._config.target)

        with ScanLock(self._config.target):
            rules = load_ruleset()
            output_dir = self._config.output_dir

            unreadable: list[str] = []
            malformed: list[str] = []
            entries: list[tuple[FileRef, str]] = []

            for ref in walk(
                self._config.target, rules, exclude=(output_dir,), include_sources=True
            ):
                deadline.check()
                try:
                    text = read_text(ref)
                except OSError:
                    unreadable.append(ref.rel)
                    continue
                if not should_extract(ref, text, rules):
                    continue
                if syntax_error(ref, text) is not None:
                    malformed.append(ref.rel)
                    continue
                entries.append((ref, text))

            extracted = self._extract(entries, deadline)

            agents, warnings = self._build_records(extracted, unreadable, malformed, start_moment)
            deadline.check()
            elapsed = duration_seconds(deadline.elapsed())

            output = ensure_output_dir(output_dir)
            probe_writable(output)
            moment, prefix = resolve_prefix(output, start_moment, sleep=self._sleep)

            report = AuditReport(
                scan_timestamp=display_timestamp(moment),
                report_file_name_prefix=prefix,
                target_codebase_identifier=self._config.target_identifier,
                scan_duration_seconds=elapsed,
                agents=agents,
                warnings=warnings,
            )
            json_text = render_json(report)
            markdown_text = render_markdown(report)
            json_path, markdown_path = write_pair(
                output, prefix, json_text, markdown_text, deadline_check=deadline.check
            )
        return ScanResult(
            report=report,
            json_path=json_path,
            markdown_path=markdown_path,
            reader=getattr(self._extractor, "label", "static"),
        )

    # ------------------------------------------------------------------
    def _extract(
        self, entries: list[tuple[FileRef, str]], deadline: Deadline
    ) -> list[tuple[FileRef, Extraction | None]]:
        label = getattr(self._extractor, "label", "static")
        if label == "llm" and len(entries) > 1:
            return self._extract_parallel(entries, deadline)
        results: list[tuple[FileRef, Extraction | None]] = []
        for ref, text in entries:
            deadline.check()
            results.append((ref, self._extractor.extract(ref, text)))
        return results

    def _extract_parallel(
        self, entries: list[tuple[FileRef, str]], deadline: Deadline
    ) -> list[tuple[FileRef, Extraction | None]]:
        """Bounded concurrency with deterministic ordering of the results."""
        results: list[tuple[FileRef, Extraction | None]] = []
        with ThreadPoolExecutor(max_workers=EXTRACT_BATCH) as pool:
            for index in range(0, len(entries), EXTRACT_BATCH):
                deadline.check()
                batch = entries[index : index + EXTRACT_BATCH]
                futures = [pool.submit(self._extractor.extract, ref, text) for ref, text in batch]
                for (ref, _text), future in zip(batch, futures, strict=True):
                    results.append((ref, future.result()))
        return results

    # ------------------------------------------------------------------
    def _build_records(
        self,
        extracted: list[tuple[FileRef, Extraction | None]],
        unreadable: list[str],
        malformed: list[str],
        start_moment: datetime,
    ) -> tuple[list[AgentRecord], list[WarningRecord]]:
        scan_timestamp = display_timestamp(start_moment)
        agent_ids = AgentIdSequence()
        warning_ids = WarningIdSequence()

        agents: list[AgentRecord] = []
        incomplete: list[tuple[str, str, str]] = []

        for ref, extraction in extracted:
            if extraction is None or not extraction.is_agent:
                continue
            identified = agent_ids.next()
            values: dict[str, str] = {}
            for attribute in FIELD_KEYS:
                proposal = extraction.fields.get(attribute)
                label = m.FIELD_TO_ATTRIBUTE[attribute]
                if proposal is None:
                    values[attribute] = m.NOT_DETERMINED
                    incomplete.append((ref.rel, label, m.WARNING_MESSAGES[label]))
                else:
                    values[attribute] = proposal.value
            agents.append(
                AgentRecord(
                    unique_agent_identifier=identified,
                    agent_name=values["name"],
                    scope=values["scope"],
                    data_consumed=values["data_consumed"],
                    output=values["output"],
                    source_file_location=ref.rel,
                    scan_timestamp=scan_timestamp,
                )
            )

        warnings: list[WarningRecord] = []
        for rel in sorted(set(unreadable)):
            warnings.append(
                WarningRecord(
                    warning_identifier=warning_ids.next(),
                    warning_category=m.CAT_UNREADABLE,
                    source_file_location=rel,
                    affected_attribute="",
                    warning_message=m.WARNING_MESSAGE_UNREADABLE,
                )
            )
        for rel in sorted(set(malformed)):
            warnings.append(
                WarningRecord(
                    warning_identifier=warning_ids.next(),
                    warning_category=m.CAT_MALFORMED,
                    source_file_location=rel,
                    affected_attribute="",
                    warning_message=m.WARNING_MESSAGE_MALFORMED,
                )
            )
        for rel, label, message in incomplete:
            warnings.append(
                WarningRecord(
                    warning_identifier=warning_ids.next(),
                    warning_category=m.CAT_INCOMPLETE,
                    source_file_location=rel,
                    affected_attribute=label,
                    warning_message=message,
                )
            )
        return agents, warnings
