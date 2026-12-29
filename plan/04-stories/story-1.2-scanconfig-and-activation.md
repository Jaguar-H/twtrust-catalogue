# Story 1.2 — ScanConfig and the two activation inputs

Status: Draft · Epic: E1 · Depends on: R3 · ACs: AC-01, AC-02, AC-17

## Story
As the product owner, I want scanning to be disabled by default and triggered either by the
configuration flag or by an explicit command, so installing the package can never cause a silent
read of a codebase.

## Acceptance criteria
- [ ] `ScanConfig` mirrors spec §3.1: `target: Path` (mandatory), `output: Path` (default
      `<target>/reports`), `activation_setting: bool = False`, plus `identifier: str | None`
      (R2 override), `use_llm: bool = True` (R8), `llm: LlmConfig`, and `timeout: float = 300.0`.
- [ ] Two accepted triggers exist: `activation_setting=True` (AC-01) and an explicit
      `activation_command=True` (AC-02, set by the CLI). Both initiate one scan.
- [ ] `activation_setting=False` **and** `activation_command=False` → the orchestrator is never
      entered: zero file reads, zero writes, zero lock attempts, no output folder created (AC-17).
- [ ] Enabling the setting does **not** start background work, watch the filesystem, or schedule
      anything (R3).
- [ ] `output` resolves once, in one place, to an absolute path; `reports/` is relative to the
      target root per §3.1.
- [ ] `timeout <= 0` is a usage error, not a scan error.
- [ ] `use_llm` defaults to `True` and only affects extraction strategy (story 4.3); it never
      changes the report schema, the warning set, or the exit codes.
- [ ] `LlmConfig.from_env()` reads `TWTRUST_LLM_BASE_URL`, `TWTRUST_LLM_MODEL`,
      `TWTRUST_LLM_API_KEY`, `TWTRUST_LLM_TIMEOUT`; the base URL defaults to loopback.

## Tasks
1. Implement `core/config.py` with validation and single-point path resolution.
2. Model the trigger as data (`activation_setting`, `activation_command`) rather than inferring
      intent from callers.
3. AC-17 test: monkeypatch `Path.open`, `os.scandir`, `os.stat` to raise on use; assert none are
      called and the output folder does not exist afterwards.
4. AC-01/AC-02 tests: each trigger alone produces exactly one scan.

## Dev notes
- AC-17 says "reads zero codebase files and creates zero audit report files" — assert both, and
  also assert no output folder is created, which is the stronger, safer reading.
- Do not add environment-variable loading in v1. `.env.example` documents nothing but placeholder
  paths, because there is no provider to configure.
- `activation_command` is internal wiring for the CLI; it is not a documented report field.

## Definition of done
AC-17 test green and provably red if the gate is deleted; AC-01 and AC-02 each independently green.

## Dev agent record
_pending_

## QA results
_pending_
