"""Fixed strings for the human-involvement agent (one place, so wording is reviewed once)."""

from __future__ import annotations

REPORT_TITLE = "PseudoClient GDPR right to human involvement in decisions audit report"

CHECK_GATE_ID = "CHK-01"
CHECK_GATE_NAME = "Human review or approval gate"
CHECK_OVERRIDE_ID = "CHK-02"
CHECK_OVERRIDE_NAME = "Human override capability"

SCOPE_BOTH = "Non-agentic and agentic"
SCOPE_NONE = "Not applicable"

RESULT_PRESENT = "Present"
RESULT_ABSENT = "Absent"
RESULT_NOT_DETERMINED = "Not determined"
RESULT_NOT_APPLICABLE = "Not applicable"

OVERALL_COMPLIANT = "Compliant"
OVERALL_NON_COMPLIANT = "Non-compliant"

STATUS_COMPLETED = "Completed"
STATUS_WITH_WARNINGS = "Completed with warnings"

LINKAGE_USED = "Used cataloguing report"
LINKAGE_STANDALONE = "Standalone fallback"

CLASS_BINDING = "Formal binding decision"
CLASS_ASSISTIVE = "Assistive non-binding action"

WARN_MISSING_REPORT = "Missing cataloguing report"
WARN_MALFORMED_REPORT = "Malformed cataloguing report"
WARN_INCOMPLETE = "Incomplete static evidence"
WARN_UNREADABLE = "Unreadable file"

NOTICE_NO_DECISIONS = (
    "No formal binding AI decisions were detected in the PseudoClient codebase during the scan."
)

UI_STARTED = "GDPR right to human involvement assessment started."
UI_COMPLETED = (
    "GDPR right to human involvement assessment completed. "
    "JSON and Markdown audit reports generated."
)
UI_STANDALONE_WARNING = (
    "AI cataloguing report unavailable. Running GDPR right to human involvement assessment "
    "in standalone fallback mode."
)
