"""LLM reader wiring: grounded accept, ungrounded reject, graceful degradation."""

from __future__ import annotations

from pathlib import Path

from twtrust_catalogue.core.extractor import FileRef
from twtrust_catalogue.llm.client import LlmError, _loads_json
from twtrust_catalogue.llm.extractor import LlmExtractor

TEXT = """\
name: KYC screening agent
scope: Checks entity names against sanctions lists
"""

REF = FileRef(Path("/repo/agents/kyc.agent.yaml"), "agents/kyc.agent.yaml")


class FakeClient:
    def __init__(self, answer=None, error=None):
        self.answer = answer
        self.error = error
        self.calls = 0

    def chat_json(self, system, user):
        self.calls += 1
        if self.error:
            raise self.error
        return self.answer


def test_grounded_answer_is_accepted():
    client = FakeClient(
        {
            "is_agent": True,
            "name": {"value": "KYC screening agent", "evidence": "name: KYC screening agent"},
            "output": None,
        }
    )
    result = LlmExtractor(client).extract(REF, TEXT)
    assert result is not None and result.is_agent
    assert result.fields["name"].value == "KYC screening agent"
    assert "output" not in result.fields


def test_ungrounded_answer_is_discarded():
    client = FakeClient(
        {
            "is_agent": True,
            "name": {"value": "Totally Different Bot", "evidence": "name: KYC screening agent"},
        }
    )
    result = LlmExtractor(client).extract(REF, TEXT)
    assert result is not None and result.is_agent
    assert result.fields == {}


def test_hallucinated_evidence_is_discarded():
    client = FakeClient(
        {
            "is_agent": True,
            "name": {"value": "KYC screening agent", "evidence": "name: KYC screening agent v2"},
        }
    )
    result = LlmExtractor(client).extract(REF, TEXT)
    assert result is not None and result.fields == {}


def test_not_an_agent_returns_none():
    client = FakeClient({"is_agent": False})
    assert LlmExtractor(client).extract(REF, TEXT) is None


def test_client_error_degrades_to_no_extraction():
    client = FakeClient(error=LlmError("model said no"))
    assert LlmExtractor(client).extract(REF, TEXT) is None


def test_bare_string_is_not_accepted():
    client = FakeClient({"is_agent": True, "name": "KYC screening agent"})
    result = LlmExtractor(client).extract(REF, TEXT)
    assert result is not None and result.fields == {}


def test_prompt_contains_the_file_content():
    captured = {}

    class Capturing(FakeClient):
        def chat_json(self, system, user):
            captured["user"] = user
            return {"is_agent": False}

    LlmExtractor(Capturing()).extract(REF, TEXT)
    assert "agents/kyc.agent.yaml" in captured["user"]
    assert "name: KYC screening agent" in captured["user"]


def test_json_parsing_tolerates_fences_and_prose():
    assert _loads_json('```json\n{"is_agent": false}\n```') == {"is_agent": False}
    assert _loads_json('Here you go: {"is_agent": true}') == {"is_agent": True}
