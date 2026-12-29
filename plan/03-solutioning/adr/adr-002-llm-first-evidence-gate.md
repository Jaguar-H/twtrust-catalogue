# ADR-002 — LLM-first extraction behind a mandatory evidence gate

Status: Accepted · Date: 2026-12-28 · Phase: 3 · Supersedes the two earlier drafts of this ADR
(the static-only version and the opt-in-assist version)

## Context

The tool is called an *AI cataloguing agent* and the operator requires it to read the
documents rather than only pattern-match them. The specification, however, is built on a
static premise: AC-10…13 say that when an attribute "is unavailable statically", the report must
record `Not determined` and raise an `Incomplete agent details` warning.

Read literally, those ACs forbid *any* value a model produced. Read by intent, they forbid
*ungrounded* values: the report must never contain a claim that the source does not support. The
second reading is the one that lets an LLM-first design exist without breaking the contract, and it
is only defensible if grounding is enforced mechanically rather than promised.

## Decision

1. **The model is the primary reader.** Each candidate document is sent to a configured
   OpenAI-compatible chat endpoint. The model decides whether the file declares an AI agent and
   proposes the four §3.3 fields.
2. **Every proposed value must carry evidence.** The prompt requires, for each field, the exact
   substring of the file that states it. The system then verifies that span occurs in the file
   (normalised for case, whitespace and punctuation) and that the value occurs in the span or the
   file. A proposal that fails the gate is discarded.
3. **Rejection is not an error.** The field becomes `Not determined` and produces exactly the
   AC-10…13 warning. `Not determined` therefore still means "no statically available value";
   with this design it means "no evidence in the file", which is the same requirement applied to
   a more capable reader.
4. **The gate is the only path into a report.** Model output never writes a field directly; there
   is no bypass, no "trusted" mode, and no confidence threshold that skips verification.
5. **Static extraction remains available.** `--no-llm` selects the deterministic offline
   extractor: same schema, same gate, same ACs, lower recall. It exists for air-gapped runs,
   reproducibility, and regression testing, and it is the path that keeps the base install usable
   with no model at all.
6. **One network path.** The model endpoint is the only egress. The HTTP client is stdlib
   (`urllib`), lives outside `core/`, and is never imported by it. The key is read from the
   environment only, never logged, and never written to the report.
7. **Fail fast, do not silently degrade.** If the endpoint is unreachable, the scan aborts with a
   message naming `--no-llm`. Quietly producing a lower-recall report under the LLM banner would
   make the output untrustworthy.
8. **Per-file failures degrade that file only.** A malformed or timed-out completion yields no
   grounded values for that file; the scan continues and the field warnings stand.
9. **No report field records the reader.** The key set is fixed by the specification, so
   provenance is printed by the CLI (`--debug`) and stated in the README instead.

## Consequences

- Recall on prose, comments and unusual configuration shapes is materially better than the static
  table of key aliases, which is the point of the product.
- Reports are **not byte-reproducible** when the LLM reader is used. Two runs over unchanged code
  can differ on a borderline file. This is stated as a known limit; `--no-llm` is the
  reproducible mode, and an LLM-driven run is not offered as a bit-for-bit audit artifact.
- Confidentiality becomes a deployment decision: file text leaves the process. The default
  endpoint is loopback, the README carries an explicit egress warning, and pointing at a remote
  provider is an operator choice, not an ambient default.
- Latency is per-file. Concurrency is bounded and the 300-second budget still governs the run;
  very large repositories may need `--no-llm`.
- Testing uses a fake client. The real provider path is **untested** in the suite because no
  endpoint is available in the build environment; the README says so rather than implying
  coverage.
