"""Human-involvement assessment: decision sites, CHK-01/CHK-02, roll-up, report build.

Deterministic reader only (ruling H9). Each decision is one source file that contains a
decision-site pattern. CHK-01 and CHK-02 are looked for in the same file.

Evidence rule (ruling H2, as implemented in this spike): a *Present* result needs a term
that the evidence gate can verify in the file text. An *Absent* result is recorded with
the number of source files searched, so the claim is the search and not a text span.
A term that cannot be verified becomes *Not determined* with a warning.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from . import grounding
from . import hi_messages as hm
from .hi_models import HiAgent, HiCheck, HiReport, HiWarning
from .hi_rules import HiRules
from .rules import load_ruleset
from .scanner import read_text, walk


# ---------------------------------------------------------------------------
# Survey: read the codebase statically
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Hit:
    term: str
    line_no: int
    grounded: bool


@dataclass(frozen=True)
class Finding:
    rel: str
    decision: Hit
    gate: Hit | None
    override: Hit | None


@dataclass
class Survey:
    files_searched: int = 0
    findings: list[Finding] = field(default_factory=list)
    unreadable: list[str] = field(default_factory=list)


def _first_hit(pattern, text: str) -> Hit | None:
    match = pattern.search(text)
    if match is None:
        return None
    start = match.start()
    line_no = text.count("\n", 0, start) + 1
    line_start = text.rfind("\n", 0, start) + 1
    line_end = text.find("\n", start)
    if line_end == -1:
        line_end = len(text)
    line = text[line_start:line_end]
    term = match.group(0).strip()
    grounded = grounding.gate(term, line, text) is not None
    return Hit(term=term, line_no=line_no, grounded=grounded)


def survey(target: Path, rules: HiRules, *, exclude: tuple[Path, ...] = ()) -> Survey:
    result = Survey()
    ruleset = load_ruleset()
    for ref in walk(target, ruleset, include_sources=True, exclude=exclude):
        try:
            text = read_text(ref)
        except OSError:
            result.unreadable.append(ref.rel)
            continue
        result.files_searched += 1
        decision: Hit | None = None
        for rule in rules.decision_sites:
            decision = _first_hit(rule.pattern, text)
            if decision is not None:
                break
        if decision is None:
            continue
        result.findings.append(
            Finding(
                rel=ref.rel,
                decision=decision,
                gate=_first_hit(rules.review_gate, text),
                override=_first_hit(rules.override, text),
            )
        )
    result.findings.sort(key=lambda f: f.rel)
    return result


# ---------------------------------------------------------------------------
# Cataloguing link: used report, or standalone fallback with a warning
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SeededWarning:
    category: str
    source: str
    check: str
    message: str


@dataclass(frozen=True)
class CatalogueLink:
    linkage: str
    reference: str
    agents: list[dict]
    warnings: list[SeededWarning]


_AGENT_KEYS = ("uniqueAgentIdentifier", "agentName", "sourceFileLocation")


def read_catalogue(report: Path | None, *, expect_report: bool) -> CatalogueLink:
    """Read the cataloguing report, or fall back to standalone mode.

    ``expect_report`` is True on the automatic hand-off: a missing report is then a
    warning. A manual start with no report path has no warning.
    """
    fallback = hm.LINKAGE_STANDALONE
    if report is None:
        warnings: list[SeededWarning] = []
        if expect_report:
            warnings.append(
                SeededWarning(hm.WARN_MISSING_REPORT, "", "", "No cataloguing report was produced.")
            )
        return CatalogueLink(fallback, "", [], warnings)

    name = report.name
    if not report.is_file():
        return CatalogueLink(
            fallback,
            name,
            [],
            [
                SeededWarning(
                    hm.WARN_MISSING_REPORT, name, "", "No cataloguing report was produced."
                )
            ],
        )
    try:
        payload = json.loads(report.read_text(encoding="utf-8"))
        agents = payload.get("agents") if isinstance(payload, dict) else None
        if not isinstance(agents, list) or not all(
            isinstance(a, dict) and all(isinstance(a.get(k), str) for k in _AGENT_KEYS)
            for a in agents
        ):
            raise ValueError("unexpected cataloguing report shape")
    except (OSError, ValueError):
        return CatalogueLink(
            fallback,
            name,
            [],
            [
                SeededWarning(
                    hm.WARN_MALFORMED_REPORT,
                    name,
                    "",
                    "The cataloguing report could not be parsed.",
                )
            ],
        )
    return CatalogueLink(hm.LINKAGE_USED, name, agents, [])


# ---------------------------------------------------------------------------
# Checks and roll-up
# ---------------------------------------------------------------------------
def _hit_result(hit: Hit | None) -> str:
    if hit is None:
        return hm.RESULT_ABSENT
    return hm.RESULT_PRESENT if hit.grounded else hm.RESULT_NOT_DETERMINED


def aggregate(results: list[str]) -> str:
    """Absent on any decision, else Not determined on any, else Present."""
    if not results:
        return hm.RESULT_NOT_APPLICABLE
    if hm.RESULT_ABSENT in results:
        return hm.RESULT_ABSENT
    if hm.RESULT_NOT_DETERMINED in results:
        return hm.RESULT_NOT_DETERMINED
    return hm.RESULT_PRESENT


def overall_status(decisions: int, gate: str, override: str) -> str:
    """Zero decisions is Compliant (with notice); any Absent is Non-compliant."""
    if decisions == 0:
        return hm.OVERALL_COMPLIANT
    if hm.RESULT_ABSENT in (gate, override):
        return hm.OVERALL_NON_COMPLIANT
    if hm.RESULT_NOT_DETERMINED in (gate, override):
        return hm.RESULT_NOT_DETERMINED
    return hm.OVERALL_COMPLIANT


def _check_summary(name: str, results: list[str], searched: int, decisions: int) -> str:
    if decisions == 0:
        return "No formal binding AI decisions were detected, so this check does not apply."
    absent = results.count(hm.RESULT_ABSENT)
    unresolved = results.count(hm.RESULT_NOT_DETERMINED)
    present = results.count(hm.RESULT_PRESENT)
    return (
        f"{name}: {decisions} formal binding decision file(s) checked against "
        f"{searched} searched source file(s). Present: {present}; Absent: {absent}; "
        f"Not determined: {unresolved}."
    )


# ---------------------------------------------------------------------------
# Report build
# ---------------------------------------------------------------------------
def build_report(
    *,
    survey_result: Survey,
    link: CatalogueLink,
    scan_instance_id: str,
    assessment_timestamp: str,
    file_name_prefix: str,
    target_identifier: str,
    duration_seconds: Decimal,
) -> HiReport:
    findings = survey_result.findings
    by_rel = {f.rel: f for f in findings}

    warnings: list[HiWarning] = []

    def add_warning(category: str, source: str, check: str, message: str) -> None:
        warnings.append(
            HiWarning(
                warning_identifier=f"WARN-{len(warnings) + 1:03d}",
                warning_category=category,
                source_file_location=source,
                affected_check_identifier=check,
                warning_message=message,
            )
        )

    for seeded in link.warnings:
        add_warning(seeded.category, seeded.source, seeded.check, seeded.message)
    for rel in sorted(set(survey_result.unreadable)):
        add_warning(hm.WARN_UNREADABLE, rel, "", "A source file could not be read and was skipped.")

    # Per-check results across all decision files.
    gate_results: list[str] = []
    override_results: list[str] = []
    for finding in findings:
        gate = _hit_result(finding.gate)
        override = _hit_result(finding.override)
        gate_results.append(gate)
        override_results.append(override)
        for check_id, result in ((hm.CHECK_GATE_ID, gate), (hm.CHECK_OVERRIDE_ID, override)):
            if result == hm.RESULT_NOT_DETERMINED:
                add_warning(
                    hm.WARN_INCOMPLETE,
                    finding.rel,
                    check_id,
                    "The check lacked verifiable static evidence "
                    "and was recorded as Not determined.",
                )

    gate_agg = aggregate(gate_results)
    override_agg = aggregate(override_results)
    decision_files = [f.rel for f in findings]
    searched = survey_result.files_searched
    checks = [
        HiCheck(
            check_identifier=hm.CHECK_GATE_ID,
            check_name=hm.CHECK_GATE_NAME,
            compliance_scope_covered=hm.SCOPE_BOTH if findings else hm.SCOPE_NONE,
            check_result=gate_agg,
            source_file_evidence=decision_files,
            finding_summary=_check_summary(
                hm.CHECK_GATE_NAME, gate_results, searched, len(findings)
            ),
        ),
        HiCheck(
            check_identifier=hm.CHECK_OVERRIDE_ID,
            check_name=hm.CHECK_OVERRIDE_NAME,
            compliance_scope_covered=hm.SCOPE_BOTH if findings else hm.SCOPE_NONE,
            check_result=override_agg,
            source_file_evidence=decision_files,
            finding_summary=_check_summary(
                hm.CHECK_OVERRIDE_NAME, override_results, searched, len(findings)
            ),
        ),
    ]

    agents: list[HiAgent] = []
    for agent in link.agents:
        rel = agent["sourceFileLocation"]
        finding = by_rel.get(rel)
        if finding is None:
            agents.append(
                HiAgent(
                    unique_agent_identifier=agent["uniqueAgentIdentifier"],
                    agent_name=agent["agentName"],
                    source_file_location=rel,
                    decision_classification=hm.CLASS_ASSISTIVE,
                    human_involvement_status=hm.RESULT_NOT_APPLICABLE,
                    agentic_finding_summary=(
                        "No formal binding decision pattern was found in this file."
                    ),
                )
            )
            continue
        gate = _hit_result(finding.gate)
        override = _hit_result(finding.override)
        agents.append(
            HiAgent(
                unique_agent_identifier=agent["uniqueAgentIdentifier"],
                agent_name=agent["agentName"],
                source_file_location=rel,
                decision_classification=hm.CLASS_BINDING,
                human_involvement_status=aggregate([gate, override]),
                agentic_finding_summary=(
                    f"Formal binding decision pattern at line {finding.decision.line_no}. "
                    f"Human review gate: {gate}. Human override: {override}."
                ),
            )
        )

    status = hm.STATUS_WITH_WARNINGS if warnings else hm.STATUS_COMPLETED
    return HiReport(
        report_title=hm.REPORT_TITLE,
        scan_instance_identifier=scan_instance_id,
        assessment_timestamp=assessment_timestamp,
        report_file_name_prefix=file_name_prefix,
        target_codebase_identifier=target_identifier,
        cataloguing_linkage_mode=link.linkage,
        cataloguing_report_reference=link.reference,
        scan_status=status,
        assessment_duration_seconds=duration_seconds,
        catalogued_agents_assessed=len(agents),
        formal_binding_decisions_detected=len(findings),
        overall_compliance_status=overall_status(len(findings), gate_agg, override_agg),
        warning_count=len(warnings),
        informational_notice=hm.NOTICE_NO_DECISIONS if not findings else "",
        compliance_checks=checks,
        agentic_compliance_assessments=agents,
        warnings=warnings,
    )
