# Story 9.1 — Local handoff review

Status: Draft · Epic: E9 · Depends on: E8 · ACs: Definition-of-Done gate

## Story
As the owner, I want the finished project verified and left in a clean, uncommitted state, so I
can inspect it and decide what happens next — with no remote and no surprises.

## Acceptance criteria
- [ ] `./scripts/check.sh` green on `python3.12` from a clean shell.
- [ ] `twtrust-catalogue --help` and a real scan of `tests/fixtures/complete-scan` work from the
      venv, producing two reports in a temp folder.
- [ ] `git status` reviewed file-by-file: no `.env`, no secrets, no `reports/`, no `*.tmp`, no
      client material, no `.venv` tracked.
- [ ] No `.github/`, no Dockerfile/compose, no deployment manifest, no `0.0.0.0` anywhere.
- [ ] **Nothing committed, nothing pushed, no remote configured.** Confirmed with
      `git remote -v` (empty) and `git log` (unchanged).
- [ ] A short handoff note lists: what works, known limits, the exact scan command, and what was
      deliberately not done (publishing, serving, UI).

## Tasks
1. Run the DoD checklist from `05-delivery/definition-of-done.md` and record results.
2. Execute a scratch scan into a temp output dir, delete it, confirm the fixture tree hashes are
      unchanged afterwards.
3. Summarise the state to the user; **stop** and await instructions regarding any commit.
4. Do not stage files as a convenience; leaving intent ambiguous causes accidental commits.

## Dev notes
- This story exists to make the stop explicit. The prior plan ended in a push; this one ends in a
  hand-off, which is a different and safer terminal state.
- If the user later asks for a commit, follow the repository rules in `AGENTS.md` (explicit
  instruction only, no amend, no push without a separate instruction).

## Definition of done
DoD verified and recorded; project runnable locally; working tree intentional.

## Dev agent record
_pending_

## QA results
_pending_
