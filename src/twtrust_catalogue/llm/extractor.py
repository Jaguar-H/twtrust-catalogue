"""LLM-first extraction: the model reads the document, the gate checks the answer.

The model is asked for a value *and* the exact span of the file that states it.
A value without a locatable span is discarded, so the report can only ever
contain text that exists in the scanned file - which is what keeps AC-10..13
("unavailable statically" -> ``Not determined``) honest in an LLM-first design.
"""

from __future__ import annotations

from ..core.extractor import FIELD_KEYS, Extraction, FileRef, Proposal
from ..core.grounding import gate
from .client import LlmClient, LlmError

SYSTEM_PROMPT = """\
You audit a software repository for AI agent definitions.

You are given ONE file. Decide whether the file declares an AI agent (a
configured model-backed assistant, an agent class, or a prompt/system prompt
that defines an agent). Incidental mentions of the word "agent" do not count.

Return a single JSON object with exactly these keys:

{
  "is_agent": true | false,
  "name":          {"value": "...", "evidence": "..."} | null,
  "scope":         {"value": "...", "evidence": "..."} | null,
  "data_consumed": {"value": "...", "evidence": "..."} | null,
  "output":        {"value": "...", "evidence": "..."} | null
}

Rules:
- "evidence" MUST be an exact substring copied character-for-character from the
  file content you were given. Never paraphrase, summarise or translate it.
- "value" MUST be either that same text or a shorter form that is literally
  present in the evidence. Do not invent, infer or embellish anything.
- If the file does not state a field, return null for it. A missing field is an
  acceptable and expected answer; guessing is not.
- Do not include prose outside the JSON object.
"""


class LlmExtractor:
    label = "llm"

    def __init__(self, client: LlmClient, *, max_chars: int = 32000) -> None:
        self._client = client
        self._max_chars = max_chars

    def extract(self, ref: FileRef, text: str) -> Extraction | None:
        content = text if len(text) <= self._max_chars else text[: self._max_chars]
        user = (
            f"File path (relative to the repository root): {ref.rel}\n"
            f"File extension: {ref.suffix or '(none)'}\n"
            "----- BEGIN FILE CONTENT -----\n"
            f"{content}\n"
            "----- END FILE CONTENT -----"
        )
        try:
            answer = self._client.chat_json(SYSTEM_PROMPT, user)
        except LlmError:
            # One unreadable answer must not abort a scan; the file simply
            # contributes no grounded values.
            return None

        if not _truthy(answer.get("is_agent", answer.get("isAgent"))):
            return None

        fields: dict[str, Proposal] = {}
        for key in FIELD_KEYS:
            proposal = _proposal(answer.get(key))
            if proposal is None:
                continue
            value = gate(proposal.value, proposal.evidence, text)
            if value is not None:
                fields[key] = Proposal(value, proposal.evidence)
        return Extraction(is_agent=True, fields=fields, reader=self.label)


def _truthy(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "yes", "1"}
    return bool(value)


def _proposal(raw: object) -> Proposal | None:
    if isinstance(raw, str):
        # A bare string has no evidence and can never pass the gate.
        return None
    if not isinstance(raw, dict):
        return None
    value = raw.get("value")
    evidence = raw.get("evidence")
    if not isinstance(value, str) or not isinstance(evidence, str):
        return None
    value = value.strip()
    evidence = evidence.strip()
    if not value or not evidence:
        return None
    return Proposal(value, evidence)
