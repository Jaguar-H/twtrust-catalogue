"""Pattern rules for the GDPR human-involvement assessment.

The patterns are data in ``rules/human_involvement_patterns.yaml``. This module only
loads and compiles them. It finds candidate lines; the evidence gate in
:mod:`twtrust_catalogue.core.grounding` decides whether a hit may be reported.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

DEFAULT_PATTERNS = Path(__file__).resolve().parents[3] / "rules" / "human_involvement_patterns.yaml"


@dataclass(frozen=True)
class DecisionRule:
    name: str
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class HiRules:
    decision_sites: tuple[DecisionRule, ...]
    review_gate: re.Pattern[str]
    override: re.Pattern[str]


def _candidates() -> list[Path]:
    """Resolution order: explicit env var, repo checkout, current working directory."""
    candidates: list[Path] = []
    override = os.environ.get("TWTRUST_HI_RULESET")
    if override:
        candidates.append(Path(override).expanduser())
    candidates.append(DEFAULT_PATTERNS)
    candidates.append(Path.cwd() / "rules" / "human_involvement_patterns.yaml")
    return candidates


def _load_file(path: Path) -> HiRules:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    decision_sites = tuple(
        DecisionRule(item["name"], re.compile(item["pattern"]))
        for item in data.get("decision_sites", [])
    )
    return HiRules(
        decision_sites=decision_sites,
        review_gate=re.compile(data["review_gate"]["pattern"]),
        override=re.compile(data["override"]["pattern"]),
    )


@lru_cache(maxsize=4)
def load_hi_rules(path: Path | None = None) -> HiRules:
    if path is not None:
        return _load_file(Path(path))
    for candidate in _candidates():
        if candidate.is_file():
            return _load_file(candidate)
    raise FileNotFoundError("human_involvement_patterns.yaml not found")
