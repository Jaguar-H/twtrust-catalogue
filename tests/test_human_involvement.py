"""Story 1: an auditor gets a verdict report after every cataloguing run.

Covers E01-REQ-01, 02, 03, 06, 07, 08, 09, 11, 18 (contract HI-01..HI-09, HI-11, HI-15, HI-18).
Rulings used: H1 (hand-off on every exit), H9 (deterministic reader), H10 (system scan ID).
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest
from typer.testing import CliRunner

from twtrust_catalogue.app import (
    run_scan_with_assessment,
    run_standalone_assessment,
)
from twtrust_catalogue.core import hi_messages as hm
from twtrust_catalogue.core.config import ScanConfig
from twtrust_catalogue.core.exceptions import ScanTimeout
from twtrust_catalogue.core.hi_assess import (
    aggregate,
    overall_status,
    read_catalogue,
)
from twtrust_catalogue.core.hi_rules import load_hi_rules
from twtrust_catalogue.frontdoors.cli import app as cli_app

FIXTURES = Path(__file__).parent / "fixtures" / "human-involvement"
SCAN_ID = re.compile(r"^SCAN-\d{8}-\d{6}$")
runner = CliRunner()


def _desk(tmp_path: Path, name: str) -> Path:
    target = tmp_path / name
    shutil.copytree(FIXTURES / name, target)
    return target


def _config(target: Path, out: Path) -> ScanConfig:
    return ScanConfig(target=target, output=out, activation_command=True, use_llm=False)


def _hi_json(out: Path) -> dict:
    return json.loads(
        next(out.glob("gdpr_human_involvement_audit_*.json")).read_text(encoding="utf-8")
    )


def _digest(root: Path) -> str:
    sha = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        sha.update(str(path.relative_to(root)).encode())
        sha.update(path.read_bytes())
    return sha.hexdigest()


# ---------------------------------------------------------------------------
# Verdicts (E01-REQ-02, 03, 06, 07, 09)
# ---------------------------------------------------------------------------
def test_reviewed_desk_is_compliant_with_both_checks_present(tmp_path):
    out = tmp_path / "out"
    handoff = run_scan_with_assessment(_config(_desk(tmp_path, "reviewed-desk"), out))
    report = handoff.assessment.report

    assert report.formal_binding_decisions_detected == 1
    assert report.overall_compliance_status == hm.OVERALL_COMPLIANT
    gate, override = report.compliance_checks
    assert gate.check_identifier == hm.CHECK_GATE_ID
    assert gate.check_result == hm.RESULT_PRESENT
    assert override.check_identifier == hm.CHECK_OVERRIDE_ID
    assert override.check_result == hm.RESULT_PRESENT
    assert gate.source_file_evidence == ["agents/loan_decision_agent.py"]


def test_unreviewed_desk_is_non_compliant_when_both_checks_are_absent(tmp_path):
    out = tmp_path / "out"
    handoff = run_scan_with_assessment(_config(_desk(tmp_path, "unreviewed-desk"), out))
    report = handoff.assessment.report

    assert report.overall_compliance_status == hm.OVERALL_NON_COMPLIANT
    assert [c.check_result for c in report.compliance_checks] == [
        hm.RESULT_ABSENT,
        hm.RESULT_ABSENT,
    ]
    # Absent is backed by a recorded search (revised H2), not by a span.
    assert "searched" in report.compliance_checks[0].finding_summary


def test_assistive_agent_is_not_applicable_and_binding_agent_is_checked(tmp_path):
    out = tmp_path / "out"
    handoff = run_scan_with_assessment(_config(_desk(tmp_path, "reviewed-desk"), out))
    agents = {a.agent_name: a for a in handoff.assessment.report.agentic_compliance_assessments}

    helper = agents["Intake helper agent"]
    assert helper.decision_classification == hm.CLASS_ASSISTIVE
    assert helper.human_involvement_status == hm.RESULT_NOT_APPLICABLE

    loan = agents["Loan decision agent"]
    assert loan.decision_classification == hm.CLASS_BINDING
    assert loan.human_involvement_status == hm.RESULT_PRESENT


def test_zero_decisions_is_compliant_with_the_notice(tmp_path):
    out = tmp_path / "out"
    handoff = run_scan_with_assessment(_config(_desk(tmp_path, "assistive-desk"), out))
    report = handoff.assessment.report

    assert report.formal_binding_decisions_detected == 0
    assert report.overall_compliance_status == hm.OVERALL_COMPLIANT
    assert report.informational_notice == hm.NOTICE_NO_DECISIONS
    assert [c.check_result for c in report.compliance_checks] == [
        hm.RESULT_NOT_APPLICABLE,
        hm.RESULT_NOT_APPLICABLE,
    ]
    assert report.warning_count == 0


# ---------------------------------------------------------------------------
# Hand-off and identifiers (E01-REQ-01, 11; H1, H10)
# ---------------------------------------------------------------------------
def test_handoff_shares_the_scan_instance_id_and_leaves_cataloguing_unchanged(tmp_path):
    out = tmp_path / "out"
    handoff = run_scan_with_assessment(_config(_desk(tmp_path, "reviewed-desk"), out))

    assert SCAN_ID.match(handoff.scan_instance_identifier)
    assert handoff.assessment.scan_instance_identifier == handoff.scan_instance_identifier
    assert handoff.assessment.report.scan_instance_identifier == handoff.scan_instance_identifier
    assert handoff.assessment.report.cataloguing_linkage_mode == hm.LINKAGE_USED
    assert (
        handoff.assessment.report.cataloguing_report_reference == handoff.cataloguing.json_path.name
    )
    # Ruling H10: the cataloguing schema gains no field.
    cataloguing = json.loads(handoff.cataloguing.json_path.read_text(encoding="utf-8"))
    assert "scanInstanceIdentifier" not in cataloguing


def test_handoff_still_runs_after_a_cataloguing_failure_and_reraises(tmp_path):
    out = tmp_path / "out"

    def failing_cataloguing(_config):
        raise ScanTimeout(300.0)

    with pytest.raises(ScanTimeout):
        run_scan_with_assessment(
            _config(_desk(tmp_path, "reviewed-desk"), out), cataloguing=failing_cataloguing
        )

    report = _hi_json(out)
    assert report["cataloguingLinkageMode"] == hm.LINKAGE_STANDALONE
    assert report["scanStatus"] == hm.STATUS_WITH_WARNINGS
    assert [w["warningCategory"] for w in report["warnings"]] == [hm.WARN_MISSING_REPORT]


def test_manual_start_runs_standalone_with_a_new_id_and_no_warning(tmp_path):
    out = tmp_path / "out"
    result = run_standalone_assessment(_config(_desk(tmp_path, "reviewed-desk"), out))

    assert SCAN_ID.match(result.scan_instance_identifier)
    report = result.report
    assert report.cataloguing_linkage_mode == hm.LINKAGE_STANDALONE
    assert report.cataloguing_report_reference == ""
    assert report.warning_count == 0
    assert report.overall_compliance_status == hm.OVERALL_COMPLIANT


def test_cli_assess_command_runs_the_manual_start(tmp_path):
    target = _desk(tmp_path, "reviewed-desk")
    out = tmp_path / "out"
    result = runner.invoke(cli_app, ["assess", "--target", str(target), "--output", str(out)])

    assert result.exit_code == 0, result.output
    assert hm.UI_STARTED in result.output
    assert "Scan instance: SCAN-" in result.output
    assert hm.UI_COMPLETED in result.output
    assert list(out.glob("gdpr_human_involvement_audit_*.md"))


def test_cli_scan_prints_the_assessment_paths(tmp_path):
    target = _desk(tmp_path, "reviewed-desk")
    out = tmp_path / "out"
    result = runner.invoke(
        cli_app, ["scan", "--target", str(target), "--output", str(out), "--no-llm"]
    )

    assert result.exit_code == 0, result.output
    assert hm.UI_COMPLETED in result.output
    assert "gdpr_human_involvement_audit_" in result.output


# ---------------------------------------------------------------------------
# Reports and output (E01-REQ-08, 18; INV-1 partly)
# ---------------------------------------------------------------------------
def test_json_and_markdown_share_a_prefix_and_identical_data(tmp_path):
    out = tmp_path / "out"
    handoff = run_scan_with_assessment(_config(_desk(tmp_path, "unreviewed-desk"), out))
    json_path = handoff.assessment.json_path
    md_path = handoff.assessment.markdown_path

    assert json_path.stem == md_path.stem
    assert re.fullmatch(r"gdpr_human_involvement_audit_\d{8}_\d{6}", json_path.stem)
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    markdown = md_path.read_text(encoding="utf-8")
    assert payload["overallComplianceStatus"] in markdown
    assert payload["scanInstanceIdentifier"] in markdown
    assert (
        f"Formal binding decisions detected: {payload['formalBindingDecisionsDetected']}"
        in markdown
    )
    assert payload["assessmentDurationSeconds"] == round(payload["assessmentDurationSeconds"], 2)


def test_output_folder_is_created_when_missing(tmp_path):
    out = tmp_path / "does" / "not" / "exist"
    assert not out.exists()
    run_scan_with_assessment(_config(_desk(tmp_path, "reviewed-desk"), out))
    assert out.is_dir()


def test_codebase_is_not_modified_by_the_assessment(tmp_path):
    target = _desk(tmp_path, "reviewed-desk")
    before = _digest(target)
    run_scan_with_assessment(_config(target, tmp_path / "out"))
    assert _digest(target) == before


# ---------------------------------------------------------------------------
# Unit rules
# ---------------------------------------------------------------------------
def test_aggregate_rule_is_absent_then_not_determined_then_present():
    assert aggregate([]) == hm.RESULT_NOT_APPLICABLE
    assert aggregate([hm.RESULT_PRESENT, hm.RESULT_ABSENT]) == hm.RESULT_ABSENT
    assert aggregate([hm.RESULT_PRESENT, hm.RESULT_NOT_DETERMINED]) == hm.RESULT_NOT_DETERMINED
    assert aggregate([hm.RESULT_PRESENT, hm.RESULT_PRESENT]) == hm.RESULT_PRESENT


def test_overall_status_rules():
    present, absent, unresolved = hm.RESULT_PRESENT, hm.RESULT_ABSENT, hm.RESULT_NOT_DETERMINED
    assert (
        overall_status(0, hm.RESULT_NOT_APPLICABLE, hm.RESULT_NOT_APPLICABLE)
        == hm.OVERALL_COMPLIANT
    )
    assert overall_status(1, absent, present) == hm.OVERALL_NON_COMPLIANT
    assert overall_status(1, present, absent) == hm.OVERALL_NON_COMPLIANT
    assert overall_status(1, present, unresolved) == hm.RESULT_NOT_DETERMINED
    assert overall_status(1, present, present) == hm.OVERALL_COMPLIANT


def test_pattern_rules_match_json_style_outcomes():
    rules = load_hi_rules()
    names = [rule.name for rule in rules.decision_sites]
    assert names == ["outcome-assignment", "decide-call", "risk-rating"]
    assert rules.decision_sites[0].pattern.search('"status": "approved"')
    assert rules.review_gate.search("pending_review = True")
    assert rules.override.search("def reviewer_override(self):")


def test_malformed_cataloguing_report_falls_back_with_a_warning(tmp_path):
    broken = tmp_path / "agent_catalogue_audit_20261229_120000.json"
    broken.write_text("{not json", encoding="utf-8")
    link = read_catalogue(broken, expect_report=True)

    assert link.linkage == hm.LINKAGE_STANDALONE
    assert [w.category for w in link.warnings] == [hm.WARN_MALFORMED_REPORT]
