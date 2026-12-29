# Story 7.1 — Typer CLI (Door 1)

Status: Draft · Epic: E7 · Depends on: 6.1 · ACs: AC-01, AC-02, AC-07, AC-09, AC-16 (+ error exits)

## Story
As an auditor, I want one command that tells me it started, flags anything it could not determine,
and hands me two paths, so I can attach the result to a finding and move on.

## Acceptance criteria
- [ ] `twtrust-catalogue --help` exits 0 with no configuration and no network.
- [ ] `twtrust-catalogue scan --target <path> [--output <path>] [--identifier <id>]
      [--no-llm] [--debug]`.
- [ ] Prints `AI cataloguing scan started.` exactly once, before work begins (AC-01 for the setting
      path, AC-02 for the command path).
- [ ] Prints each present warning notice (AC-10…15) **at most once**, in the spec's order,
      regardless of how many agents or files were affected.
- [ ] Success prints `AI cataloguing scan completed. JSON and Markdown audit reports generated.`
      (AC-07, and again on a subsequent retained run — AC-16), followed by both report paths.
- [ ] Zero agents prints the zero-agent notice (AC-09) instead of the completion line, plus both
      paths (both files are still written).
- [ ] Errors print only the UI message and exit with the mapped code: 2 preflight, 3 concurrent,
      4 timeout, 5 report write. No traceback unless `--debug`.
- [ ] `--debug` never alters messages, exit codes, or artifacts.
- [ ] `--no-llm` selects the deterministic extractor; without it the LLM reader is used (R8).
- [ ] An unreachable LLM endpoint exits 2 and the message names `--no-llm`.

## Tasks
1. Implement the `scan` command, exposing `app` as the console-script target.
2. Map notices by presence: build the ordered notice list from the report's warning categories.
3. `CliRunner` tests: AC-01, AC-02, AC-07, AC-09, AC-16 (second run), and one test per error exit.
4. Assert stdout ordering: started → notices → result → paths.

## Dev notes
- Deduplicate by category, not by warning row: the UI must not print six lines because six agents
  lacked scopes.
- Do not print warning counts in addition to the notices; the spec names the notices only.
- On AC-18/19 failure, print nothing that implies inspection happened.
- Keep the door thin: only `ScanConfig`, `ScanOrchestrator`, and `CatalogueError` cross the
  boundary.

## Definition of done
Every listed AC green through `CliRunner`; each error code asserted exactly once.

## Dev agent record
_pending_

## QA results
_pending_
