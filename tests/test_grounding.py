"""The evidence gate: a model value reaches a report only if it is in the file."""

from __future__ import annotations

from twtrust_catalogue.core.grounding import gate

TEXT = """\
name: KYC screening agent
scope: Checks entity names against sanctions lists
api_key: sk-live-should-never-be-reported
"""


def test_grounded_value_is_accepted():
    assert gate("KYC screening agent", "name: KYC screening agent", TEXT) == (
        "KYC screening agent"
    )


def test_case_and_whitespace_are_insensitive():
    assert gate("KYC   SCREENING agent", "NAME: KYC screening agent", TEXT) == (
        "KYC SCREENING agent"
    )


def test_paraphrase_without_matching_evidence_is_rejected():
    assert gate("KYC onboarding bot", "name: KYC screening agent", TEXT) is None


def test_evidence_not_in_file_is_rejected():
    assert gate("KYC screening agent", "name: a line that is not here", TEXT) is None


def test_value_must_appear_in_evidence_or_text():
    scope = "scope: Checks entity names against sanctions lists"
    assert gate("Sanctions screening", scope, TEXT) is None
    assert gate("sanctions lists", scope, TEXT) is not None


def test_short_value_inside_evidence_is_accepted():
    assert gate("KYC screening", "name: KYC screening agent", TEXT) == "KYC screening"


def test_secret_assignment_is_never_accepted():
    evidence = "api_key: sk-live-should-never-be-reported"
    assert gate("api_key: sk-live-1234567890", evidence, TEXT) is None


def test_empty_inputs_are_rejected():
    assert gate("", "name: KYC screening agent", TEXT) is None
    assert gate("KYC screening agent", "", TEXT) is None
    assert gate(None, "x", TEXT) is None
