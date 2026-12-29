"""The ``--no-llm`` path: deterministic, offline extraction."""

from __future__ import annotations

from pathlib import Path

from twtrust_catalogue.core.extractor import StaticExtractor, humanise
from twtrust_catalogue.core.rules import load_ruleset
from twtrust_catalogue.core.scanner import read_text, walk

FIXTURES = Path(__file__).parent / "fixtures" / "complete-scan"


def _extract(rel: str):
    rules = load_ruleset()
    ref = next(ref for ref in walk(FIXTURES, rules) if ref.rel == rel)
    return StaticExtractor(rules).extract(ref, read_text(ref))


def test_manifest_extracts_all_four_fields():
    result = _extract("agents/kyc_screening.agent.yaml")
    assert result is not None and result.is_agent
    assert result.fields["name"].value == "KYC screening agent"
    assert result.fields["scope"].value == "Checks entity names against sanctions lists"
    assert "corporate registry" in result.fields["data_consumed"].value
    assert result.fields["output"].value == "Risk flag with rationale"


def test_python_class_name_and_docstring():
    result = _extract("agents/onboarding_verification_agent.py")
    assert result is not None and result.is_agent
    assert result.fields["name"].value == "Onboarding verification agent"
    assert result.fields["scope"].value.startswith("Verifies submitted corporate")
    assert "data_consumed" not in result.fields
    assert "output" not in result.fields


def test_prompt_file_uses_heading_and_paragraph():
    result = _extract("prompts/summarise_filing.md")
    assert result is not None and result.is_agent
    assert result.fields["name"].value == "Filing summariser"
    assert result.fields["scope"].value.startswith("Produces a two-paragraph summary")


def test_non_agent_manifest_returns_none():
    rules = load_ruleset()
    tree = Path(__file__).parent / "fixtures" / "zero-agents"
    ref = next(ref for ref in walk(tree, rules) if ref.rel == "agents/empty_config.yaml")
    assert StaticExtractor(rules).extract(ref, read_text(ref)) is None


def test_humanise():
    assert humanise("OnboardingVerificationAgent") == "Onboarding verification agent"
    assert humanise("KYC") == "KYC"
