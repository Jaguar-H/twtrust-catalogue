# twtrust-catalogue

TWTrust AI Cataloguing Agent v1.0 — an on-demand, read-only catalogue of the AI
agents declared in a codebase. One scan produces a matched pair of timestamped
audit reports (`.json` + `.md`) in a configured output folder.

**Local only.** This repository has no remote and is never published. There is no
CI service, no container image, no deployment manifest and no served endpoint.
Everything runs on the operator's machine.

---

## What it does

```text
trigger → preflight → lock → walk → read → extract → records → report pair
```

* **Reads** source, configuration, prompt and agent-definition files.
* **Never executes** the scanned code and never imports it.
* **Never modifies** the target. The only files it creates are the two reports
  inside the output folder.
* Records `Not determined` plus a warning when a field cannot be evidenced,
  rather than guessing.

---

## Two readers

| Reader | Flag | Properties |
|---|---|---|
| LLM (default) | *(none)* | Reads each candidate document and answers with a value **plus the exact source span** that states it. Higher recall on prose and unusual config shapes. Needs a model endpoint. |
| Static | `--no-llm` | Fixed key aliases and symbol patterns. Fully deterministic and offline. Lower recall on unstructured text. |

Both go through the same **evidence gate**: a value reaches a report only if its
supporting span (or the value itself) occurs in the scanned file. A proposal that
cannot be located is discarded and the field becomes `Not determined` with an
`Incomplete agent details` warning.

That gate is what makes LLM-first extraction compatible with a specification that
only permits statically available values.

### Model endpoint

Any OpenAI-compatible chat endpoint works. Defaults target a local server:

```bash
export TWTRUST_LLM_BASE_URL=http://127.0.0.1:11434/v1
export TWTRUST_LLM_MODEL=qwen2.5-coder:7b
export TWTRUST_LLM_API_KEY=            # empty for a local server without auth
```

The key can also be read from a file, which keeps it out of the process
environment and out of this repository:

```bash
export TWTRUST_LLM_KEY_FILE="$HOME/.config/opencode/agentworks.key"
```

`TWTRUST_LLM_API_KEY` wins when both are set; an unreadable key file exits `2`
rather than silently running unauthenticated. Neither the key nor the path is
logged, and `--model` / `--base-url` override the environment for one run.

#### Presets

**Loopback Ollama — air-gapped, reproducible, no egress.**

```bash
brew install ollama && ollama pull qwen2.5-coder:7b
.venv/bin/twtrust-catalogue scan --target <repo>
```

**Thoughtworks AgentWorks gateway — this machine's default.** Also an
OpenAI-compatible endpoint, so no code change is needed:

```bash
export TWTRUST_LLM_BASE_URL="https://api.thoughtworks.polis.thoughtworks-labs.net/v1/inference"
export TWTRUST_LLM_MODEL="deepseek-ai/DeepSeek-V4-Pro"
export TWTRUST_LLM_KEY_FILE="$HOME/.config/opencode/agentworks.key"
```

`agentworks/deepseek-v4-1-flash` is the registered fallback if the lab model is
withdrawn. OpenCode's own `opencode/*-free` models are **not** usable here: the
free tier is restricted to clients running inside OpenCode and returns HTTP 403
to anything else.

**Data egress.** Enabling the LLM reader sends file content to whatever endpoint
`TWTRUST_LLM_BASE_URL` points at. Keep it on loopback for a Confidential
engagement; point it at a remote provider only with an explicit data-handling
decision. The key is read from the environment or a key file only, and is never
logged or written to a report.

#### Model choice is a budget decision

Per-file latency on short, well-formed agent files, with 4 grounded fields:

| Model | Latency | Recall | Notes |
|---|---|---|---|
| `deepseek-ai/DeepSeek-V4-Pro` | 2.4–3.4 s | 4/4 | fastest; not in the local OpenCode catalog |
| `agentworks/deepseek-v4-1-flash` | 5.2–6.4 s | 4/4 | registered; ~2× slower |
| `agentworks/gpt-oss-120b` | — | 3–4/4 | drops a field on some files |
| `zai-org/GLM-5.4` | 10.4–15.7 s | 4/4 | slow enough to miss the 300 s budget |
| `agentworks/qwen3-8-27b` | — | **missed a real agent class** | silent false negative |

At 4-way concurrency a 120-candidate repository costs roughly 90 s on
`DeepSeek-V4-Pro`, 150 s on `deepseek-v4-1-flash`, and about 330 s on `GLM-5.4`
— which exceeds the 300 s budget and fails the run. Measure before switching.

That short-file number **understates the real cost**: a full run over a
120-candidate repository took **207 s** on `DeepSeek-V4-Pro` (≈6.9 s/file), because
real documents are longer than a fixture. Extrapolating that, `GLM-5.4` would
need roughly 600 s and cannot finish inside the specification's budget at all.
Budget from a measured run over the actual target, not from the table.

---

## Install and run

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"

.venv/bin/twtrust-catalogue scan --target /path/to/pseudoclient
```

The output folder defaults to `<target>/reports`.

```bash
# explicit output folder and identifier
.venv/bin/twtrust-catalogue scan \
    --target /path/to/pseudoclient \
    --output /path/to/pseudoclient/reports \
    --identifier pseudoclient-eu-bank

# offline, deterministic
.venv/bin/twtrust-catalogue scan --target /path/to/pseudoclient --no-llm

# opaque failures
.venv/bin/twtrust-catalogue scan --target /path/to/pseudoclient --debug
```

Exit codes: `0` success (including `Completed with warnings`), `2` validation
failure (target missing/unreadable, output unwritable, model endpoint
unavailable), `3` scan already running, `4` configured scan budget exceeded, `5`
report write failure.

The default production scan budget is 300 seconds. Use `--timeout 10` for a
10-second budget during local testing. The scanner checks the deadline between
operations. An in-flight LLM request can delay the timeout message until the
request finishes or reaches `TWTRUST_LLM_TIMEOUT` (default 60 seconds).

---

## Reports

```text
agent_catalogue_audit_20261228_143015.json
agent_catalogue_audit_20261228_143015.md
```

Identical data, same prefix. Prior reports are never overwritten: a repeat scan
in the same second waits for the next second rather than suffixing or clobbering.

Warning text comes from the specification's own example (`section 4.2`), which
differs from the AC diagnostic lines. Both families exist in
`src/twtrust_catalogue/core/messages.py`; only the section 4.2 strings are
written into a report.

That wording is fixed by the specification, so an LLM-driven run still says
"was not determined statically" for a value the model proposed but could not
evidence. Read it as "no evidenced value exists in the file" — the sentence, not
the mechanism, is the contract.

---

## GDPR human involvement assessment (spike)

After every cataloguing run, the `scan` command also runs a second assessment on the
same codebase. It checks formal binding AI decisions for a human review gate (CHK-01)
and a human override (CHK-02), and writes a matched pair of reports named
`gdpr_human_involvement_audit_yyyyMMdd_HHmmss.json` and `.md`.

```text
twtrust-catalogue scan   --target <codebase> --no-llm   # cataloguing, then the assessment
twtrust-catalogue assess --target <codebase>            # assessment only (no cataloguing report)
```

* Patterns live in `rules/human_involvement_patterns.yaml`.
* Contract: `plan/02-planning/human-involvement-acceptance-criteria.md`.
* The codebase is read, never executed or changed.

## Layout

```text
src/twtrust_catalogue/
├── core/            framework-free: rules, scanner, extractor seam, grounding,
│                    reporter, orchestrator, report models, messages
├── llm/             OpenAI-compatible client + LLM extractor (never imported by core)
├── frontdoors/      Typer CLI (primary) and an unmounted loopback-only router
└── app.py           wiring: chooses the reader, then runs the pipeline
rules/agent_patterns.yaml   which files are worth reading (data, not logic)
plan/                       BMAD plan: brief, PRD, ACs, ADRs, 25 stories
```

`core/` must not import `typer`, `fastapi`, `urllib`, `socket`, any model vendor,
or the `llm` package. A test enforces this.

---

## Known limits

1. Static extraction is heuristic; `Not determined` is a correct answer.
2. The LLM reader is non-deterministic. Clear-cut files are stable, but on an
   ambiguous one two runs over unchanged code can return different grounded
   fields — or differ on whether the file is an agent at all. An LLM-driven run
   is therefore **not** a byte-reproducible audit artifact. Use `--no-llm` when
   reproducibility matters more than recall.
3. A single scan has no memory of earlier scans: no cache, no history, no
   incremental mode. The scanner skips the configured output folder inside the
   target, whether paths are relative or absolute. Anywhere in the target, it
   also skips files named `agent_catalogue_audit_YYYYMMDD_HHMMSS.json` or
   `agent_catalogue_audit_YYYYMMDD_HHMMSS.md`, even if the output folder changes.
   This check uses the filename alone.
4. Large repositories may not fit the 300-second budget with the LLM reader,
   because every candidate file is one model call. `--no-llm` scans are bound by
   disk speed instead.
5. Syntax validation covers Python, JSON, YAML and TOML out of the box. Other
   languages are validated only when `tree-sitter-language-pack` is installed
   (`pip install -e ".[polyglot]"`); otherwise they are treated as valid.
6. The report has no field recording which reader produced it — the key set is
   fixed by the specification. The CLI prints it (and the resolved model) under
   `--debug`.
7. The API router is a stub: it is never served by this package, and it rejects
   any non-loopback client.
8. The test suite makes no live model call: the client is faked so the suite runs
   offline and deterministically. The request/response shape has been exercised
   by hand against one OpenAI-compatible gateway (the AgentWorks endpoint above),
   but not against every endpoint, and not as part of `check.sh`.
9. There is no `.env` loader. Configuration comes from exported variables or
   `--model` / `--base-url`; `.env.example` is documentation only, and a real
   `.env` in this repository fails the hygiene check.
10. The gate guarantees a value **exists in the file**, not that it is
    *meaningful*. On a terse code file the model may quote a type annotation
    (`filing: dict`) as `Data consumed`. It is traceable, so it passes, but a
    human would phrase it better. Prefer prose-bearing files and review rows
    drawn from bare code.
11. **Human-involvement assessment (spike, story 1):** the agent is deterministic
    only (ruling H9). It finds decisions by pattern, so it can miss a decision with
    no obvious keyword, and it can flag an assistive helper whose code happens to
    use words such as `approve(`. Each hit is given by line number so a reviewer
    can judge it.
12. An **Absent** result means "not found in the files searched" (ruling H2, pending
    ratification). The summary states how many files were searched. It is not proof
    that no review gate exists.
13. The assessment has no 300-second limit and no lock of its own yet (story 3,
    rulings H4 and H7). Two assessments started on the same target are not guarded
    against each other.
14. The HTTP front door does not run the assessment. The hand-off is wired in the
    CLI (`scan`) only.
15. The cataloguing report is unchanged. The scan instance identifier appears only
    in the human-involvement reports (ruling H10).
16. When cataloguing fails, the assessment still runs and writes its own report
    with a missing or malformed warning. Such a run can leave a human-involvement
    report in the output folder with no cataloguing report beside it.

---

## Checks

```bash
./scripts/check.sh
```

Ruff, the full pytest suite, and a hygiene pass (no secrets, no deployment
artifacts, no wildcard bind address, no `.env`).

## Documents

- `plan/00-index.md` — BMAD phase map and open rulings
- `plan/02-planning/acceptance-criteria.md` — canonical AC contract, field tables, message families
- `plan/03-solutioning/execution-and-trigger-flow.md` — trigger model and ordered runtime flow
- `plan/03-solutioning/architecture.md` — module boundaries and known limits
- `plan/04-stories/` — 25 implementation stories

### Content discovery limits

Both modes locally read configured source extensions (including Go and Rust) up to
the file size limit, even outside agent folders. Existing path matches still qualify.
Additional files with agent declarations, constructor calls, agent metadata or SDK
markers alongside instructions can also reach the configured LLM. Comments can
trigger matches and custom wrappers can be missed. Offline extraction may still
miss candidates, particularly outside Python.
