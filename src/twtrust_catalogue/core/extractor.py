"""Extraction seam and the deterministic fallback extractor.

``AttributeExtractor`` is the seam. Two implementations exist:

* :class:`StaticExtractor` - the ``--no-llm`` path: a fixed table of key aliases
  and symbol patterns. Deterministic, offline, lower recall.

The model-backed reader lives outside this package so the core never depends on
a network client.

Both return proposals. Values reach a report only through
:func:`twtrust_catalogue.core.grounding.gate`.
"""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable

import yaml

from . import messages as m
from .grounding import collapse
from .rules import Ruleset
from .scanner import FileRef

FIELD_KEYS = ("name", "scope", "data_consumed", "output")

ALIASES: dict[str, tuple[str, ...]] = {
    "name": ("agent_name", "agentname", "name", "display_name", "title"),
    "scope": (
        "scope",
        "purpose",
        "description",
        "role",
        "goal",
        "system_prompt",
        "instructions",
        "objective",
    ),
    "data_consumed": (
        "data_consumed",
        "data_consumes",
        "inputs",
        "input",
        "data_sources",
        "context",
        "knowledge",
        "uses_data",
    ),
    "output": (
        "output",
        "outputs",
        "output_format",
        "result",
        "returns",
        "produces",
        "response",
    ),
}

_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])")


@dataclass(frozen=True)
class Proposal:
    value: str
    evidence: str


@dataclass
class Extraction:
    is_agent: bool
    fields: dict[str, Proposal] = field(default_factory=dict)
    reader: str = "static"


@runtime_checkable
class AttributeExtractor(Protocol):
    label: str

    def extract(self, ref: FileRef, text: str) -> Extraction | None: ...


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def humanise(symbol: str) -> str:
    """``OnboardingVerificationAgent`` -> ``Onboarding verification agent``."""
    words = [w for w in _CAMEL.split(symbol) if w]
    if not words:
        return symbol
    head = words[0][:1].upper() + words[0][1:]
    tail = [w.lower() for w in words[1:]]
    return " ".join([head, *tail]).strip()


def _render(value: object) -> str:
    if isinstance(value, str):
        return collapse(value)
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple, set)):
        return ", ".join(filter(None, (_render(item) for item in value)))
    if isinstance(value, dict):
        return ", ".join(f"{k}: {_render(v)}" for k, v in value.items())
    return collapse(str(value))


def _pairs(obj: object, depth: int = 0):
    """Yield ``(key, value)`` pairs from nested mappings, deterministically."""
    if depth > 4:
        return
    if isinstance(obj, dict):
        for key, value in obj.items():
            if isinstance(key, str):
                yield key, value
            yield from _pairs(value, depth + 1)
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            yield from _pairs(item, depth + 1)


def _line_for_key(text: str, key: str) -> str | None:
    pattern = re.compile(
        rf"(?im)^[ \t]*[\"']?{re.escape(key)}[\"']?[ \t]*[:=].*$"
    )
    match = pattern.search(text)
    return match.group(0).strip() if match else None


def _first_line(text: str, needle: str) -> str | None:
    for line in text.splitlines():
        if needle in line:
            stripped = line.strip()
            if stripped:
                return stripped
    return None


# ---------------------------------------------------------------------------
# static extractor (--no-llm)
# ---------------------------------------------------------------------------
class StaticExtractor:
    """Deterministic, offline extraction. Lower recall, fully reproducible."""

    label = "static"

    def __init__(self, rules: Ruleset | None = None) -> None:
        self._rules = rules

    def extract(self, ref: FileRef, text: str) -> Extraction | None:
        suffix = ref.suffix.lower()
        if suffix in {".py"}:
            return self._from_python(ref, text)
        if suffix in {".yaml", ".yml", ".json", ".toml"}:
            return self._from_manifest(ref, text)
        if suffix in {".md", ".txt", ".jinja", ".prompt", ""}:
            return self._from_prose(ref, text)
        return self._from_source(ref, text)

    # -- manifests ---------------------------------------------------
    def _from_manifest(self, ref: FileRef, text: str) -> Extraction | None:
        try:
            if ref.suffix.lower() in {".json"}:
                data = json.loads(text)
            elif ref.suffix.lower() in {".toml"}:
                import tomllib

                data = tomllib.loads(text)
            else:
                data = yaml.safe_load(text)
        except Exception:
            return None
        if not isinstance(data, (dict, list)):
            return None

        proposals: dict[str, Proposal] = {}
        for key, value in _pairs(data):
            lowered = key.lower()
            for attribute, aliases in ALIASES.items():
                if attribute in proposals or lowered not in aliases:
                    continue
                rendered = _render(value)
                if not rendered:
                    continue
                evidence = _line_for_key(text, key) or _first_line(text, rendered[:60])
                if not evidence:
                    continue
                proposals[attribute] = Proposal(rendered, evidence)
        if not proposals:
            return None
        has_identity = "name" in proposals or "scope" in proposals
        return Extraction(is_agent=has_identity, fields=proposals, reader=self.label)

    # -- python ------------------------------------------------------
    def _from_python(self, ref: FileRef, text: str) -> Extraction | None:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return None

        target: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef | None = None
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and "agent" in node.name.lower():
                target = node
                break
        if target is None:
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and (
                    "agent" in node.name.lower()
                ):
                    target = node
                    break
        if target is None:
            return None

        proposals: dict[str, Proposal] = {}
        name = humanise(target.name)
        name_evidence = _first_line(text, f"class {target.name}") or _first_line(
            text, f"def {target.name}"
        )
        proposals["name"] = Proposal(name, name_evidence or target.name)

        docstring = ast.get_docstring(target)
        if docstring:
            snippet = collapse(docstring.split("\n\n")[0])
            if snippet:
                proposals["scope"] = Proposal(snippet, self._evidence_for(text, snippet))
        else:
            module_doc = ast.get_docstring(tree)
            if module_doc:
                snippet = collapse(module_doc.split("\n\n")[0])
                if snippet:
                    proposals["scope"] = Proposal(snippet, self._evidence_for(text, snippet))

        for key in ("data_consumed", "output"):
            evidence = self._attribute_line(text, target, key)
            if evidence:
                proposals[key] = Proposal(evidence[1], evidence[0])
        return Extraction(is_agent=True, fields=proposals, reader=self.label)

    @staticmethod
    def _evidence_for(text: str, snippet: str) -> str:
        """Prefer the literal source line; a collapsed paragraph may not appear verbatim."""
        for line in text.splitlines():
            if snippet in line or collapse(line) == snippet:
                return line.strip()
        for line in text.splitlines():
            first = snippet.split(" ")[0]
            if len(first) > 8 and first in line:
                return line.strip()
        return snippet

    @staticmethod
    def _attribute_line(text: str, node: ast.AST, key: str) -> tuple[str, str] | None:
        """Look for a ``# data consumed: ...`` style comment or a keyword argument."""
        for line in text.splitlines():
            lowered = line.lower()
            for alias in ALIASES[key]:
                if alias.replace("_", " ") in lowered or alias in lowered:
                    if key == "output" and "output" not in lowered:
                        continue
                    cleaned = line.strip().lstrip("#").strip()
                    if len(cleaned) < 4:
                        continue
                    if ":" in line or "=" in line:
                        return line.strip(), cleaned.split(":", 1)[-1].split("=", 1)[-1].strip()
        return None

    # -- prose / prompts ---------------------------------------------
    def _from_prose(self, ref: FileRef, text: str) -> Extraction | None:
        lines = text.splitlines()
        heading = next((line for line in lines if line.strip().startswith("#")), None)
        proposals: dict[str, Proposal] = {}
        if heading:
            title = heading.strip().lstrip("#").strip()
            if title:
                proposals["name"] = Proposal(title, heading.strip())
            after = False
            paragraph: list[str] = []
            for line in lines:
                if line is heading:
                    after = True
                    continue
                if not after:
                    continue
                if not line.strip():
                    if paragraph:
                        break
                    continue
                if line.strip().startswith("#"):
                    break
                paragraph.append(line.strip())
            if paragraph:
                snippet = collapse(" ".join(paragraph))
                proposals["scope"] = Proposal(snippet, paragraph[0])
        else:
            generic = self._from_generic(text)
            if generic:
                proposals.update(generic)
        if not proposals:
            return None
        return Extraction(is_agent=True, fields=proposals, reader=self.label)

    # -- anything else ----------------------------------------------
    def _from_source(self, ref: FileRef, text: str) -> Extraction | None:
        generic = self._from_generic(text)
        if not generic:
            return None
        return Extraction(is_agent=True, fields=generic, reader=self.label)

    @staticmethod
    def _from_generic(text: str) -> dict[str, Proposal]:
        proposals: dict[str, Proposal] = {}
        for attribute in FIELD_KEYS:
            for alias in ALIASES[attribute]:
                pattern = re.compile(
                    rf"(?im)^[ \t]*[\"']?{re.escape(alias)}[\"']?[ \t]*[:=][ \t]*"
                    rf"[\"']?([^\"'\n]{{2,300}})",
                )
                match = pattern.search(text)
                if not match:
                    continue
                value = collapse(match.group(1))
                if value:
                    proposals[attribute] = Proposal(value, match.group(0).strip())
                    break
        return proposals


def resolve_placeholder(attribute: str) -> str:
    return m.NOT_DETERMINED
