# Technical Research — twtrust-catalogue

Phase: 1 Analysis · Owner: Analyst · Status: **findings + required spikes**

Every claim below is either (a) verified on this machine on 2026-12-28, or (b) marked
**UNVERIFIED → spike required**. No version numbers are asserted unless resolved.

---

## 1. Verified facts

| Fact | Value | How verified |
|---|---|---|
| Default `python3` | 3.15.3 | `python3 --version` |
| Usable interpreters | 3.12, 3.14, 3.15 at `/opt/homebrew/bin/` | `ls /opt/homebrew/bin/python3.*` |
| Python 3.11 | absent | same |
| `uv` | absent | `command -v uv` |
| `git` | 2.45.2 | `git --version` |
| `gh` | 2.106.0, unauthenticated | `gh auth status` |
| Target repo dir | does not exist | `ls workspace` |

**Decision:** build and test with `python3.12`. 3.15 is the system default but is the
least likely to have wheels for every dependency in the stack, so it must not be the
interpreter that defines success. Local success on 3.12 is the gate.

## 2. Stack assessment

### 2.1 Runtime dependencies

| Package | Purpose | Assessment | Spike |
|---|---|---|---|
| `typer` | Door 1 CLI | Mature, trivial surface. Note: Typer ≥0.12 changed `Optional` handling; `CliRunner` behaviour must be pinned by version, not assumption. | no |
| `pydantic` v2 | Report model, camelCase aliases via `alias_generator` + `populate_by_name` | Correct choice: one model, two renderers. Avoid v1 muscle memory (`Config` class → `model_config`). | no |
| `filelock` | Cross-process scan lock | Sufficient. Non-blocking acquire via `acquire(timeout=0)` raising `Timeout`. Lock file must live somewhere writable and out of the output folder. | no |
| `pyyaml` | `rules/agent_patterns.yaml` + `.yaml` config parsing | `safe_load` only. Note: `safe_load` accepts a bare string as valid YAML, so it cannot by itself prove "malformed" for all config files. | no |
| `tree-sitter-language-pack` | Static syntax validation across languages | **Heaviest risk.** Prebuilt-wheel availability on 3.12 macOS arm64 must be confirmed, and the exact grammar names (`java`, `c_sharp`, `typescript`, `javascript`, `python`) must be read from the installed package, not guessed. | **yes — S1** |
| *(none)* — stdlib `urllib` | OpenAI-compatible chat call (ADR-002) | No vendor SDK. A local server (Ollama/vLLM) satisfies the protocol; the client sets `temperature: 0` and asks for a JSON object. | resolved |
| `fastapi` + `uvicorn` (extra `[api]`) | Door 2 stub | Only needs to import cleanly and mount a router; no server run in v1. | no |

### 2.2 Tooling

| Package | Purpose | Note |
|---|---|---|
| `pytest` | Test runner | Fixtures must be discovered deterministically; no reliance on test ordering. |
| `pytest-asyncio` | Async orchestration/timeout tests | Only useful if the timeout design ends up async — see ADR-004, which leans thread-based. May be droppable. |
| `ruff` | Lint | Single tool for lint + format; `ruff check .` is the CI gate named in the brief. |

## 3. Spikes (must complete before the dependent story starts)

### S1 — Treesitter feasibility (blocks stories 3.2, 3.3)
1. Create `python3.12 -m venv .venv`, install `tree-sitter-language-pack`.
2. Assert liveness: `from tree_sitter_language_pack import get_parser`; enumerate available
   languages; confirm `python`, `typescript`, `javascript`, `java`, `c_sharp`.
3. Confirm that a deliberately broken snippet for each language yields `root_node.has_error`.
4. Record the resolved version into `pyproject.toml`.
5. **Fallback if unavailable:** drop the dependency, treat syntax validation as
   JSON/YAML-only, and rename the capability honestly in the README. Do not ship a
   "malformed" claim that is only format-checking for two languages while implying five.

### S2 — LLM reader feasibility (blocks story 4.3)
1. Confirm the endpoint speaks the OpenAI chat-completions shape and accepts
   `response_format: {"type": "json_object"}`.
2. Verify the grounding check is cheap enough: normalised substring search over a file's text is
   O(n·m) at worst; file size is already bounded by the scanner.
3. With no endpoint available in the build environment, ship the reader with a fake client and mark
   the real provider path **untested** in the README. Never claim a live model was validated.
4. Resolution: no SDK is needed; the client is stdlib `urllib`, so there is nothing to pin.

### S3 — Interpreter/CI matrix (blocks story 8.3)
Decide: either add 3.11 to the matrix and accept it is unverified locally, or narrow the
matrix to `3.12` (and optionally `3.13`) so CI claims match what was actually exercised.
**Recommendation:** narrow to what can be verified; a green badge on an unrun interpreter
is a lie.

## 4. Technical findings that shape the design

1. **Two renames are not one atomic operation.** `os.replace` per file is atomic; a pair
   is not. Crash between the two renames leaves a JSON without its Markdown. The design
   must therefore define a recovery/rollback rule and state the residual window rather
   than claim impossibility (ADR-003).
2. **`asyncio.wait_for` cannot interrupt blocking `os.walk` + file reads.** A timeout that
   only aborts awaits is decorative. Enforcement needs a worker thread with a cooperative
   deadline check, plus a post-deadline guarantee that the lock is released and no writer
   ran (ADR-004).
3. **`chmod 000` is not a portable "unreadable" fixture.** As root (containers, some CI)
   the file is still readable; on macOS it may behave differently again. The primary test
   should inject `PermissionError`; one optional real-permission test may be skipped when
   running as root.
4. **`filelock` on the output folder vs. on a scan key.** The lock must be keyed to the
   *target being scanned*, not the process or the output folder, otherwise two scans of
   the same target with different output paths both proceed and violate AC-22's intent.
5. **Timestamp-prefixed filenames at second resolution collide.** A "never overwrite"
   guarantee plus a second-resolution prefix is an unsolved pair; a policy decision is
   required before story 5.1 (open question Q3).
6. **YAML heuristics are data, not code.** Keeping patterns in `rules/agent_patterns.yaml`
   lets the detector evolve without touching `core/` logic, and lets tests load altered
   rulesets to prove the loader works.
7. **Warnings need stable ordering.** `WARN-NNN` numbering is meaningless if file walk
   order is filesystem-dependent. Sort paths before numbering.

## 5. Rejected alternatives

| Alternative | Why rejected |
|---|---|
| AST-only Python parsing (`ast` module) | Single-language; the brief demands polyglot coverage |
| Regex-only detection | Cheaper but cannot distinguish a mention of an agent from a definition; kept only as a supplement inside the ruleset |
| `subprocess` calls to language linters | Executes third-party tooling per file; slow and conflicts with the read-only, dependency-light posture |
| Single combined report file | Contract requires both `.json` and `.md` |
| Background daemon holding the lock | Out of scope; a file lock is sufficient for CLI-scale use |
| `asyncio` end-to-end | Adds async complexity to CPU/IO-bound static reads with no benefit |
