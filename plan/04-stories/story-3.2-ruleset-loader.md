# Story 3.2 — Ruleset loader (`rules/agent_patterns.yaml`)

Status: Draft · Epic: E3 · Depends on: 3.1, spike S1 · ACs: AC-04 (enabler)

## Story
As a maintainer, I want detection patterns in a data file, so adding a language or SDK does
not require touching core logic.

## Acceptance criteria
- [ ] `rules/agent_patterns.yaml` declares: agent path segments (`agents/`, `prompts/`),
      prompt extensions (`.md`, `.txt`, `.jinja`), manifest globs, per-language source
      extensions, and AI SDK import patterns for Python, TypeScript/JavaScript, Java, C#.
- [ ] `core/scanner.py` (or a small `rules.py` inside core) loads it with `yaml.safe_load`
      and validates the expected keys, failing with a clear domain/usage error if malformed.
- [ ] Loader accepts an alternate path so tests can inject a modified ruleset.
- [ ] A candidate is "agent-like" when it matches a path convention **or** contains a known
      SDK import **or** is an agent manifest — the rule set is documented in comments.
- [ ] Unknown/extra keys are ignored; missing required keys raise, not silently default.

## Tasks
1. Author the YAML with inline comments explaining each rule and its false-positive risk.
2. Implement `load_rules(path=None) -> Ruleset` (dataclass with compiled regexes).
3. Compile regexes once at load; keep them anchored where false positives are likely.
4. Tests: real ruleset loads; a trimmed ruleset yields fewer candidates; a malformed YAML
      raises a clear error; a ruleset missing a key raises.

## Dev notes
- Prefer explicit SDK/module names over generic words like "agent" (a file named
  `agent_registry.py` may be unrelated). Document that this is heuristic by design.
- The YAML is data, not code, so it belongs outside `core/` but is read by it — allowed by
  ADR-001 (no import of front doors; data files are fine).
- Do not include real PseudoClient SDK names or internal identifiers in the ruleset; generic,
  publicly-known SDK patterns only.

## Definition of done
Loader + validation tests green; unknown key tolerance proven; malformed file handled.

## Dev agent record
_pending_

## QA results
_pending_
