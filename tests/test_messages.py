"""The message catalog must match the specification verbatim (AC-01..24, section 7)."""

from __future__ import annotations

from twtrust_catalogue.core import messages as m


def test_ui_messages_are_verbatim():
    assert m.UI_SCAN_STARTED == "AI cataloguing scan started."
    assert (
        m.UI_SCAN_COMPLETED
        == "AI cataloguing scan completed. JSON and Markdown audit reports generated."
    )
    assert (
        m.UI_ZERO_AGENTS
        == "No AI agents were discovered in the PseudoClient codebase during the scan."
    )
    assert m.UI_TARGET_NOT_FOUND == (
        "The target codebase location does not exist. Verify the codebase path and retry."
    )
    assert m.UI_OUTPUT_WRITE_DENIED == (
        "Write access to the configured output folder is denied. "
        "No audit reports were generated."
    )
    assert m.UI_SCAN_TIMEOUT == (
        "The scan exceeded the 5-minute time limit and stopped without generating "
        "partial reports."
    )


def test_backend_messages_are_distinct_from_ui():
    assert m.BE_TARGET_NOT_FOUND == "Target codebase path not found."
    assert m.BE_SCAN_TIMEOUT == "Static scan timed out after 300 seconds."
    for ui, backend in [
        (m.UI_TARGET_NOT_FOUND, m.BE_TARGET_NOT_FOUND),
        (m.UI_SCAN_TIMEOUT, m.BE_SCAN_TIMEOUT),
        (m.UI_JSON_WRITE_FAILED, m.BE_JSON_WRITE_FAILED),
    ]:
        assert ui != backend


def test_report_warning_messages_follow_section_4_2():
    assert (
        m.WARNING_MESSAGES[m.ATTR_OUTPUT]
        == "Agent output was not extracted statically and was recorded as Not determined."
    )
    assert (
        m.WARNING_MESSAGE_MALFORMED
        == "Malformed syntax prevented static parsing; file was skipped."
    )
    assert m.WARNING_MESSAGES[m.ATTR_AGENT_NAME].startswith(
        "Agent name was not extracted statically"
    )
    assert m.WARNING_MESSAGES[m.ATTR_SCOPE].startswith(
        "Agent scope was not extracted statically"
    )
    assert m.WARNING_MESSAGES[m.ATTR_DATA_CONSUMED].startswith(
        "Data consumed was not extracted statically"
    )
    assert m.WARNING_MESSAGE_UNREADABLE == "File could not be read statically and was skipped."


def test_vocabularies():
    assert m.NOT_DETERMINED == "Not determined"
    assert m.STR_STATUS_COMPLETED == "Completed"
    assert m.STR_STATUS_WARNINGS == "Completed with warnings"
    assert m.CAT_UNREADABLE == "Unreadable file"
    assert m.CAT_MALFORMED == "Malformed file"
    assert m.CAT_INCOMPLETE == "Incomplete agent details"
    assert m.ATTRIBUTE_ORDER == ["Agent name", "Scope", "Data consumed", "Output"]


def test_warning_notice_order_matches_spec():
    order = [key for key, _ in m.UI_WARNING_NOTICES]
    assert order == [
        "Unreadable file",
        "Malformed file",
        "Agent name",
        "Scope",
        "Data consumed",
        "Output",
    ]
