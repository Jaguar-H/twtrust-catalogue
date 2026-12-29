# Story 6.2 — Deadline spanning inspection and reporting

Status: Draft · Epic: E6 · Depends on: 6.1, R7, ADR-004 · ACs: AC-08, AC-21

## Story
As an operator, I want the whole run bounded at five minutes — including writing the reports — so
a pathological repository ends in a clean message rather than a hung process, a stale lock, or a
half-written pair.

## Acceptance criteria
- [ ] A single `time.monotonic()` start instant is captured with `scanTimestamp`.
- [ ] The budget (`config.timeout`, default `300.0`) covers **inspection and both report writes**
      (AC-08 / R7).
- [ ] Remaining time is checked: between walked files, before extraction, before reporting, and
      between the two report commits.
- [ ] Exceeding the budget raises `SCAN_TIMEOUT` (exit 4, HTTP 504) with both spec messages, zero
      partial files, and the lock released so a later scan can start (AC-21).
- [ ] `scanDurationSeconds` is elapsed-at-completion, two decimals; on the abort path it is exactly
      `300.00`; it can never exceed `300.00` (AC-08).
- [ ] A successful run with elapsed `299.99` is accepted; `300.01` is impossible after clamping.
- [ ] Clock and scan callable are injected; the test completes in milliseconds.

## Tasks
1. Implement the worker-thread + deadline design (ADR-004) with injected clock.
2. Add deadline checks in the reporter between the Markdown and JSON commits, and roll back on
      expiry.
3. Tests: (a) clock jumps past budget during inspection → abort, empty folder, lock free;
      (b) clock jumps past budget during reporting → abort, no pair, prior artifacts intact;
      (c) clock frozen at `299.99` → success with that duration; (d) clamp test.
4. Assert AC-21's exact UI and back-end strings.

## Dev notes
- Do not implement this with `asyncio.wait_for` around synchronous work; it would not cancel the
  scan and the test would only pass because it was authored to.
- The deadline must not be reachable *only* after inspection — the spec's 5 minutes covers writing.
- A timeout is not a write failure: keep `SCAN_TIMEOUT` distinct from AC-23/24 in both message and
  exit code.

## Definition of done
AC-08 and AC-21 green, sub-second test runtime, zero artifacts and free lock on abort.

## Dev agent record
_pending_

## QA results
_pending_
