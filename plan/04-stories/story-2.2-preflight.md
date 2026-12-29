# Story 2.2 — Target preflight (AC-18, AC-19 only)

Status: Draft · Epic: E2 · Depends on: 1.1, 1.2 · ACs: AC-18, AC-19

## Story
As an operator, I want a scan to abort before inspecting anything when the target path is wrong or
unreadable, so a typo can never produce a misleading empty report.

## Acceptance criteria
- [ ] Target path missing, or not a directory → `TARGET_NOT_FOUND`: UI text, back-end text, exit 2,
      HTTP 404. Zero JSON, zero Markdown files written.
- [ ] Target root not readable → `TARGET_READ_DENIED`: exit 2, HTTP 403. Zero reports.
- [ ] Checks run before the lock is taken? — **no**: after the lock, before any traversal, so a
      concurrent scan is rejected first (AC-22 precedence is deliberate and asserted).
- [ ] Preflight creates nothing: no output folder, no lock file inside the target, no temp files.
- [ ] Order is fixed: exists → is-directory → readable at the root, so the reported error is the
      first real problem.
- [ ] Output-folder writability is **not** checked here (R5/AC-20 — that is story 5.1).

## Tasks
1. Implement `preflight_target(config) -> None` raising the AC-18/AC-19 domain errors.
2. Readability = `os.access(root, R_OK | X_OK)` plus one directory-listing attempt, so `r` without
      `x` is caught.
3. Tests with `tmp_path`: missing path, file-instead-of-directory, `chmod 0o000` root (skip when
      `geteuid() == 0`, per O2/Q7 policy).
4. Assert post-failure state: target tree unchanged, no `reports/` created, no report files.

## Dev notes
- AC-19 speaks of the **root** target location; per-file unreadability is a warning (AC-14), not a
  preflight failure. Keep the distinction sharp.
- Do not probe writability by creating a file — the brief forbids probe artifacts, and AC-20 is
  checked later by the reporter anyway.
- Removing this check must make the tests fail; assert exact UI *and* back-end strings.

## Definition of done
AC-18 and AC-19 green, exact strings asserted, no artifacts on failure.

## Dev agent record
_pending_

## QA results
_pending_
