# Story 8.1 — Synthetic polyglot fixtures

Status: Draft · Epic: E8 · Depends on: 3.1, Q7 · ACs: support for AC-03…15

## Story
As a test author, I want small, readable, synthetic repos that exercise every detection and
warning path, so the suite is deterministic and contains zero client material.

## Acceptance criteria
- [ ] `tests/fixtures/complete-scan/` — agents across Python, TypeScript, Java, C# and a prompt
      file, all attributes statically determinable.
- [ ] `tests/fixtures/incomplete-scan/` — agents missing name, scope, data consumed, output, and
      one missing all four.
- [ ] `tests/fixtures/zero-agents/` — a plausible code tree with no AI-agent signals.
- [ ] `tests/fixtures/malformed/` — one syntactically broken file per verified language, plus a
      broken `.json` and `.yaml`.
- [ ] `tests/fixtures/unreadable/` — read path covered by injection; optional real-permission file.
- [ ] Everything synthetic: no real SDK names beyond publicly-known ones, no client identifiers,
      no secrets, no large files (< 50 KiB total).
- [ ] A fixture README states, per directory, which ACs it supports.

## Tasks
1. Author fixtures with trivially obvious content (e.g. `class SupportAgent`).
2. Keep counts small and exact so assertions are readable (`== 5 agents`, `== 2 warnings`).
3. Ensure the complete fixture yields zero warnings — it is the positive control.
4. Add a test asserting every fixture dir has a README entry.

## Dev notes
- Fixtures are evidence of behaviour, not scale tests; do not generate 10k files here.
- Do not copy any file from a real client codebase, even renamed. Synthesise.
- The zero-agents fixture must still contain code (functions, comments) so it is not trivially
  empty — that is the interesting case for `informationalNotice`.

## Definition of done
All fixture dirs exist with README coverage; suite passes using them.

## Dev agent record
_pending_

## QA results
_pending_
