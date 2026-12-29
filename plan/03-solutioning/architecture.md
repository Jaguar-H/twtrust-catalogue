# Architecture — TWTrust AI Cataloguing Agent v1.0

Phase: 3 Solutioning · Owner: Architect · Status: **aligned to specification v1.0**
Decisions: `adr/` · Contract: `02-planning/acceptance-criteria.md`

---

## 1. Shape: one core, two front doors

```text
        CLI (typer)            API router (fastapi, never mounted)
             |                        |
             +-----------+------------+
                         v
                  ScanOrchestrator            <- only entry into work
                         |
   activation gate -> target preflight -> lock & deadline
                         |
            scanner (read-only walk + syntax check)
                         |
                   extractor (static; optional grounded assist)
                         |
              reporter (docs: create dir, render, atomic write)
                         |
             rules/agent_patterns.yaml (data only)
```

Dependency rules, test-enforced:

```
frontdoors -> core             (allowed)
core       -> frontdoors       (forbidden)
core       -> typer/fastapi    (forbidden, direct or transitive)
core       -> provider SDK     (forbidden; injected via a protocol)
core       -> any other network (forbidden)
```

## 2. Module responsibilities

| Module | Responsibility | Must not |
|---|---|---|
| `core/messages.py` | Every spec string: AC UI/back-end text, warningMessage text, zero-agent notice | add or reword anything |
| `core/exceptions.py` | `CatalogueError(ui, backend, exit_code, http_status)` and subclasses for AC-18…24 | import front doors |
| `core/config.py` | `ScanConfig(target, output, identifier?, activation_setting=False, timeout=300.0)` | perform IO |
| `core/ids.py` | `PC-AGT-NNN`, `WARN-NNN`, zero-padded, per-report | hold cross-report state |
| `core/timestamps.py` | display/prefix formats from an injected datetime | call `now()` internally |
| `core/schemas.py` | `AuditReport`/`AgentRecord`/`WarningRecord`, camelCase aliases, derived counters | render anything |
| `core/lock.py` | Non-blocking lock keyed to the target | write inside the target |
| `core/preflight.py` | **Target only**: exists, is a directory, root readable (AC-18/19) | create anything |
| `core/scanner.py` | Read-only deterministic walk, ignore set, syntax validation, relative paths | write, execute, follow symlinks out |
| `core/extractor.py` | `AttributeExtractor` protocol, deterministic fallback extractor, record assembly | infer, guess, or import a network client |
| `core/grounding.py` | Evidence gate: value accepted only if its span occurs in the file | be bypassed |
| `llm/` | OpenAI-compatible client and the LLM-first reader, wired by `app.py` | be imported by `core` at any scope |
| `core/reporter.py` | Output folder creation, prefix resolution, both renderings, atomic write, rollback | re-derive any value |
| `core/orchestrator.py` | Pipeline, deadline covering reporting, lock lifetime, error translation | know the CLI or HTTP |

## 3. Data model

```text
AuditReport
  report_title          = "PseudoClient AI agent catalogue audit report"   (fixed)
  scan_timestamp        : datetime        # one instant for the whole run
  report_file_name_prefix: str            # agent_catalogue_audit_yyyyMMdd_HHmmss
  target_codebase_identifier: str         # R2: target dir name or override
  scan_status           : "Completed" | "Completed with warnings"   # derived
  scan_duration_seconds : Decimal         # 2 dp, <= 300.00
  total_agents_discovered: int            # derived from agents
  warning_count         : int             # derived from warnings
  informational_notice  : str             # "" unless agents == []
  agents   : list[AgentRecord]            # PC-AGT-NNN
  warnings : list[WarningRecord]          # WARN-NNN

AgentRecord
  unique_agent_identifier, agent_name, scope, data_consumed, output,
  source_file_location (relative), scan_timestamp

WarningRecord
  warning_identifier, warning_category, source_file_location (relative),
  affected_attribute ("" for unreadable/malformed), warning_message
```

Serialization: camelCase aliases, `populate_by_name`, deterministic order, `allow_nan=False`,
duration emitted as a number with two decimals.

## 4. Pipeline (ordered, spec-faithful)

```text
1  activation gate
      setting disabled AND no explicit command -> inactive, zero reads, zero writes (AC-17)
2  target preflight -> AC-18 / AC-19 (abort before any inspection)
3  acquire lock (non-blocking) -> AC-22
4  start instant = now() -> scan_timestamp, prefix candidate, timer start (AC-01/02)
      if prefix already exists in output folder -> wait for next second (R6)
5  inspection (deadline-bounded):
      scanner.walk (relative paths, deterministic order, ignore set)
      scanner.validate (malformed files -> warnings)
      extractor.extract (agents + Not determined warnings)
      deadline check between files and before reporting
6  reporter:
      create output folder if missing (AC-06)
      verify write access -> AC-20 if denied
      render json + md from one model
      write templates, commit markdown then json, rollback on failure (AC-23/24)
7  stop timer; duration = elapsed, 2 dp, clamp to 300.00 (AC-08)
8  finally: release lock (AC-21 requires this on timeout too)
```

Key spec-driven ordering consequences:

- **Output writability is checked at step 6, not step 2** (R5 / AC-20). An unwritable folder
  costs a completed inspection before failing. Documented trade-off.
- **The deadline spans steps 5 and 6** (R7 / AC-08): both inspection and report writing must
  fit in `300.00` s.
- **AC-16 is guaranteed by the prefix rule plus non-destructive writes** — never by overwriting.

## 5. Extraction rules

**LLM-first (default, ADR-002).** One call per candidate file to an OpenAI-compatible endpoint.
The response carries, per field, a value and the exact span that states it. The gate accepts the
value only if that span occurs in the file and the value occurs in the span or the file; otherwise
the field stays missing and the AC-10…13 warning stands. Per-file failures degrade that file only;
an unreachable endpoint aborts before inspection.

**Deterministic fallback (`--no-llm`).** Precedence per field: explicit config/manifest keys →
docstrings → symbol names → comments. Prompt files derive a name from the first heading and scope
from the following paragraph. Same gate, so the same honesty guarantees apply; lower recall,
byte-reproducible output.

Relative location: `path.relative_to(target_root).as_posix()`; a file outside the root is skipped
rather than reported with an escaping path (containment rule).

Conflict rule: never emit secret-bearing values (`api_key`, `token`, `secret`, `password`), in
either mode. The assist sees the same filtered text.

## 6. Atomic write protocol (ADR-003)

```text
ensure_output_dir(folder)                   # AC-06
prefix = resolve_prefix(folder, start)      # R6, AC-16
md_tmp  = prefix.md.tmp ; json_tmp = prefix.json.tmp
render(report) -> md_text, json_text        # in memory, before any file exists
write md_tmp (fsync) -> os.replace(md_tmp, prefix.md)      # 1st commit
write json_tmp (fsync) -> os.replace(json_tmp, prefix.json) # 2nd commit = durable pair
on any failure:
    unlink every path this run created (tracked list only)
    raise AC-23 (JSON side) or AC-24 (MD side); AC-20 if permission denied at open/create
```

Residual window: a hard kill between the two renames can leave a lone Markdown. JSON commits
second so its presence implies a complete pair. Documented in README known limits.

## 7. Guards

**Lock**: `filelock` keyed by `sha256(resolved target)`, non-blocking, in the system temp dir,
released in `finally` on every path including timeout (AC-21, AC-22).

**Deadline**: worker thread + `time.monotonic()` deadline injected through config; cooperative
checks between files and before reporting; the orchestrator never calls the reporter after expiry;
`scanDurationSeconds` reports `300.00` on the abort path.

## 8. Front doors

**CLI**: one `scan` command (`--target`, `--output`, `--identifier`, `--debug`). Prints the
started line, then each present warning notice at most once in spec order, then the completion or
zero-agent line, then both report paths. Domain errors print only the UI message and exit with the
mapped code; `--debug` adds a traceback.

**API**: `APIRouter` with `POST /api/v1/catalogue-scan`, mapping domain errors to status codes.
Never mounted, no `uvicorn` runner, no container, no off-host bind (NFR-9).

## 9. Packaging

```toml
[project.scripts]
twtrust-catalogue = "twtrust_catalogue.frontdoors.cli:app"

[project.optional-dependencies]
api      = ["fastapi", "uvicorn"]
polyglot = ["tree-sitter-language-pack"]
dev      = ["pytest", "ruff", "httpx"]
```

No vendor model SDK: the client is stdlib `urllib`. No `.github/`, no Dockerfile, no deployment
manifests.

## 10. Testing architecture

| Layer | Style | ACs |
|---|---|---|
| Contract | unit, no IO | message catalog, key order, ID padding |
| Components | `tmp_path` | preflight, lock, scanner warnings, reporter rollback |
| Orchestration | injected clock & scanner | AC-08, AC-21, AC-22 |
| Door | `CliRunner` | AC-01, 02, 07, 09 + exit codes |
| Boundary | `ast` scan of `core/**` | NFR-4 |
| Integrity | sha256 of fixture tree | AC-05 |

Determinism: no sleeps in assertions, no network, no reliance on filesystem ordering, no real
clock where a value is asserted.

## 11. Known limits

1. Residual non-atomic window between the two renames (ADR-003).
2. A wedged syscall may outlive the deadline in a daemon thread; report and lock state stay correct.
3. Extraction is evidence-bound, not omniscient; `Not determined` is a correct answer.
4. An LLM-driven run is not byte-reproducible: the model may differ on a borderline file. Every
   accepted value is still grounded in the source text, so the report is defensible but not
   bit-for-bit. `--no-llm` is the reproducible mode.
5. Latency is per candidate file; very large repositories may need `--no-llm` to fit 300 s.
6. An unwritable output folder is discovered only after a full inspection (spec ordering, R5).
7. Syntax coverage equals what spike S1 proves — no more.
8. One target per invocation; no history, no incremental mode.
9. No remote, no deployment, no serving; the API router is a localhost-only stub.
