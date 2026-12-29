from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from twtrust_catalogue.core.config import ScanConfig
from twtrust_catalogue.core.extractor import Extraction, Proposal

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_tree(tmp_path):
    def _copy(name: str) -> Path:
        destination = tmp_path / name
        shutil.copytree(FIXTURES / name, destination)
        return destination

    return _copy


@pytest.fixture
def config_for(tmp_path):
    def _make(target: Path, **overrides) -> ScanConfig:
        overrides.setdefault("output", tmp_path / "out")
        overrides.setdefault("activation_command", True)
        overrides.setdefault("use_llm", False)
        return ScanConfig(target=target, **overrides)

    return _make


class FakeExtractor:
    """Stands in for the LLM reader: deterministic, offline, inspectable."""

    label = "llm"

    def __init__(self, answers: dict[str, Extraction | None] | None = None) -> None:
        self.answers = answers or {}
        self.seen: list[str] = []

    def extract(self, ref, text):  # noqa: ANN001 - protocol shape
        self.seen.append(ref.rel)
        return self.answers.get(ref.rel)


def extraction(**fields: tuple[str, str]) -> Extraction:
    return Extraction(
        is_agent=True,
        fields={key: Proposal(value, evidence) for key, (value, evidence) in fields.items()},
        reader="fake",
    )
