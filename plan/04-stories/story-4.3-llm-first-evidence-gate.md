# Story 4.3 — LLM-first reader with an evidence gate

Status: Implemented · Epic: E4 · Depends on: 4.1, 4.2, R8, ADR-002 · ACs: AC-03, AC-10…13
(must not alter any AC outcome)

## Story
As an operator, I want the agent to actually read the codebase documents, so the catalogue reflects
agent definitions written in prose or unusual configuration rather than only the shapes my static
rules happen to know.

## Acceptance criteria
- [x] The LLM reader is the default. `--no-llm` selects the deterministic extractor instead.
- [x] Each candidate file is sent once to a configured OpenAI-compatible endpoint
      (`TWTRUST_LLM_BASE_URL`, `TWTRUST_LLM_MODEL`, optional `TWTRUST_LLM_API_KEY`).
- [x] The model returns, per field, a value **and** the exact source span that states it.
- [x] **Evidence gate:** a value is written only if its span occurs in the file (case-,
      whitespace- and punctuation-insensitive) and the value occurs in that span or the file.
      Anything else is discarded.
- [x] A discarded value leaves `Not determined` plus the AC-10…13 warning, unchanged in wording.
- [x] No statically grounded value is ever overwritten by a later proposal.
- [x] No report field is added; no warning category is added.
- [x] A per-file model failure (timeout, transport, malformed completion) yields no values for
      that file and does not abort the scan.
- [x] An unreachable endpoint aborts before inspection with a message naming `--no-llm`.
- [x] `core/` never imports the client; the boundary test forbids `urllib`, `socket` and vendor
      names inside `core/**`.
- [x] Tests use a fake client: grounded accept, ungrounded reject, hallucinated evidence reject,
      bare-string reject, failure degrade, prompt contains the file content.

## Tasks
1. `AttributeExtractor` protocol in `core/extractor.py`: `extract(ref, text) -> Extraction | None`.
2. Grounding in `core/grounding.py`: normalisation, secret-assignment rejection, value/evidence
   containment.
3. `llm/client.py`: stdlib HTTP client, `ping()` for fail-fast, JSON extraction that tolerates
   fenced or chatty completions.
4. `llm/extractor.py`: the prompt, the response schema, the gate application.
5. `app.py`: reader selection and the preflight-before-ping ordering.
6. Bounded concurrency in the orchestrator with deterministic result ordering.

## Dev notes
- The prompt must demand verbatim evidence and must say that `null` is the expected answer when a
  field is not stated. Do not soften that to improve recall numbers.
- Keep the gate strict. A paraphrase is a rejection; that is the difference between a catalogue
  and a guess.
- Do not send binary or oversized files: the walker filters by extension and size first.
- Fail fast on an unreachable endpoint. A silent fallback makes the report's provenance unknowable.

## Definition of done
All listed tests green; the suite makes no live provider call; with `--no-llm` the output is
byte-identical across runs; the boundary test passes.

## Dev agent record
Implemented in `src/twtrust_catalogue/llm/` and `src/twtrust_catalogue/app.py`. The provider path is
untested against a live endpoint (none available in the build environment); the fake-client tests
cover the gate and failure behaviour. Recorded as a known limit in the README.

## QA results
80 tests green. Grounding, rejection, degradation and boundary cases covered.
