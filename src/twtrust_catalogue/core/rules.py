"""Ruleset: the data file that decides which files deserve deep inspection.

The ruleset does **not** extract anything. It narrows the walk so that a scan of
a large repository stays inside the 300 second budget and so that unrelated code
is not sent to a model. Extraction itself lives in the extractor (LLM by
default, heuristics with ``--no-llm``).
"""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

DEFAULT_RULESET = Path(__file__).resolve().parents[3] / "rules" / "agent_patterns.yaml"


def _ruleset_candidates() -> list[Path]:
    """Resolution order: explicit env var, repo checkout, current working directory."""
    candidates: list[Path] = []
    override = os.environ.get("TWTRUST_RULESET")
    if override:
        candidates.append(Path(override).expanduser())
    candidates.append(DEFAULT_RULESET)
    candidates.append(Path.cwd() / "rules" / "agent_patterns.yaml")
    return candidates


@dataclass(frozen=True)
class Ruleset:
    ignore_dirs: frozenset[str] = frozenset()
    path_segments: frozenset[str] = frozenset()
    filename_patterns: tuple[str, ...] = ()
    prompt_extensions: frozenset[str] = frozenset()
    source_extensions: frozenset[str] = frozenset()
    manifest_extensions: frozenset[str] = frozenset()
    manifest_keys: frozenset[str] = frozenset()
    sdk_markers: tuple[str, ...] = ()
    max_file_bytes: int = 2 * 1024 * 1024
    extra: dict = field(default_factory=dict)

    # ------------------------------------------------------------------
    def has_interesting_name(self, name: str) -> bool:
        lowered = name.lower()
        return any(fnmatch.fnmatch(lowered, pat.lower()) for pat in self.filename_patterns)

    def has_interesting_segment(self, parts: tuple[str, ...]) -> bool:
        lowered = {part.lower() for part in parts[:-1]}
        return bool(lowered & set(self.path_segments))

    def is_prompt_like(self, suffix: str) -> bool:
        return suffix.lower() in self.prompt_extensions

    def is_manifest_like(self, suffix: str) -> bool:
        return suffix.lower() in self.manifest_extensions

    def is_source_like(self, suffix: str) -> bool:
        return suffix.lower() in self.source_extensions


@lru_cache(maxsize=4)
def load_ruleset(path: Path | str | None = None) -> Ruleset:
    candidates = [Path(path)] if path else _ruleset_candidates()
    target = next((c for c in candidates if c.exists()), None)
    if target is None:
        # A missing ruleset must not disable the scan: fall back to a permissive
        # default that still ignores the noisy directories.
        return Ruleset(ignore_dirs=frozenset({".git", "node_modules", ".venv", "__pycache__"}))
    raw = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    return Ruleset(
        ignore_dirs=frozenset(str(x).lower() for x in raw.get("ignore_dirs", [])),
        path_segments=frozenset(str(x).lower() for x in raw.get("path_segments", [])),
        filename_patterns=tuple(str(x) for x in raw.get("filename_patterns", [])),
        prompt_extensions=frozenset(str(x).lower() for x in raw.get("prompt_extensions", [])),
        source_extensions=frozenset(str(x).lower() for x in raw.get("source_extensions", [])),
        manifest_extensions=frozenset(str(x).lower() for x in raw.get("manifest_extensions", [])),
        manifest_keys=frozenset(str(x).lower() for x in raw.get("manifest_keys", [])),
        sdk_markers=tuple(str(x) for x in raw.get("sdk_markers", [])),
        max_file_bytes=int(raw.get("max_file_bytes", 2 * 1024 * 1024)),
        extra={k: v for k, v in raw.items() if k == "version"},
    )
