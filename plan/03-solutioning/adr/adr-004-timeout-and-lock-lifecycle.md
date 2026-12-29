# ADR-004 — Deadline and lock lifecycle (AC-08, AC-21, AC-22)

Status: Accepted · Date: 2026-12-28 · Phase: 3 · Revised against spec v1.0 (R7)

## Context
AC-08 requires a standard scan to **finish inspection and write both reports** within `300.00`
seconds of the scan start timestamp. AC-21 requires a clean abort with zero partial files when the
limit is exceeded, and explicitly requires releasing the concurrency lock. AC-22 requires a second
attempt to be rejected while the first completes normally.

A static scan is blocking work (`os.scandir`, `read`, parse), so an async timeout cannot interrupt
it. And the budget covers the report write, so the deadline cannot simply stop at "inspection done".

## Decision

**Lock**
- `filelock.FileLock(<tempdir>/twtrust-catalogue-<sha256(target)>.lock)`.
- Non-blocking acquire (`timeout=0`); `filelock.Timeout` → `SCAN_CONCURRENT` (exit 3, HTTP 409).
- Released in the orchestrator's `finally`, wrapping inspection **and** reporting.
- Keyed to the target, not the process or output folder, so two scans of one tree collide even
  with different output folders. Lock files never live inside the target.

**Deadline**
- One `time.monotonic()` start instant, captured with the `scanTimestamp` (so the recorded
  duration and the displayed timestamp describe the same run).
- Inspection runs in a worker thread; the orchestrator waits on an event with the remaining
  budget. Cooperative `deadline.check()` calls run between files and between extraction stages.
- **Before starting the report write**, remaining time is checked. If it is exhausted →
  `SCAN_TIMEOUT` with zero files.
- The reporter checks the deadline again **between** the Markdown and JSON commits; if it expires
  mid-write, it rolls back everything this run created and raises `SCAN_TIMEOUT`.
- `scanDurationSeconds` = elapsed at successful completion, quantized to 2 dp; it is `300.00`
  exactly on the abort path and can never exceed it.
- Clock and scan callable are injected, so AC-08/AC-21 tests run in milliseconds.

## Consequences
- AC-21 test: injected scanner blocks on an event, clock advanced past the deadline → timeout
  error, empty output folder, lock immediately acquirable.
- AC-08 test: injected clock freezes just under `300.00` → success with duration ≤ `300.00`; a run
  whose clock jumps past the budget → abort, no files.
- A wedged syscall may outlive the deadline in a daemon thread; the process still exits, the lock
  still releases, and no report exists. Documented limit, not a silent one.
