"""Exact strings from the TWTrust AI cataloguing agent specification v1.0.

Three families are deliberately kept separate (ruling R1):

* ``UI_*``       - human-facing text shown by a front door.
* ``BE_*``       - back-end diagnostics (logs).
* ``WARNING_MESSAGES`` - the text written into a report warning row.

The AC back-end lines are diagnostics, not report content; the report text comes
from spec section 4.2 (two values given verbatim, four derived by the same pattern).
"""

from .config import DEFAULT_TIMEOUT

REPORT_TITLE = "PseudoClient AI agent catalogue audit report"

# --------------------------------------------------------------------------
# AC messages - UI family
# --------------------------------------------------------------------------
UI_SCAN_STARTED = "AI cataloguing scan started."
UI_SCAN_COMPLETED = (
    "AI cataloguing scan completed. JSON and Markdown audit reports generated."
)
UI_ZERO_AGENTS = (
    "No AI agents were discovered in the PseudoClient codebase during the scan."
)
UI_MISSING_AGENT_NAME = (
    "Agent name was not determined statically for one or more agents. "
    "Recorded as Not determined."
)
UI_MISSING_SCOPE = (
    "Agent scope was not determined statically for one or more agents. "
    "Recorded as Not determined."
)
UI_MISSING_DATA_CONSUMED = (
    "Data consumed was not determined statically for one or more agents. "
    "Recorded as Not determined."
)
UI_MISSING_OUTPUT = (
    "Agent output was not determined statically for one or more agents. "
    "Recorded as Not determined."
)
UI_UNREADABLE_FILE = (
    "One or more unreadable files were skipped. "
    "Review warning details in the audit report."
)
UI_MALFORMED_FILE = (
    "One or more malformed files were skipped. "
    "Review warning details in the audit report."
)
UI_TARGET_NOT_FOUND = (
    "The target codebase location does not exist. Verify the codebase path and retry."
)
UI_TARGET_READ_DENIED = (
    "Read access to the target codebase location is denied. "
    "Grant read permission and retry."
)
UI_OUTPUT_WRITE_DENIED = (
    "Write access to the configured output folder is denied. "
    "No audit reports were generated."
)
UI_SCAN_TIMEOUT = (
    "The scan exceeded the 5-minute time limit and stopped without generating "
    "partial reports."
)
UI_SCAN_CONCURRENT = (
    "Another AI cataloguing scan is already running. "
    "Wait until completion before retrying."
)
UI_JSON_WRITE_FAILED = (
    "Failed to write the JSON audit report. No partial reports were saved."
)
UI_MARKDOWN_WRITE_FAILED = (
    "Failed to write the Markdown audit report. No partial reports were saved."
)

# --------------------------------------------------------------------------
# AC messages - back-end diagnostics
# --------------------------------------------------------------------------
BE_MISSING_AGENT_NAME = "Missing agent name recorded as Not determined."
BE_MISSING_SCOPE = "Missing agent scope recorded as Not determined."
BE_MISSING_DATA_CONSUMED = "Missing data consumed recorded as Not determined."
BE_MISSING_OUTPUT = "Missing agent output recorded as Not determined."
BE_UNREADABLE_FILE = "Unreadable file skipped during static scan."
BE_MALFORMED_FILE = "Malformed file skipped during static scan."
BE_TARGET_NOT_FOUND = "Target codebase path not found."
BE_TARGET_READ_DENIED = "Target codebase read permission denied."
BE_OUTPUT_WRITE_DENIED = "Output folder write permission denied."
BE_SCAN_TIMEOUT = "Static scan timed out after 300 seconds."
BE_SCAN_CONCURRENT = "Concurrent cataloguing scan attempt blocked."
BE_JSON_WRITE_FAILED = "JSON report write failed; partial outputs removed."
BE_MARKDOWN_WRITE_FAILED = "Markdown report write failed; partial outputs removed."

# Extensions (not in the specification; local implementation concerns).
BE_REPORT_COLLISION = "Could not allocate a unique report filename prefix."
UI_REPORT_COLLISION = (
    "A unique report timestamp could not be allocated. Wait a moment and retry."
)
BE_LLM_UNAVAILABLE = "Configured LLM endpoint is unavailable."
UI_LLM_UNAVAILABLE = (
    "The LLM endpoint is unavailable. Start the configured model, or re-run with "
    "--no-llm to use static extraction only."
)
BE_LLM_KEY_UNREADABLE = "The configured LLM key file could not be read."
UI_LLM_KEY_UNREADABLE = (
    "The LLM key file could not be read. Set TWTRUST_LLM_API_KEY, correct "
    "TWTRUST_LLM_KEY_FILE, or re-run with --no-llm."
)

# --------------------------------------------------------------------------
# Vocabularies (spec sections 3.2 - 3.4)
# --------------------------------------------------------------------------
NOT_DETERMINED = "Not determined"

STR_STATUS_COMPLETED = "Completed"
STR_STATUS_WARNINGS = "Completed with warnings"

CAT_UNREADABLE = "Unreadable file"
CAT_MALFORMED = "Malformed file"
CAT_INCOMPLETE = "Incomplete agent details"

ATTR_AGENT_NAME = "Agent name"
ATTR_SCOPE = "Scope"
ATTR_DATA_CONSUMED = "Data consumed"
ATTR_OUTPUT = "Output"

# Ordered per specification section 3.3.
ATTRIBUTE_ORDER = [ATTR_AGENT_NAME, ATTR_SCOPE, ATTR_DATA_CONSUMED, ATTR_OUTPUT]

# Internal field name -> the specification's human attribute label.
FIELD_TO_ATTRIBUTE = {
    "name": ATTR_AGENT_NAME,
    "scope": ATTR_SCOPE,
    "data_consumed": ATTR_DATA_CONSUMED,
    "output": ATTR_OUTPUT,
}
ATTRIBUTE_TO_FIELD = {label: key for key, label in FIELD_TO_ATTRIBUTE.items()}

# --------------------------------------------------------------------------
# Report warning text (ruling R1; spec section 4.2)
# --------------------------------------------------------------------------
WARNING_MESSAGES = {
    ATTR_AGENT_NAME: (
        "Agent name was not extracted statically and was recorded as Not determined."
    ),
    ATTR_SCOPE: (
        "Agent scope was not extracted statically and was recorded as Not determined."
    ),
    ATTR_DATA_CONSUMED: (
        "Data consumed was not extracted statically and was recorded as Not determined."
    ),
    ATTR_OUTPUT: (
        "Agent output was not extracted statically and was recorded as Not determined."
    ),
}

WARNING_MESSAGE_UNREADABLE = "File could not be read statically and was skipped."
WARNING_MESSAGE_MALFORMED = "Malformed syntax prevented static parsing; file was skipped."

# UI notice emitted at most once per run, in this order.
UI_WARNING_NOTICES = [
    (CAT_UNREADABLE, UI_UNREADABLE_FILE),
    (CAT_MALFORMED, UI_MALFORMED_FILE),
    (ATTR_AGENT_NAME, UI_MISSING_AGENT_NAME),
    (ATTR_SCOPE, UI_MISSING_SCOPE),
    (ATTR_DATA_CONSUMED, UI_MISSING_DATA_CONSUMED),
    (ATTR_OUTPUT, UI_MISSING_OUTPUT),
]

# Report-side diagnostic counterparts, used by logs only.
BE_WARNING_NOTICES = {
    CAT_UNREADABLE: BE_UNREADABLE_FILE,
    CAT_MALFORMED: BE_MALFORMED_FILE,
    ATTR_AGENT_NAME: BE_MISSING_AGENT_NAME,
    ATTR_SCOPE: BE_MISSING_SCOPE,
    ATTR_DATA_CONSUMED: BE_MISSING_DATA_CONSUMED,
    ATTR_OUTPUT: BE_MISSING_OUTPUT,
}


def scan_timeout_messages(limit: float) -> tuple[str, str]:
    if limit == DEFAULT_TIMEOUT:
        return UI_SCAN_TIMEOUT, BE_SCAN_TIMEOUT
    seconds = str(int(limit)) if float(limit).is_integer() else str(limit)
    unit = "second" if limit == 1 else "seconds"
    return (
        f"The scan exceeded the {seconds}-second time limit and stopped without "
        "generating partial reports.",
        f"Static scan timed out after {seconds} {unit}.",
    )
