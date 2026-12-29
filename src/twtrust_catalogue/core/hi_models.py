"""Report models for the human-involvement audit (spec field groups 3.2 to 3.5).

Field names are the contract. Do not add fields here (AGENTS.md). The cataloguing report
models in :mod:`twtrust_catalogue.core.schemas` are separate on purpose.
"""

from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class _CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        str_strip_whitespace=False,
    )


class HiCheck(_CamelModel):
    check_identifier: str
    check_name: str
    compliance_scope_covered: str
    check_result: str
    source_file_evidence: list[str] = Field(default_factory=list)
    finding_summary: str


class HiAgent(_CamelModel):
    unique_agent_identifier: str
    agent_name: str
    source_file_location: str
    decision_classification: str
    human_involvement_status: str
    agentic_finding_summary: str


class HiWarning(_CamelModel):
    warning_identifier: str
    warning_category: str
    source_file_location: str = ""
    affected_check_identifier: str = ""
    warning_message: str


class HiReport(_CamelModel):
    """Field order here defines JSON key order; do not reorder."""

    report_title: str
    scan_instance_identifier: str
    assessment_timestamp: str
    report_file_name_prefix: str
    target_codebase_identifier: str
    cataloguing_linkage_mode: str
    cataloguing_report_reference: str = ""
    scan_status: str
    assessment_duration_seconds: Decimal
    catalogued_agents_assessed: int
    formal_binding_decisions_detected: int
    overall_compliance_status: str
    warning_count: int
    informational_notice: str = ""
    compliance_checks: list[HiCheck]
    agentic_compliance_assessments: list[HiAgent] = Field(default_factory=list)
    warnings: list[HiWarning] = Field(default_factory=list)
