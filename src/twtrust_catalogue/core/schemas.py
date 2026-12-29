"""Report models: one object renders to both JSON and Markdown (AC-07)."""

from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pydantic.alias_generators import to_camel

from . import messages as m

ScanStatus = Literal["Completed", "Completed with warnings"]


class _CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        ser_json_inf_nan="null",
        str_strip_whitespace=False,
    )


class AgentRecord(_CamelModel):
    unique_agent_identifier: str
    agent_name: str
    scope: str
    data_consumed: str
    output: str
    source_file_location: str
    scan_timestamp: str

    @field_validator("source_file_location")
    @classmethod
    def _relative(cls, value: str) -> str:
        value = value.replace("\\", "/")
        if value.startswith("/") or value.startswith("../"):
            raise ValueError("source_file_location must be relative to the target root")
        return value


class WarningRecord(_CamelModel):
    warning_identifier: str
    warning_category: str
    source_file_location: str
    affected_attribute: str = ""
    warning_message: str

    @field_validator("source_file_location")
    @classmethod
    def _relative(cls, value: str) -> str:
        value = value.replace("\\", "/")
        if value.startswith("/"):
            raise ValueError("source_file_location must be relative to the target root")
        return value


class AuditReport(BaseModel):
    """Field order here defines JSON key order; do not reorder."""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        ser_json_inf_nan="null",
    )

    report_title: str = Field(default=m.REPORT_TITLE)
    scan_timestamp: str
    report_file_name_prefix: str
    target_codebase_identifier: str
    scan_status: ScanStatus = m.STR_STATUS_COMPLETED
    scan_duration_seconds: Decimal
    total_agents_discovered: int = 0
    warning_count: int = 0
    informational_notice: str = ""
    agents: list[AgentRecord] = Field(default_factory=list)
    warnings: list[WarningRecord] = Field(default_factory=list)

    @field_validator("scan_duration_seconds")
    @classmethod
    def _duration_bounds(cls, value: Decimal) -> Decimal:
        if value < 0:
            raise ValueError("scan duration cannot be negative")
        if value > Decimal("300.00"):
            raise ValueError("scan duration cannot exceed 300.00")
        return value.quantize(Decimal("0.01"))

    @model_validator(mode="after")
    def _derive(self) -> AuditReport:
        self.total_agents_discovered = len(self.agents)
        self.warning_count = len(self.warnings)
        self.scan_status = (
            m.STR_STATUS_WARNINGS if self.warnings else m.STR_STATUS_COMPLETED
        )
        if not self.agents:
            self.informational_notice = m.UI_ZERO_AGENTS
        else:
            self.informational_notice = ""
        return self

    def to_json_obj(self) -> dict:
        data = self.model_dump(by_alias=True, mode="json")
        # Keep the contract's "number with two decimals" shape for API callers;
        # the file renderer formats the exact decimal itself.
        data["scanDurationSeconds"] = float(self.scan_duration_seconds)
        return data
