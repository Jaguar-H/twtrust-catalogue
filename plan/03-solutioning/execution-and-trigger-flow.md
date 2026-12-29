# Execution Flow & Triggering — TWTrust AI Cataloguing Agent v1.0

Phase: 3 Solutioning · Owner: Architect · Status: **normative for implementation**
Companions: `architecture.md` (structure), `acceptance-criteria.md` (contract),
`open-questions.md` (R1–R9)

This document answers two questions in one place:

1. **How is the tool triggered?**
2. **What exactly happens, in order, once it is?**

---

## 1. The one-line answer

There is **no daemon**. The agent is a function call. Something outside it — the CLI, or an
authorised in-process caller, or (later) the HTTP route — must invoke `ScanOrchestrator.run()`.
Enabling the activation setting does not start anything; it only makes an invocation permissible.

```text
trigger  ->  ScanOrchestrator.run(ScanConfig)  ->  two report files
```

---

## 2. Trigger surfaces

| ID | Trigger | Invoked by | Requires | Status in v1 |
|---|---|---|---|---|
| **T1** | Activation setting | In-process caller / future UI host | `activation_setting=True`, a key present, then an explicit `run()` | supported |
| **T2** | Activation command | Operator in a shell | `twtrust-catalogue` installed, target path readable | **primary** |
| **T3** | HTTP request | Future UI, loopback only | `[api]` extra, caller mounts the router itself | stub, **never served** |
| **T4** | Nothing | — | — | inactive: zero reads, zero writes (AC-17) |

### 2.1 Trigger matrix (AC-01, AC-02, AC-17)

| Activation setting | Activation command | Outcome |
|---|---|---|
| disabled | absent | **Inactive.** Zero codebase files read, zero report files created (AC-17). No message. |
| disabled | present | **Scan runs** (AC-02). The command is sufficient on its own. |
| enabled | absent | **Permitted but idle.** A programmatic/API invocation may scan (AC-01); nothing starts by itself. |
| enabled | present | **Scan runs** (AC-01 + AC-02); one scan, not two. |

`[R9]` No duplicate scan: when both are true, the run is single and the started line is printed once.

### 2.2 What explicitly does **not** trigger a scan

- `pip install` / importing the package.
- Flipping the setting to enabled with no invocation (R3).
- Reading a config file.
- Any file-watch, cron, or startup hook — none exist in v1.
- `python -c "import twtrust_catalogue"` — the CLI is a leaf module, imported only by the console
  script.

---

## 3. Trigger recipes (copy-paste)

### 3.1 T2 — Activation command (primary path)

```bash
# one-time
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"

# trigger a scan
.venv/bin/twtrust-catalogue scan \
    --target /path/to/pseudoclient \
    --output /path/to/pseudoclient/reports
```

Minimal form (output defaults to `<target>/reports/`):

```bash
.venv/bin/twtrust-catalogue scan --target /path/to/pseudoclient
```

The LLM reader is the default and needs a configured endpoint. For a deterministic offline run:

```bash
.venv/bin/twtrust-catalogue scan --target /path/to/pseudoclient --no-llm
```

```bash
export TWTRUST_LLM_BASE_URL="http://127.0.0.1:11434/v1"   # loopback by default
export TWTRUST_LLM_MODEL="qwen2.5-coder:7b"
export TWTRUST_LLM_API_KEY=""                              # never committed, never logged
```

Exit code `0` on success (including `Completed with warnings`); non-zero per §6.

### 3.2 T1 — Activation setting (programmatic)

```python
from pathlib import Path
from twtrust_catalogue.core.config import ScanConfig
from twtrust_catalogue.core.orchestrator import ScanOrchestrator

config = ScanConfig(
    target=Path("/path/to/pseudoclient"),
    activation_setting=True,          # permission, not a switch
)
result = ScanOrchestrator(config).run()   # this line is the actual trigger
print(result.json_path, result.markdown_path)
```

Calling `run()` with `activation_setting=False` and no command raises the inactive condition — it
does not quietly scan (AC-17).

### 3.3 T3 — HTTP route (present, unmounted)

```python
# the caller owns the app; the package ships no server
from fastapi import FastAPI
from twtrust_catalogue.frontdoors.api import router

app = FastAPI()
app.include_router(router)      # operator's choice, loopback only
```

```bash
curl -X POST http://127.0.0.1:8000/api/v1/catalogue-scan \
  -H 'content-type: application/json' \
  -d '{"target": "/path/to/pseudoclient", "useLlm": true}'
```

No Dockerfile, no `uvicorn.run`, no `0.0.0.0`, no proxy config. If it is ever served, loopback is
the only acceptable bind (NFR-9).

---

## 4. Execution flow

### 4.1 End-to-end sequence

```text
 TRIGGER (T1 / T2 / T3)
   │
   ├─▶ [1] ACTIVATION GATE                                         AC-17
   │        setting disabled AND no command ──▶ inactive: exit 0, no output,
   │                                            no reads, no writes, no folder
   │        otherwise ──▶ continue
   │
   ├─▶ [2] PRINT "AI cataloguing scan started."                    AC-01 / AC-02
   │
   ├─▶ [3] TARGET PREFLIGHT                                        AC-18, AC-19
   │        missing / not a directory ──▶ abort, 0 files, exit 2
   │        root unreadable ───────────▶ abort, 0 files, exit 2
   │
   ├─▶ [4] ACQUIRE LOCK (non-blocking, keyed to target)            AC-22
   │        already held ──▶ reject 2nd, exit 3 (1st keeps running)
   │
   ├─▶ [5] FIX START INSTANT + PREFIX                              R6
   │        timestamp = now(); if prefix exists in output folder,
   │        wait for the next second (bounded) and re-fix
   │
   ├─▶ [6] INSPECT (read-only, sorted, deadline-checked)           AC-03, 04, 05
   │        for each file (ignoring .git, node_modules, .venv,
   │        __pycache__, output folder):
   │            read ──▶ unreadable? ──▶ WARN "Unreadable file", skip   AC-14
   │            candidate? parse ──▶ malformed? ──▶ WARN "Malformed file", skip  AC-15
   │            extract fields (LLM-first, evidence-gated; --no-llm = static)
   │
   ├─▶ [7] BUILD RECORDS                                           AC-10…13
   │        missing field ──▶ "Not determined" + "Incomplete agent details"
   │        sort, then assign PC-AGT-NNN / WARN-NNN
   │        status: any warning ──▶ "Completed with warnings"      R4
   │
   ├─▶ [8] DEADLINE CHECK (before reporting)                       AC-08 / R7
   │        budget exhausted ──▶ abort, exit 4, 0 files
   │
   ├─▶ [9] REPORT                                                 AC-06, 07, 20, 23, 24
   │        a. create output folder if missing (parent writable)   AC-06
   │        b. probe write access ──▶ denied: abort, exit 2        AC-20
   │        c. render JSON + MD from ONE model (in memory)
   │        d. write <prefix>.md.tmp  -> fsync -> replace .md
   │        e. write <prefix>.json.tmp-> fsync -> replace .json
   │           failure (d) ──▶ rollback, exit 5 MD   (AC-24)
   │           failure (e) ──▶ rollback, exit 5 JSON (AC-23)
   │           deadline in (d)/(e) ──▶ rollback, exit 4 (AC-21)
   │
   ├─▶ [10] STOP TIMER                                            AC-08
   │         duration = elapsed, 2 dp, clamp to 300.00
   │
   ├─▶ [11] RELEASE LOCK (always, in finally)                      AC-21 / AC-22
   │
   └─▶ [12] EMIT RESULT
            zero agents ──▶ zero-agent notice + both paths         AC-09
            otherwise   ──▶ completed line + both paths            AC-07 / AC-16
```

### 4.2 Where the 300 s clock runs (R7)

```text
  start instant                                     stop
        │                                              │
        ├──── [6] inspection ────[8]──── [9] reporting ─┤
                                                    duration reported
        ▲                                              ▲
   scanTimestamp                          scanDurationSeconds (≤ 300.00)
```

Inspection **and** both file writes are inside the budget. A run that finishes inspecting at 299 s
has one second to write; if it cannot, it aborts via AC-21 with zero files rather than leaving a
partial pair.

### 4.3 Message order on stdout

```text
AI cataloguing scan started.                                  <- always, once a scan starts
<0..6 deduplicated warning notices, in spec order>            <- only when present
AI cataloguing scan completed. ...                            <- success, ≥1 agent
     or: No AI agents were discovered ...                     <- success, 0 agents
/path/to/reports/agent_catalogue_audit_20261228_143015.json
/path/to/reports/agent_catalogue_audit_20261228_143015.md
```

On any error: the started line, then the single UI error line, then exit. No traceback unless
`--debug`. Warning notices are emitted **once per category per run**, never per file.

---

## 5. Abort matrix — where it stops and what it leaves

| Point | Condition | AC | Files left | Exit | UI line |
|---|---|---|---|---|---|
| [1] | setting disabled, no command | AC-17 | **none, folder not created** | 0 | *(silent)* |
| [3] | target missing | AC-18 | none | 2 | target does not exist |
| [3] | target unreadable | AC-19 | none | 2 | read access denied |
| [4] | scan already running | AC-22 | none | 3 | another scan is running |
| [8] | budget exhausted before writing | AC-08/21 | none | 4 | exceeded 5-minute limit |
| [9b] | output not writable | AC-20 | none | 2 | write access denied |
| [9d] | markdown write fails | AC-24 | none (rollback) | 5 | failed to write Markdown |
| [9e] | json write fails | AC-23 | none (rollback) | 5 | failed to write JSON |
| [9d/e] | budget expires mid-write | AC-21 | none (rollback) | 4 | exceeded 5-minute limit |

In **every** abort row, the target codebase is byte-identical afterwards (AC-05).

---

## 6. Trigger → output map

| Trigger | Reports | Stdout | Exit |
|---|---|---|---|
| T2 success, ≥1 agent | 2 files, `Completed` | started, completed, paths | 0 |
| T2 success, warnings | 2 files, `Completed with warnings` | started, notices, completed, paths | 0 |
| T2 success, 0 agents | 2 files, `Completed`, notice populated | started, zero-agent line, paths | 0 |
| T2 repeat run | 2 **new** files; prior pair untouched | as above | 0 |
| T2 any abort | **0 files** | started, error | 2/3/4/5 |
| T1 idle (setting on, no run) | none | none | n/a |
| T1 run with setting off | none | none | 0 (inactive) |
| T3 request | same as T2, HTTP detail + status | n/a | HTTP 200/4xx/5xx |

---

## 7. Operator runbook

```bash
# 1. install once
python3.12 -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"

# 2. prove the tool is wired (no scan)
.venv/bin/twtrust-catalogue --help

# 3. dry trigger against a synthetic fixture (safe, local)
.venv/bin/twtrust-catalogue scan \
  --target tests/fixtures/complete-scan \
  --output /tmp/twtrust-demo

# 4. inspect
cat /tmp/twtrust-demo/agent_catalogue_audit_*.json | head -30

# 5. re-run: verify the earlier pair is untouched (AC-16)
.venv/bin/twtrust-catalogue scan --target tests/fixtures/complete-scan --output /tmp/twtrust-demo
ls -1 /tmp/twtrust-demo

# 6. gate
./scripts/check.sh
```

Expected step-3 output shape:

```text
AI cataloguing scan started.
AI cataloguing scan completed. JSON and Markdown audit reports generated.
/tmp/twtrust-demo/agent_catalogue_audit_20261228_143015.json
/tmp/twtrust-demo/agent_catalogue_audit_20261228_143015.md
```

---

## 8. Build-order flow (what to implement in sequence)

Runtime flow above is the target; this is the order that gets there without rework.

```text
E1 contract     1.1 messages/errors -> 1.2 config+activation -> 1.3 ids -> 1.4 models
E2 guards       2.1 lock -> 2.2 target preflight
E3 inspection   3.1 walker -> 3.2 ruleset -> 3.3 malformed -> 3.4 unreadable
E4 records      4.1 static fallback -> 4.2 Not determined -> 4.3 LLM-first reader
E5 reporting    5.1 folder/prefix/AC-20 -> 5.2 renderers -> 5.3 atomic write
E6 orchestration 6.1 pipeline -> 6.2 deadline          <- first point a full scan works
E7 doors        7.1 CLI (T2) -> 7.2 API stub (T3)
E8 quality      8.1 fixtures -> 8.2 suite -> 8.3 gate -> 8.4 docs
E9 hand-off     9.1 verify, leave uncommitted
```

Trigger order matters: T2 becomes usable at 7.1; until 6.1 is done there is nothing to trigger
end-to-end. T1 works as soon as 6.1 lands (it is just `run()`). T3 is never served.

---

## 9. Open point raised by this document

`[R9]` **Message ordering vs. preflight.** AC-01/02 say the started line accompanies initiation;
AC-18/19 say the agent "attempts to start" and aborts. Ruling: the started line is printed after the
activation gate and **before** target preflight, so a missing-target run shows the started line then
the error. AC-17 prints nothing at all. Registered in `open-questions.md` for ratification.
