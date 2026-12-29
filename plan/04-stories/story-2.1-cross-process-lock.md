# Story 2.1 — Cross-process lock keyed to the target

Status: Draft · Epic: E2 · Depends on: 1.2 · ACs: AC-22

## Story
As an operator, I want a second scan of the same codebase to be refused immediately rather
than interleaved with the first, so reports stay coherent.

## Acceptance criteria
- [ ] `core/lock.py` acquires a non-blocking `filelock.FileLock` keyed to
      `sha256(resolved_target_path)`.
- [ ] Lock files live in a temp directory (e.g. `tempfile.gettempdir()`), never inside the
      scanned target, so AC-05 (target unmodified) is unaffected.
- [ ] Failure to acquire raises the concurrent-scan domain error (`SCAN_CONCURRENT`, exit 3,
      HTTP 409) with both catalog messages.
- [ ] Release happens in a `finally` on every path: success, domain error, timeout, and
      unexpected exception.
- [ ] Releasing is idempotent; double-release does not raise.
- [ ] The lock guard works as a context manager.

## Tasks
1. Implement `ScanLock(target)` with `acquire()` / `release()` / `__enter__` / `__exit__`.
2. Map `filelock.Timeout` to `ScanConcurrent`.
3. Tests: (a) acquire, attempt second → error; (b) exception inside the context → lock free
       afterwards; (c) different targets do **not** collide; (d) same target with different
       output folders **do** collide.
4. Interpreter-independent test for cross-process behaviour: spawn a subprocess that acquires
       and asserts the parent is refused (or shim with two `ScanLock` objects and document the
       limitation).

## Dev notes
- Keying on the target is the point: keying on the output folder would let two scans of the
  same tree run concurrently, defeating AC-22's intent.
- Do not delete the lockfile on release; `filelock` handles its own lifecycle and an unlink
  race can defeat mutual exclusion.
- Never write the lock into `<target>/reports/` — that violates both AC-05 and AC-20 ordering.

## Definition of done
AC-22 test green; a test proves the lock is released after a raised exception.

## Dev agent record
_pending_

## QA results
_pending_
