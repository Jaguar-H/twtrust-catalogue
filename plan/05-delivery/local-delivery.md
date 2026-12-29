# Local Delivery — no remote, no publish

Phase: 6 · Owner: Dev + QA · Decision date: 2026-12-28 · Status: **policy**

## 1. Decision

`twtrust-catalogue` is a **local working tree**. There is no GitHub repository, no remote, no
push, no tag, no release, and no deployment of either front door.

This supersedes the source plan's Phase 6 ("Create GitHub Repo") and its `gh repo create …
--private --source=. --remote=origin --push` step.

## 2. What is therefore never run

```text
gh repo create
gh repo edit / gh release create
git remote add / git push / git push --tags
git tag
docker build / docker compose up
uvicorn --host 0.0.0.0 ...   (or any off-host bind)
```

## 3. Working tree state at hand-off

| State | Expected |
|---|---|
| Files present | package, tests, fixtures, docs, `plan/` |
| `git init` | done once, branch `main` |
| commits | none, unless the user explicitly asks |
| `git remote -v` | empty |
| staged files | none — intent stays unambiguous |
| `.venv/` | present locally, ignored |
| `reports/` | ignored, never created inside the repo |

Rationale for a clean local `git init` without a commit: it makes `git status`/`git diff`
usable for review while keeping history entirely under the user's control.

## 4. Front-door surface policy

- **CLI:** the only supported entry point. Runs locally from the venv.
- **API router:** present as an `APIRouter` in `frontdoors/api.py`, importable with the `[api]`
  extra, **never mounted** by any shipped entrypoint. No server runner, no container, no config.
  If it is ever used, loopback is the only acceptable default.
- Consequence: nothing in this project listens on a network interface as delivered.

## 5. If expectations change later

Publishing is a separate decision with its own consequences (confidentiality review, secret scan,
owner/name/visibility confirmation). It is **not** a continuation of this plan. If it is ever
wanted, it needs a fresh instruction and a new checklist, including:

1. Confirm owner/org, repository name, and visibility (default private).
2. Re-run the hygiene scan over every file, including `plan/`.
3. Confirm no client specification text leaked into stories or docs.
4. Explicit user authorisation before the first commit and again before the push.

Nothing in this plan set authorises any of that.

## 6. Hand-off checklist

- [ ] `./scripts/check.sh` green on `python3.12`.
- [ ] Scratch scan demo run, output outside the repo, then removed.
- [ ] `git remote -v` empty.
- [ ] `git status` reviewed: no secrets, no `.env`, no `reports/`, no `*.tmp`.
- [ ] Summary delivered: what works, known limits, exact scan command, what was not done.
