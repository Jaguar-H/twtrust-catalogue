# ADR-003 — Near-atomic dual-report write, folder creation, and AC-20

Status: Accepted · Date: 2026-12-28 · Phase: 3 · Revised against spec v1.0 (R5, R6)

## Context
AC-07 requires one `.json` and one `.md` sharing a prefix with identical data. AC-06 requires the
output folder to be created when missing. AC-16 requires prior reports to survive untouched.
AC-20 places the write-permission failure **after** inspection, when saving. AC-23/24 require zero
partial files after a failed write. Two renames are atomic individually, never as a pair.

## Decision

**Ownership of the late write check (R5).** Start-up preflight covers only AC-18/AC-19 (target
existence and root read access). Folder creation, permission probing, and writing all happen in
the reporter, after inspection, exactly as AC-20 describes.

**Order of operations**

```text
1  render both payloads in memory from the single AuditReport       (no file exists yet)
2  ensure_output_dir(folder):
       exists          -> probe writability -> AC-20 if denied
       missing         -> probe nearest existing parent -> AC-20 if not writable
                          -> mkdir(parents=True)                    (AC-06)
3  prefix = resolve_prefix(folder, scan_start)                      (R6)
4  write <prefix>.md.tmp, fsync
5  write <prefix>.json.tmp, fsync
6  os.replace(<prefix>.md.tmp -> <prefix>.md)        # markdown first
7  os.replace(<prefix>.json.tmp -> <prefix>.json)    # json second = pair marker
8  exception anywhere in 2-7:
       unlink only the paths this run created (tracked list)
       permission failure   -> OUTPUT_WRITE_DENIED   (AC-20)
       json-side write error-> JSON_WRITE_FAILED     (AC-23)
       md-side write error  -> MARKDOWN_WRITE_FAILED (AC-24)
       deadline expired     -> SCAN_TIMEOUT          (AC-21, via ADR-004)
```

**Ordering rationale.** Markdown commits first, JSON second, because the JSON is the machine
artifact of record: its presence implies a complete pair. A crash between steps 6 and 7 leaves a
lone Markdown — visibly incomplete — rather than a JSON that tooling would trust.

**Rollback discipline.** Never delete by glob. Only tracked paths from this run, so a failed new
run can never damage a previous successful pair (AC-16).

## Residual risk (accepted, documented)
A `SIGKILL` between the two renames can leave `<prefix>.md` without its JSON. No manifest or
journal file is permitted by the contract, so this cannot be closed without adding artifacts the
spec does not describe. Stated in README known limits.

## Consequences
- AC-20 tests force a permission failure at folder creation and at file open, asserting zero
  partial files and an unmodified target.
- AC-23/24 tests inject a writer failure at the JSON step and at the Markdown step, asserting the
  output folder contains no `agent_catalogue_audit_*` entry from that run.
- A previous run's pair must still hash-compare identical after a failed subsequent run.
