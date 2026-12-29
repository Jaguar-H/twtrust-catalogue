# Story 3.1 — Read-only walker with ignore set

Status: Draft · Epic: E3 · Depends on: 1.2 · ACs: AC-03, AC-04, AC-05

## Story
As the core, I want a deterministic read-only traversal of the target that yields relative paths and
never evaluates anything, so detection is stable and the evidence is untouched.

## Acceptance criteria
- [ ] Walks the target recursively and yields files in **sorted** order (stable IDs).
- [ ] Skips `.git`, `node_modules`, `.venv`, `__pycache__`, and the resolved output folder,
      at any depth.
- [ ] Opens files read-only with an explicit encoding (`utf-8`, `errors="replace"`); never
      writes, moves, deletes, or `chmod`s anything.
- [ ] Does not follow symlinks out of the target root; symlinks inside are either skipped or
      resolved only if they stay within the root (documented choice, implemented consistently).
- [ ] Never imports, `exec`s, `eval`s, or subprocesses any target content; zero PseudoClient agents
      are executed during the scan (AC-04). A test asserts no `subprocess`/`importlib`/`eval`/
      `exec` usage in `scanner.py` and `extractor.py`.
- [ ] Yields **relative** paths (POSIX form) for use in both agent and warning records.
- [ ] AC-05: hashes of every file in the fixture are identical before and after a scan.

## Tasks
1. Implement `walk(root: Path, exclude: set[Path]) -> Iterator[Path]` using `os.scandir` for
      control over errors and ordering.
2. Normalise and compare resolved paths for exclusion (handle relative vs absolute output).
3. Add a size guard: skip files above a configurable ceiling (default e.g. 2 MiB, constant in
      one place) and record them as skipped — never crash on a binary blob. Document the rule.
4. Test: nested ignored dirs at depth, output-inside-target exclusion, sorted yield, hash
      integrity via `hashlib.sha256` over the fixture tree.

## Dev notes
- Determinism matters for `PC-AGT-NNN` and `WARN-NNN` numbering; without sorting, IDs drift
  between runs on the same input.
- The ignore set (`.git`, `node_modules`, `.venv`, `__pycache__`, output folder) is an
  implementation choice, not a spec requirement. AC-03 says every declared agent definition in the
  scanned files; the ignore set defines "scanned". Document it in the README so coverage is honest.
- Doing exclusion with `Path.resolve()` on every entry is slow on deep trees; resolve the excluded
  set once and compare prefixes.
- The hash-integrity test is AC-05's primary evidence — it must hash *all* files, including
  ignored ones.

## Definition of done
AC-03 and AC-05 tests green; a test asserts no write-mode `open` exists in `scanner.py`
(static grep/AST check).

## Dev agent record
_pending_

## QA results
_pending_
