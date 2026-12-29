# Verification Plan — AC → test → method

Phase: 5/6 · Owner: QA · Local only · AC numbering per specification v1.0

Rule: an AC is covered only if its test **fails when the behaviour is deleted**. `mocked` methods
are deliberate (a 300-second wait or a real disk failure is not a test).

## 1. AC coverage matrix

| AC | Requirement | Test file | Method |
|---|---|---|---|
| AC-01 | Setting enabled → scan starts; start timestamp recorded | `test_preflight_and_lock.py`, `test_cli.py` | activation unit + CliRunner |
| AC-02 | Command → scan starts; start timestamp recorded | `test_cli.py` | CliRunner, exact started line |
| AC-03 | Agents discovered across source/config/prompt/agent files with §3.3 fields | `test_scanner_and_warnings.py` | polyglot fixture, exact counts |
| AC-04 | Zero target agents executed | `test_scanner_and_warnings.py` | AST check for import/exec/eval/subprocess + no side-effect proof |
| AC-05 | No existing file modified; writes only in output folder | `test_scanner_and_warnings.py` | sha256 tree before/after + write-path audit |
| AC-06 | Missing output folder created | `test_atomic_reporter.py` | nested missing dir |
| AC-07 | Matched pair, identical data, `Completed`, completion message | `test_atomic_reporter.py`, `test_cli.py` | MD→model parity + golden §4.2 |
| AC-08 | Whole run (inspection + both writes) ≤ `300.00` s | `test_atomic_reporter.py` | mocked clock + clamp assertion |
| AC-09 | Zero agents: both reports, total 0, `Completed`, notice set | `test_atomic_reporter.py`, `test_cli.py` | zero-agents fixture |
| AC-10 | Missing agent name → `Not determined` + warning | `test_scanner_and_warnings.py` | exact strings, attribute `Agent name` |
| AC-11 | Missing scope | `test_scanner_and_warnings.py` | attribute `Scope` |
| AC-12 | Missing data consumed | `test_scanner_and_warnings.py` | attribute `Data consumed` |
| AC-13 | Missing output | `test_scanner_and_warnings.py` | attribute `Output` |
| AC-14 | Unreadable file skipped + warning, scan continues | `test_scanner_and_warnings.py` | injected `PermissionError`; optional chmod |
| AC-15 | Malformed file skipped + warning, scan continues | `test_scanner_and_warnings.py` | broken fixtures per verified language |
| AC-16 | Prior reports retained unmodified; new prefix used | `test_atomic_reporter.py` | hash + mtime of first pair |
| AC-17 | Setting disabled + no command → zero reads, zero writes | `test_preflight_and_lock.py` | monkeypatched IO raising |
| AC-18 | Target missing → abort, zero reports | `test_preflight_and_lock.py` | nonexistent tmp path |
| AC-19 | Target root unreadable → abort, zero reports | `test_preflight_and_lock.py` | chmod (skips as root) |
| AC-20 | Output write denied → abort after inspection, zero reports | `test_atomic_reporter.py` | read-only parent / patched mkdir |
| AC-21 | Timeout → clean abort, zero partials, lock released | `test_atomic_reporter.py` | mocked clock + blocking scanner |
| AC-22 | Concurrent scan rejected; first produces exactly one pair | `test_preflight_and_lock.py` | second acquire attempt |
| AC-23 | JSON write failure → zero partial files | `test_atomic_reporter.py` | patched replace/writer |
| AC-24 | Markdown write failure → zero partial files | `test_atomic_reporter.py` | patched writer |

## 2. Non-AC tests

| Concern | Test file | Method |
|---|---|---|
| Architecture boundary (no typer/fastapi/provider in `core/**`) | `test_architecture_boundary.py` | `ast` import scan |
| Repo hygiene (no deployment artifacts, no `0.0.0.0`, no keys) | `test_repo_hygiene.py` | path + grep assertions |
| Message catalog completeness (UI, back-end, warningMessage) | `test_contract_messages.py` | constant-by-constant |
| JSON key order and derived counters | `test_models.py` | order-sensitive list compare |
| Deterministic ordering / stable IDs | `test_scanner_and_warnings.py` | two walks, identical output |
| LLM reader is the default | `test_cli.py` | unreachable endpoint → exit 2 naming `--no-llm` |
| Evidence gate | `test_llm_extractor.py`, `test_grounding.py` | grounded accept; ungrounded and hallucinated reject |
| Base install without `fastapi` | `test_cli.py` | run with the extra absent |

## 3. File map

| File | ACs |
|---|---|
| `test_preflight_and_lock.py` | AC-01, 17, 18, 19, 22 |
| `test_scanner_and_warnings.py` | AC-03, 04, 05, 10…15 |
| `test_atomic_reporter.py` | AC-06, 07, 08, 09, 16, 20, 21, 23, 24 |
| `test_cli.py` | AC-01, 02, 07, 09, 16 + exit codes |
| `test_architecture_boundary.py` | boundary |
| `test_contract_messages.py`, `test_models.py`, `test_repo_hygiene.py`, `test_llm_assist.py` | supporting |

## 4. Execution

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"

./scripts/check.sh                      # the single gate
.venv/bin/python -m pytest tests/test_atomic_reporter.py -v
```

## 5. QA sign-off questions

1. Does this test fail if the behaviour is removed? (spot-check three)
2. Does it assert contract strings, not approximations — including `warningMessage`, which differs
   from the AC back-end line?
3. Does it leave the filesystem in a known state?
4. Does it require network, root, or five minutes? (all: no; assist uses a fake)
5. Is the mocked part labelled as mocked?
