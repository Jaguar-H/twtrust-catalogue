"""Report shape: key order, derived counters, status precedence (AC-07..13)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from pydantic import ValidationError

from twtrust_catalogue.core import messages as m
from twtrust_catalogue.core.schemas import AgentRecord, AuditReport, WarningRecord

EXPECTED_TOP_LEVEL = [
    "reportTitle",
    "scanTimestamp",
    "reportFileNamePrefix",
    "targetCodebaseIdentifier",
    "scanStatus",
    "scanDurationSeconds",
    "totalAgentsDiscovered",
    "warningCount",
    "informationalNotice",
    "agents",
    "warnings",
]


def make_report(**overrides) -> AuditReport:
    payload = {
        "scan_timestamp": "28/12/2026 14:30:15",
        "report_file_name_prefix": "agent_catalogue_audit_20261228_143015",
        "target_codebase_identifier": "pseudoclient-eu-bank",
        "scan_duration_seconds": Decimal("18.42"),
    }
    payload.update(overrides)
    return AuditReport(**payload)


def make_agent(identifier: str = "PC-AGT-001") -> AgentRecord:
    return AgentRecord(
        unique_agent_identifier=identifier,
        agent_name="KYC screening agent",
        scope="Checks entity names",
        data_consumed="Sanctions list",
        output="Risk flag",
        source_file_location="agents/kyc.agent.yaml",
        scan_timestamp="28/12/2026 14:30:15",
    )


def make_warning(identifier: str = "WARN-001") -> WarningRecord:
    return WarningRecord(
        warning_identifier=identifier,
        warning_category=m.CAT_INCOMPLETE,
        source_file_location="agents/kyc.agent.yaml",
        affected_attribute="Output",
        warning_message=m.WARNING_MESSAGES[m.ATTR_OUTPUT],
    )


def test_key_order_is_fixed():
    report = make_report(agents=[make_agent()], warnings=[make_warning()])
    assert list(report.model_dump(by_alias=True)) == EXPECTED_TOP_LEVEL
    assert list(report.model_dump(by_alias=True)["agents"][0]) == [
        "uniqueAgentIdentifier",
        "agentName",
        "scope",
        "dataConsumed",
        "output",
        "sourceFileLocation",
        "scanTimestamp",
    ]
    assert list(report.model_dump(by_alias=True)["warnings"][0]) == [
        "warningIdentifier",
        "warningCategory",
        "sourceFileLocation",
        "affectedAttribute",
        "warningMessage",
    ]


def test_zero_agents_sets_notice_and_completed():
    report = make_report()
    assert report.total_agents_discovered == 0
    assert report.scan_status == m.STR_STATUS_COMPLETED
    assert report.informational_notice == m.UI_ZERO_AGENTS


def test_warnings_dominate_status_even_with_zero_agents():
    report = make_report(warnings=[make_warning()])
    assert report.scan_status == m.STR_STATUS_WARNINGS
    assert report.warning_count == 1
    # Ruling R4: the zero-agent notice is still populated.
    assert report.informational_notice == m.UI_ZERO_AGENTS


def test_notice_is_empty_when_agents_found():
    report = make_report(agents=[make_agent()])
    assert report.informational_notice == ""
    assert report.scan_status == m.STR_STATUS_COMPLETED


def test_duration_cannot_exceed_300():
    with pytest.raises(ValidationError):
        make_report(scan_duration_seconds=Decimal("300.01"))
    assert make_report(scan_duration_seconds=Decimal("300.00")).scan_duration_seconds == Decimal(
        "300.00"
    )


def test_absolute_source_location_is_rejected():
    with pytest.raises(ValidationError):
        AgentRecord(
            unique_agent_identifier="PC-AGT-001",
            agent_name="x",
            scope="y",
            data_consumed="z",
            output="o",
            source_file_location="/etc/passwd",
            scan_timestamp="28/12/2026 14:30:15",
        )
