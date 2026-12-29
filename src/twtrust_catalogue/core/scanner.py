"""Read-only traversal and syntax validation.

Nothing here interprets an agent. The sorted walk skips vendored directories,
the output folder and prior catalogue reports. It yields paths relative to the
target root (spec section 3.3). Syntax validation exists only so that AC-15 can
be satisfied: an unparseable file is skipped with a warning instead of being fed
to the extractor.
"""

from __future__ import annotations

import ast
import json
import os
import re
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import yaml

from .rules import Ruleset
from .timestamps import PREFIX_STEM

_REPORT_FILENAME = re.compile(
    re.escape(PREFIX_STEM) + r"_[0-9]{8}_[0-9]{6}\.(?:json|md)"
)


@dataclass(frozen=True)
class FileRef:
    path: Path
    rel: str

    @property
    def suffix(self) -> str:
        return self.path.suffix

    @property
    def name(self) -> str:
        return self.path.name


@dataclass(frozen=True)
class Unreadable:
    rel: str
    error: str


def walk(
    root: Path,
    rules: Ruleset,
    *,
    include_sources: bool = False,
    exclude: tuple[Path, ...] = (),
) -> Iterator[FileRef]:
    """Yield every readable candidate file, depth-first, name-sorted."""
    # Resolve once so scandir paths and exclusions share the same base.
    root = Path(root).resolve()
    try:
        excluded = frozenset(p.resolve() for p in exclude if p is not None)
    except OSError:  # pragma: no cover - defensive
        excluded = frozenset()

    def recurse(directory: Path, prefix: tuple[str, ...]) -> Iterator[FileRef]:
        try:
            entries = sorted(os.scandir(directory), key=lambda e: e.name)
        except OSError:
            return
        for entry in entries:
            try:
                is_dir = entry.is_dir(follow_symlinks=False)
            except OSError:
                continue
            if is_dir:
                if entry.name.lower() in rules.ignore_dirs:
                    continue
                if Path(entry.path) in excluded:
                    continue
                yield from recurse(Path(entry.path), (*prefix, entry.name))
                continue
            if not entry.is_file(follow_symlinks=False):
                continue
            if _REPORT_FILENAME.fullmatch(entry.name):
                continue
            rel_parts = (*prefix, entry.name)
            ref = FileRef(Path(entry.path), "/".join(rel_parts))
            if not (include_sources and rules.is_source_like(ref.suffix)) and not is_candidate(
                ref, rules, rel_parts
            ):
                continue
            try:
                size = entry.stat(follow_symlinks=False).st_size
            except OSError:
                yield ref  # let the reader report it as unreadable
                continue
            if size > rules.max_file_bytes:
                continue
            yield ref

    yield from recurse(root, ())


def is_candidate(ref: FileRef, rules: Ruleset, parts: tuple[str, ...]) -> bool:
    """Cheap pre-filter: could this file plausibly declare an AI agent?"""
    if rules.has_interesting_name(ref.name):
        return True
    if rules.has_interesting_segment(parts):
        if (
            rules.is_prompt_like(ref.suffix)
            or rules.is_manifest_like(ref.suffix)
            or rules.is_source_like(ref.suffix)
            or ref.suffix == ""
        ):
            return True
    return False


# ---------------------------------------------------------------------------
# Reading and syntax validation
# ---------------------------------------------------------------------------
_AGENT_SIGNAL = re.compile(
    r"\b(?:class|def|function|struct|record|func|type)\s+\w*(?:Agent|agent)\w*\b"
    r"|\b(?:\w*Agent|\w+_agent|agent)\s*\("
    r"|\b(?:agent_name|system_prompt)\s*[\"']?\s*[:=]"
)


def should_extract(ref: FileRef, text: str, rules: Ruleset) -> bool:
    """Keep path matches and locally screen additional source files."""
    if is_candidate(ref, rules, tuple(ref.rel.split("/"))):
        return True
    if _AGENT_SIGNAL.search(text):
        return True
    lowered = text.lower()
    return "instructions" in lowered and any(
        marker.lower() in lowered for marker in rules.sdk_markers
    )


def read_text(ref: FileRef) -> str:
    """Read as UTF-8, replacing undecodable bytes rather than failing."""
    return ref.path.read_text(encoding="utf-8", errors="replace")


def syntax_error(ref: FileRef, text: str) -> str | None:
    """Return a short reason if the file cannot be parsed, else ``None``.

    Coverage is honest: Python, JSON, YAML and TOML are always validated. Other
    languages are validated only when ``tree-sitter-language-pack`` is
    installed; without it they are treated as valid (see README known limits).
    """
    suffix = ref.suffix.lower()
    try:
        if suffix == ".py":
            ast.parse(text, filename=ref.rel)
        elif suffix == ".json":
            json.loads(text)
        elif suffix in {".yaml", ".yml"}:
            # Prompt files are frequently YAML-ish prose, but they are only
            # validated when they are treated as manifests.
            yaml.safe_load(text)
        elif suffix == ".toml":
            tomllib.loads(text)
        else:
            return _tree_sitter_error(ref, text)
    except (SyntaxError, ValueError, yaml.YAMLError, tomllib.TOMLDecodeError) as exc:
        return type(exc).__name__
    return None


def _tree_sitter_error(ref: FileRef, text: str) -> str | None:
    try:
        from tree_sitter_language_pack import get_parser  # type: ignore
    except Exception:
        return None
    language = {
        ".ts": "typescript",
        ".tsx": "tsx",
        ".js": "javascript",
        ".jsx": "javascript",
        ".java": "java",
        ".cs": "c_sharp",
    }.get(ref.suffix.lower())
    if language is None:
        return None
    try:
        tree = get_parser(language).parse(text.encode("utf-8"))
    except Exception:  # pragma: no cover - grammar availability varies
        return None
    return "ParseError" if tree.root_node.has_error else None
