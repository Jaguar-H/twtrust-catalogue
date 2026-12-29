# Plan — GDPR Human Involvement Agent (step by step)

Phase: 3 Solutioning · Status: **draft** · Contract: `../02-planning/human-involvement-acceptance-criteria.md`
Rulings: `../02-planning/open-questions.md` (H1–H9, pending ratification)

---

## 1. What it does, in plain words

1. The cataloguing agent finishes (success, failure or timeout).
2. The human-involvement agent starts with the same scan ID.
3. It reads the code (never runs it) and finds decisions that affect people in a legal way.
4. For each one it checks: does a human approve it first (CHK-01)? Can a human change or reject it (CHK-02)?
5. It writes two matching reports (JSON and Markdown) with one overall status: Compliant, Non-compliant or Not determined.

---

## 2. Design in one picture

```text
cataloguing run ends (any outcome)
        |
        v  (hand-off with scan ID, H1)
 HI activation gate -> target check -> own lock + 300 s timer (H4, H7)
        |
   read cataloguing report (or standalone fallback, HI-13/14)
        |
   discovery: skip output folder and both report families (H5)
        |
   classify agents + find decisions (evidence-gated, H2, H9)
        |
   check CHK-01 and CHK-02 -> roll up overall status
        |
   write JSON + MD (separate writer, H3), atomic, remove partial on failure
```

**Reuse** from the cataloguing agent: the read-only file walker, the evidence check, the atomic
write and rollback pattern, and the timer.
**Separate:** the data models, the rules file (`rules/human_involvement_patterns.yaml`, data only),
the report writer and the lock.
**Rule kept:** the core stays free of CLI, web and AI-vendor imports. Only the wiring file connects them.

---

## 3. Steps

**Step 1. Confirm the contract.** Read the new AC file. Check that every HI-01…HI-30 line has a test
planned. *Done when:* the ratification table in `open-questions.md` has H1–H9 marked by the operator.

**Step 2. Confirm the reuse points.** Read the orchestrator, walker, evidence check and writer
in the code. Check each reuse point against the design above. *Done when:* a short list says what
is reused as-is and what needs changing. Any change to shared code must keep the cataloguing tests green.

**Step 3. Fixtures first.** Create synthetic PseudoClient-like folders under `tests/fixtures/`:
- one with no decisions;
- one with a formal binding decision that has both checks;
- one with CHK-01 missing;
- one with a broken file and an unreadable file;
- one with a malformed cataloguing report.
No real client code (AGENTS.md).

**Step 4. Build in stories.** Each story ends with its tests passing.

| # | Story | Covers | Depends on |
|---|---|---|---|
| S1 | Trigger, scan ID, activation gate, hand-off on every exit | HI-01, 15, 23, H1 | — |
| S2 | Read the cataloguing report, or fall back | HI-12, 13, 14 | S1 |
| S3 | Discovery with skip rules | HI-02, 20, 21, 22, H5 | S1 |
| S4 | Classify agents (formal binding vs assistive) | HI-03, 04, 11 | S2, S3 |
| S5 | Check CHK-01 and CHK-02 with evidence gate | HI-02, 06, 19, H2 | S4 |
| S6 | Overall status roll-up | HI-07, 16, 17, 18 | S5 |
| S7 | JSON and Markdown reports, shared prefix, atomic write | HI-05, 08, 09, 26, 29, 30, H3 | S6 |
| S8 | 300 s timer, own lock, concurrency guard, clean release | HI-10, 24, 25, 27, 28, H4, H7 | S1 |
| S9 | Docs and quality gate: README limits, `scripts/check.sh`, CLI command | All, plus README | S1–S8 |

S8 can run in parallel with S3 to S7 once S1 is done.

**Step 5. Verify.**
- `./scripts/check.sh` passes.
- Run the scan on each fixture and inspect both report files.
- Hash the target folder before and after a run. It must not change (HI-05).
- Each HI line has a test that fails if the behaviour is removed.

**Step 6. Finish.** Update the README known limits. Leave everything uncommitted, as AGENTS.md requires.

---

## 4. Risks

| Risk | What we do |
|---|---|
| Classifying "formal binding" is judgement, not a fixed rule | Evidence gate (H2). Unclear means Not determined, never a guess. Decision H9. |
| The agent reads its own earlier reports | H5 skip rule, tested with a fixture that already has reports. |
| Timer and writes run past 300 s | Timer covers writing (H7). Timeout test (HI-27). |
| Shared code change breaks cataloguing | Step 2 check plus the existing test suite on every story. |
| Spec text in the repo | Contract file uses our own words and spec IDs only. |

---

## 5. Decision needed

**H9 — formal binding classification:** LLM-first with a deterministic fallback (proposed), or
deterministic rules only. Both are recorded as pending in `open-questions.md`.
