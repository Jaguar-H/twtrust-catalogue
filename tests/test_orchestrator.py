"""End-to-end pipeline behaviour (AC-01..AC-24)."""

from __future__ import annotations

import hashlib
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest

from tests.conftest import FakeExtractor, extraction
from twtrust_catalogue.app import run_scan
from twtrust_catalogue.core import messages as m
from twtrust_catalogue.core import orchestrator as orchestrator_module
from twtrust_catalogue.core import reporter
from twtrust_catalogue.core.config import ScanConfig
from twtrust_catalogue.core.exceptions import (
    JsonReportWriteFailed,
    ScanConcurrent,
    ScanTimeout,
    TargetNotFound,
)
from twtrust_catalogue.core.extractor import StaticExtractor
from twtrust_catalogue.core.lock import ScanLock
from twtrust_catalogue.core.orchestrator import ScanOrchestrator
from twtrust_catalogue.core.scanner import FileRef


def tree_digest(root: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        digest.update(path.relative_to(root).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def pairs(output: Path) -> list[Path]:
    return sorted(p for p in output.iterdir() if p.is_file())


# ---------------------------------------------------------------------------
# activation and preflight
# ---------------------------------------------------------------------------
def test_inactive_scan_reads_and_writes_nothing(tmp_path, fixture_tree):
    target = fixture_tree("complete-scan")
    output = tmp_path / "out"
    config = ScanConfig(
        target=target,
        output=output,
        activation_setting=False,
        activation_command=False,
    )
    assert run_scan(config) is None
    assert not output.exists()


def test_missing_target_aborts(tmp_path, config_for):
    config = config_for(tmp_path / "nope")
    with pytest.raises(TargetNotFound):
        run_scan(config)
    assert not (tmp_path / "out").exists()


def test_concurrent_scan_is_rejected_then_allowed(tmp_path, fixture_tree, config_for):
    target = fixture_tree("complete-scan")
    config = config_for(target)
    lock = ScanLock(target)
    lock.acquire()
    try:
        with pytest.raises(ScanConcurrent):
            run_scan(config)
    finally:
        lock.release()
    result = run_scan(config)
    assert result is not None
    assert len(pairs(tmp_path / "out")) == 2


# ---------------------------------------------------------------------------
# happy path
# ---------------------------------------------------------------------------
def test_complete_scan_produces_a_matching_pair(tmp_path, fixture_tree, config_for):
    target = fixture_tree("complete-scan")
    result = run_scan(config_for(target))

    assert result is not None
    report = result.report
    assert report.total_agents_discovered == 3
    assert report.warning_count == 4
    assert report.scan_status == m.STR_STATUS_WARNINGS
    assert [a.unique_agent_identifier for a in report.agents] == [
        "PC-AGT-001",
        "PC-AGT-002",
        "PC-AGT-003",
    ]
    assert [w.warning_identifier for w in report.warnings] == [
        "WARN-001",
        "WARN-002",
        "WARN-003",
        "WARN-004",
    ]
    # AC-13 style warning text comes from section 4.2, not the AC back-end line.
    assert {w.warning_message for w in report.warnings} == {
        m.WARNING_MESSAGES[m.ATTR_DATA_CONSUMED],
        m.WARNING_MESSAGES[m.ATTR_OUTPUT],
    }

    for agent in report.agents:
        assert not Path(agent.source_file_location).is_absolute()

    assert result.json_path.exists() and result.markdown_path.exists()
    assert result.json_path.stem == result.markdown_path.stem
    assert re.fullmatch(r"agent_catalogue_audit_\d{8}_\d{6}", result.json_path.stem)


def test_json_and_markdown_carry_the_same_data(tmp_path, fixture_tree, config_for):
    result = run_scan(config_for(fixture_tree("complete-scan")))
    assert result is not None
    payload = json.loads(result.json_path.read_text(encoding="utf-8"))
    sections = parse_markdown(result.markdown_path.read_text(encoding="utf-8"))

    agent_rows = sections["Discovered agents"][1:]  # drop the header row
    assert len(agent_rows) == payload["totalAgentsDiscovered"]
    for row, agent in zip(agent_rows, payload["agents"], strict=True):
        assert row[0] == agent["uniqueAgentIdentifier"]
        assert row[1] == agent["agentName"]
        assert row[2] == agent["scope"]
        assert row[3] == agent["dataConsumed"]
        assert row[4] == agent["output"]
        assert row[5] == agent["sourceFileLocation"]
        assert row[6] == agent["scanTimestamp"]

    warning_rows = sections["Warnings"][1:]
    assert len(warning_rows) == payload["warningCount"]
    for row, warning in zip(warning_rows, payload["warnings"], strict=True):
        assert row[0] == warning["warningIdentifier"]
        assert row[1] == warning["warningCategory"]
        assert row[2] == warning["sourceFileLocation"]
        assert row[3] == warning["affectedAttribute"]
        assert row[4] == warning["warningMessage"]


def test_zero_agents_uses_the_informational_notice(tmp_path, fixture_tree, config_for):
    result = run_scan(config_for(fixture_tree("zero-agents")))
    assert result is not None
    report = result.report
    assert report.total_agents_discovered == 0
    assert report.scan_status == m.STR_STATUS_COMPLETED
    assert report.informational_notice == m.UI_ZERO_AGENTS
    assert len(pairs(tmp_path / "out")) == 2


def test_target_is_not_modified(tmp_path, fixture_tree, config_for):
    target = fixture_tree("complete-scan")
    before = tree_digest(target)
    run_scan(config_for(target))
    assert tree_digest(target) == before


def test_rescan_ignores_previous_reports(tmp_path, monkeypatch, fixture_tree, config_for):
    """Changing output folders must not send earlier reports to the reader."""
    monkeypatch.chdir(tmp_path)
    target = Path(fixture_tree("ambiguous-desk").name)
    expected = [
        "src/archive.rs",
        "src/browser.py",
        "src/lookup.go",
        "src/notes.js",
        "src/priority.py",
        "src/routing.ts",
        "src/support.py",
    ]
    for output in (None, target / "custom"):
        fake = FakeExtractor()
        config = config_for(target, output=output, use_llm=True)
        assert ScanOrchestrator(config, extractor=fake).run() is not None
        assert sorted(fake.seen) == expected


def test_second_run_retains_the_first_pair(tmp_path, fixture_tree, config_for):
    target = fixture_tree("complete-scan")
    output = tmp_path / "out"
    first = run_scan(config_for(target))
    assert first is not None
    first_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in pairs(output)}

    second = run_scan(config_for(target))
    assert second is not None
    assert second.json_path != first.json_path
    for name, digest in first_hashes.items():
        assert hashlib.sha256((output / name).read_bytes()).hexdigest() == digest
    assert len(pairs(output)) == 4


def test_duration_has_two_decimals_and_stays_within_budget(tmp_path, fixture_tree, config_for):
    result = run_scan(config_for(fixture_tree("complete-scan")))
    assert result is not None
    raw = result.json_path.read_text(encoding="utf-8")
    assert re.search(r'"scanDurationSeconds": \d+\.\d{2}', raw)
    assert result.report.scan_duration_seconds <= Decimal("300.00")


# ---------------------------------------------------------------------------
# alternate paths
# ---------------------------------------------------------------------------
def test_malformed_file_is_skipped_with_a_warning(tmp_path, fixture_tree, config_for):
    result = run_scan(config_for(fixture_tree("malformed")))
    assert result is not None
    categories = {w.warning_category for w in result.report.warnings}
    assert m.CAT_MALFORMED in categories
    malformed = [w for w in result.report.warnings if w.warning_category == m.CAT_MALFORMED]
    assert [w.source_file_location for w in malformed] == ["agents/broken_agent.py"]
    assert malformed[0].affected_attribute == ""
    assert malformed[0].warning_message == m.WARNING_MESSAGE_MALFORMED
    # the valid agent in the same folder is still catalogued
    assert result.report.total_agents_discovered == 1


def test_unreadable_file_is_skipped_with_a_warning(
    tmp_path, fixture_tree, config_for, monkeypatch
):
    target = fixture_tree("complete-scan")
    original = orchestrator_module.read_text

    def flaky(ref: FileRef) -> str:
        if ref.rel.endswith("onboarding_verification_agent.py"):
            raise PermissionError("denied")
        return original(ref)

    monkeypatch.setattr("twtrust_catalogue.core.orchestrator.read_text", flaky)
    result = run_scan(config_for(target))
    assert result is not None
    unreadable = [
        w for w in result.report.warnings if w.warning_category == m.CAT_UNREADABLE
    ]
    assert [w.source_file_location for w in unreadable] == [
        "agents/onboarding_verification_agent.py"
    ]
    assert unreadable[0].warning_message == m.WARNING_MESSAGE_UNREADABLE
    assert result.report.total_agents_discovered == 2


def test_ungrounded_model_values_fall_back_to_not_determined(
    tmp_path, fixture_tree, config_for
):
    target = fixture_tree("complete-scan")
    fake = FakeExtractor(
        {
            "agents/kyc_screening.agent.yaml": extraction(
                name=("KYC screening agent", "name: KYC screening agent"),
            ),
        }
    )
    config = config_for(target)
    result = ScanOrchestrator(
        config, extractor=fake, now=_fixed_now(), clock=_clock([0.0] + [0.0] * 100)
    ).run()
    assert result is not None
    agent = result.report.agents[0]
    assert agent.agent_name == "KYC screening agent"
    assert agent.scope == "Not determined"
    assert agent.data_consumed == "Not determined"
    assert agent.output == "Not determined"
    assert result.report.warning_count == 3


# ---------------------------------------------------------------------------
# failure paths
# ---------------------------------------------------------------------------
def test_timeout_aborts_cleanly_and_releases_the_lock(tmp_path, fixture_tree, config_for):
    target = fixture_tree("complete-scan")
    output = tmp_path / "out"
    config = config_for(target, timeout=10.0)
    orchestrator = ScanOrchestrator(
        config,
        extractor=StaticExtractor(),
        clock=_clock([0.0] + [10.1] * 100),
    )
    with pytest.raises(ScanTimeout, match="10-second"):
        orchestrator.run()
    assert not output.exists() or list(output.iterdir()) == []
    # the lock must be free again (AC-21)
    with ScanLock(target):
        pass


def test_json_write_failure_leaves_no_partial_files(
    tmp_path, fixture_tree, config_for, monkeypatch
):
    target = fixture_tree("complete-scan")
    original = reporter._write_atomic

    def failing(path, text):
        if path.suffix == ".json":
            raise OSError("disk full")
        return original(path, text)

    monkeypatch.setattr(reporter, "_write_atomic", failing)
    with pytest.raises(JsonReportWriteFailed):
        run_scan(config_for(target))
    assert pairs(tmp_path / "out") == []


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _clock(values):
    iterator = iter(values)

    def _next() -> float:
        try:
            return next(iterator)
        except StopIteration:  # pragma: no cover
            return 1e9

    return _next


def _fixed_now():
    from datetime import datetime

    return lambda: datetime(2026, 12, 28, 14, 30, 15)


def parse_markdown(text: str) -> dict[str, list[list[str]]]:
    sections: dict[str, list[list[str]]] = {}
    current: str | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            sections[current] = []
            continue
        if current is None or not line.startswith("| "):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells[0] == "---":
            continue
        if cells[0] in {"Unique agent identifier", "Warning identifier"}:
            sections[current].append(cells)
            continue
        sections[current].append(cells)
    # keep headers available to callers via index 0
    return sections
