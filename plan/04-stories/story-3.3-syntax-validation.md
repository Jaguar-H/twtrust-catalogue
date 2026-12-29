# Story 3.3 — Syntax validation and malformed handling

Status: Draft · Epic: E3 · Depends on: 3.2, spike S1 · ACs: AC-15

## Story
As an auditor, I want unparseable files flagged as malformed rather than silently skipped or
half-read, so the report tells the truth about coverage.

## Acceptance criteria
- [ ] A file with a syntax error in a supported language is skipped, produces one
      `Malformed file` warning for that file, and the scan continues.
- [ ] The warning's `sourceFileLocation` is the file's path relative to the target root, and
      `affectedAttribute` is `""`, and `warningMessage` is the §7.2 malformed text.
- [ ] Parsing is purely static (`tree-sitter` parse tree error flag); no import, no execution.
- [ ] JSON and YAML/TOML manifests are validated structurally (`json.loads`,
      `yaml.safe_load`); a parse exception means malformed.
- [ ] Failure of the parser library itself (unavailable grammar) must not crash the scan:
      record no malformed claim, and degrade per the spike outcome.
- [ ] At most one warning per malformed file (no duplicate rows for repeated parse passes).

## Tasks
1. Implement `validate_syntax(path, content, language) -> bool` using the treesitter pack.
2. Enumerate supported languages from what the installed pack actually exposes; unknown
      extension → treat as unstructured text (no malformed claim).
3. Tests: one broken `.py`, one broken `.ts`, one broken `.json`, one broken `.yaml`, one
      valid of each; assert warning counts exactly.
4. Record in the story file which languages were actually verified, and update README's
      coverage wording accordingly.

## Dev notes
- Honesty rule: if only JSON/YAML validation is available (S1 fallback), README and the rules
  comments must say so. Do not imply five-language syntax checking.
- `yaml.safe_load` accepts a bare scalar, so "parses" does not mean "is a config". Structural
  expectations live in the extractor, not here.
- Malformed is not unreadable: keep the two warning categories distinct (AC-14 vs AC-15).

## Definition of done
AC-15 test green, covering at least one non-Python language verified during the spike.

## Dev agent record
_pending_

## QA results
_pending_
