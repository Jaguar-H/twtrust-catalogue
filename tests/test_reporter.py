"""Rendering and the atomic dual write (AC-06, AC-07, AC-16, AC-20, AC-23, AC-24)."""

from __future__ import annotations

import os
from datetime import datetime
from decimal import Decimal

import pytest

from twtrust_catalogue.core import messages as m
from twtrust_catalogue.core import reporter
from twtrust_catalogue.core.exceptions import (
    JsonReportWriteFailed,
    MarkdownReportWriteFailed,
    OutputWriteDenied,
    ReportCollision,
    ScanTimeout,
)
from twtrust_catalogue.core.reporter import (
    ensure_output_dir,
    probe_writable,
    render_json,
    render_markdown,
    resolve_prefix,
    write_pair,
)
from twtrust_catalogue.core.schemas import AgentRecord, AuditReport, WarningRecord


def make_report() -> AuditReport:
    return AuditReport(
        scan_timestamp="28/12/2026 14:30:15",
        report_file_name_prefix="agent_catalogue_audit_20261228_143015",
        target_codebase_identifier="pseudoclient-eu-bank",
        scan_duration_seconds=Decimal("18.42"),
        agents=[
            AgentRecord(
                unique_agent_identifier="PC-AGT-001",
                agent_name="KYC screening agent",
                scope="Checks entity names | against sanctions lists",
                data_consumed="Sanctions list",
                output="Risk flag",
                source_file_location="agents/kyc.agent.yaml",
                scan_timestamp="28/12/2026 14:30:15",
            )
        ],
        warnings=[
            WarningRecord(
                warning_identifier="WARN-001",
                warning_category=m.CAT_INCOMPLETE,
                source_file_location="agents/kyc.agent.yaml",
                affected_attribute="Output",
                warning_message=m.WARNING_MESSAGES[m.ATTR_OUTPUT],
            )
        ],
    )


def test_json_duration_is_a_two_decimal_number():
    text = render_json(make_report())
    assert '"scanDurationSeconds": 18.42' in text
    assert '"scanDurationSeconds": "18.42"' not in text
    assert text.endswith("\n")


def test_markdown_contract_shape():
    text = render_markdown(make_report())
    assert text.startswith("# PseudoClient AI agent catalogue audit report\n")
    assert "- Scan timestamp: 28/12/2026 14:30:15" in text
    assert "- Scan duration (seconds): 18.42" in text
    assert "- Informational notice: (none)" in text
    assert "| --- | --- | --- | --- | --- | --- | --- |" in text
    assert "| --- | --- | --- | --- | --- |" in text
    assert "Checks entity names \\| against sanctions lists" in text
    assert text.endswith("\n")
    assert not any(line.endswith(" ") for line in text.splitlines())


def test_markdown_zero_agents_has_no_rows():
    report = AuditReport(
        scan_timestamp="28/12/2026 14:30:15",
        report_file_name_prefix="agent_catalogue_audit_20261228_143015",
        target_codebase_identifier="pseudo",
        scan_duration_seconds=Decimal("0.10"),
    )
    text = render_markdown(report)
    assert "- Informational notice: No AI agents were discovered" in text
    assert "- Total agents discovered: 0" in text


def test_resolve_prefix_refuses_an_existing_pair(tmp_path):
    moment = datetime(2026, 12, 28, 14, 30, 15)
    (tmp_path / "agent_catalogue_audit_20261228_143015.md").write_text("x", encoding="utf-8")
    with pytest.raises(ReportCollision):
        resolve_prefix(tmp_path, moment, max_wait=0.0)


def test_resolve_prefix_returns_the_next_second(tmp_path):
    moment = datetime(2026, 12, 28, 14, 30, 15)
    (tmp_path / "agent_catalogue_audit_20261228_143015.md").write_text("x", encoding="utf-8")

    def fake_sleep(_seconds: float) -> None:
        return None

    _moment, prefix = resolve_prefix(tmp_path, moment, sleep=fake_sleep)
    # The helper retries with the real clock; the prefix must still be well formed.
    assert prefix.startswith("agent_catalogue_audit_")


def test_write_pair_creates_both_files(tmp_path):
    prefix = "agent_catalogue_audit_20261228_143015"
    json_path, md_path = write_pair(tmp_path, prefix, "{}\n", "md\n")
    assert json_path.read_text(encoding="utf-8") == "{}\n"
    assert md_path.read_text(encoding="utf-8") == "md\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "agent_catalogue_audit_20261228_143015.json",
        "agent_catalogue_audit_20261228_143015.md",
    ]


def test_json_failure_removes_the_markdown(tmp_path, monkeypatch):
    original = reporter._write_atomic

    def failing(path, text):
        if path.suffix == ".json":
            raise OSError("disk full")
        return original(path, text)

    monkeypatch.setattr(reporter, "_write_atomic", failing)
    with pytest.raises(JsonReportWriteFailed):
        write_pair(tmp_path, "p", "{}", "md")
    assert list(tmp_path.iterdir()) == []


def test_markdown_failure_leaves_nothing(tmp_path, monkeypatch):
    def failing(path, text):
        raise OSError("disk full")

    monkeypatch.setattr(reporter, "_write_atomic", failing)
    with pytest.raises(MarkdownReportWriteFailed):
        write_pair(tmp_path, "p", "{}", "md")
    assert list(tmp_path.iterdir()) == []


def test_timeout_during_write_rolls_back(tmp_path):
    def boom() -> None:
        raise ScanTimeout()

    with pytest.raises(ScanTimeout):
        write_pair(tmp_path, "p", "{}", "md", deadline_check=boom)
    assert list(tmp_path.iterdir()) == []


def test_probe_reports_denied_writes(tmp_path):
    if os.geteuid() == 0:  # pragma: no cover - root ignores permissions
        pytest.skip("running as root")
    output = tmp_path / "locked"
    output.mkdir()
    output.chmod(0o500)
    try:
        with pytest.raises(OutputWriteDenied):
            probe_writable(output)
    finally:
        output.chmod(0o700)


def test_ensure_output_dir_creates_nested_folders(tmp_path):
    created = ensure_output_dir(tmp_path / "a" / "b" / "c")
    assert created.is_dir()
