# Ambiguous Desk

Synthetic source snippets for scanning only. The SDK names and models are illustrative.
Run from the catalogue root with --target tests/fixtures/ambiguous-desk.
Use --no-llm for the offline baseline. Compare source paths, since counts can coincide.

For this exercise count a configured model-backed assistant as an agent.
All paths below are relative to src/.

| File | Intended classification | Offline result | Reason |
| --- | --- | --- | --- |
| support.py | Agent | Found | Python subclass with model and instructions |
| routing.ts | Agent | Found | Factory with explicit fields |
| archive.rs | Agent | Found | Configured summarizer, but offline scope incorrectly reads String, |
| lookup.go | Agent | Missed | Constructor with positional arguments |
| compose.py | Agent | Missed | Assistant wrapper with no agent naming signal, filtered before extraction |
| browser.py | Ordinary code | Found | Browser header parser |
| priority.py | Ordinary code | Found | Fixed threshold rule |
| notes.js | Ordinary code | Skipped by offline reader | Comment matches the discovery regex |
| billing.py | Ordinary code | Filtered out | Plain arithmetic |

The offline run found five entries, including two false positives. The model can
only assess files that pass discovery. Live model results may vary.
