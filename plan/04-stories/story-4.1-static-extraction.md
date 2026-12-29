# Story 4.1 — Static metadata extraction

Status: Draft · Epic: E4 · Depends on: 3.2, 3.3 · ACs: AC-04

## Story
As an auditor, I want each discovered agent's name, scope, data consumed, and output read
statically from the code, so the inventory is evidence-based rather than guessed.

## Acceptance criteria
- [ ] Extraction follows a fixed precedence: explicit config/manifest keys → docstrings →
      class/function/symbol names → leading comments.
- [ ] Config-style manifests (`*.agent.yaml`, `agents/*.json`, keys such as `name`, `scope`,
      `data_consumed`/`inputs`, `output`/`outputs`) yield the strongest signal.
- [ ] Prompt files under `prompts/` are recognised with name derived from the filename stem and
      `scope` from the first heading/description when present.
- [ ] Code files matching SDK patterns yield a name from the enclosing class/function and a
      scope from its docstring if present.
- [ ] Each extracted value records no provenance in the report (the contract has no field for
      it) but the extractor returns it internally for debugging.
- [ ] `sourceFileLocation` is the **relative** path of the defining file within the target root
      (POSIX separators), per §3.3.
- [ ] Every field is `str | None`; extraction never fabricates a value to avoid a warning.
- [ ] Extraction is purely static: no import, no execution, no model, no network (ADR-002).

## Tasks
1. Implement precedence-based candidate sources, returning the first non-empty value per field.
2. Normalise values: strip whitespace, collapse newlines, cap length (constant, e.g. 200 chars)
      with an ellipsis, so tables do not explode.
3. Tests over a polyglot fixture: one fully-described agent per language family plus prompt
      file; assert exact expected values.
4. Do not parse code with regexes alone where a structural parse is cheap — but do not build a
      mini-compiler either; a bounded, commented heuristic is the target.

## Dev notes
- Scope creep risk: this is the story most likely to grow. Bound it to the four attributes in
  the contract plus location; nothing else is reportable in v1.
- `dataConsumed` and `output` may be lists in manifests; join deterministically (`", "`) rather
  than `repr()` a Python object.
- Never read `.env` values from the target as "data consumed" — that would leak secrets into a
  report. Exclude obvious secret-bearing keys (`api_key`, `token`, `secret`, `password`).

## Definition of done
AC-04 green across the polyglot fixture; a test proves secret-like keys are never emitted.

## Dev agent record
_pending_

## QA results
_pending_
