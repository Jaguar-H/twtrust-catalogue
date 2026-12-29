"""Render the human-involvement report to JSON and Markdown from one model.

Both files come from the same :class:`HiReport`, so their data always matches.
"""

from __future__ import annotations

import json

from . import hi_messages as hm
from .hi_models import HiReport
from .timestamps import format_duration

_DURATION_MARKER = "@@ASSESSMENT_DURATION@@"


def render_json(report: HiReport) -> str:
    payload = report.model_dump(by_alias=True, mode="json")
    payload["assessmentDurationSeconds"] = _DURATION_MARKER
    text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
    text = text.replace(
        f'"{_DURATION_MARKER}"', format_duration(report.assessment_duration_seconds)
    )
    return text + "\n"


def _cell(value: object) -> str:
    if value is None or value == "":
        return ""
    return " ".join(str(value).split()).replace("|", "\\|")


def render_markdown(report: HiReport) -> str:
    lines: list[str] = [
        f"# {hm.REPORT_TITLE}",
        "",
        f"- Scan instance identifier: {_cell(report.scan_instance_identifier)}",
        f"- Assessment timestamp: {_cell(report.assessment_timestamp)}",
        f"- Report file name prefix: {_cell(report.report_file_name_prefix)}",
        f"- Target codebase identifier: {_cell(report.target_codebase_identifier)}",
        f"- Cataloguing linkage mode: {_cell(report.cataloguing_linkage_mode)}",
        f"- Cataloguing report reference: {_cell(report.cataloguing_report_reference) or '(none)'}",
        f"- Scan status: {_cell(report.scan_status)}",
        f"- Assessment duration (seconds): {format_duration(report.assessment_duration_seconds)}",
        f"- Catalogued agents assessed: {report.catalogued_agents_assessed}",
        f"- Formal binding decisions detected: {report.formal_binding_decisions_detected}",
        f"- Overall compliance status: {_cell(report.overall_compliance_status)}",
        f"- Warning count: {report.warning_count}",
        f"- Informational notice: {_cell(report.informational_notice) or '(none)'}",
        "",
        "## Formal binding decision compliance checks",
        "",
        "| Check identifier | Check name | Compliance scope covered | Check result | "
        "Source file evidence | Finding summary |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for check in report.compliance_checks:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(check.check_identifier),
                    _cell(check.check_name),
                    _cell(check.compliance_scope_covered),
                    _cell(check.check_result),
                    _cell(", ".join(check.source_file_evidence)),
                    _cell(check.finding_summary),
                ]
            )
            + " |"
        )
    lines += [
        "",
        "## Agentic compliance assessments",
        "",
        "| Unique agent identifier | Agent name | Source file location | "
        "Decision classification | Human involvement status | Agentic finding summary |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for agent in report.agentic_compliance_assessments:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(agent.unique_agent_identifier),
                    _cell(agent.agent_name),
                    _cell(agent.source_file_location),
                    _cell(agent.decision_classification),
                    _cell(agent.human_involvement_status),
                    _cell(agent.agentic_finding_summary),
                ]
            )
            + " |"
        )
    lines += ["", "## Warnings", ""]
    if not report.warnings:
        lines.append("No warnings recorded during this assessment.")
    else:
        lines += [
            "| Warning identifier | Warning category | Source file location | "
            "Affected check | Warning message |",
            "| --- | --- | --- | --- | --- |",
        ]
    for warning in report.warnings:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(warning.warning_identifier),
                    _cell(warning.warning_category),
                    _cell(warning.source_file_location),
                    _cell(warning.affected_check_identifier),
                    _cell(warning.warning_message),
                ]
            )
            + " |"
        )
    return "\n".join(lines) + "\n"
