"""ADR-001: the core stays free of front doors, HTTP clients and model vendors."""

from __future__ import annotations

import ast
from pathlib import Path

CORE = Path(__file__).resolve().parents[1] / "src" / "twtrust_catalogue" / "core"

FORBIDDEN_PREFIXES = (
    "typer",
    "fastapi",
    "starlette",
    "uvicorn",
    "httpx",
    "requests",
    "aiohttp",
    "urllib",
    "socket",
    "google",
    "openai",
    "anthropic",
    "litellm",
    "ollama",
    "twtrust_catalogue.frontdoors",
    "twtrust_catalogue.llm",
)


def imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                modules.add(node.module)
    return modules


def test_core_imports_nothing_forbidden():
    violations: list[str] = []
    for path in sorted(CORE.glob("*.py")):
        for module in imported_modules(path):
            if module.startswith(FORBIDDEN_PREFIXES):
                violations.append(f"{path.name}: {module}")
    assert violations == []


def test_core_does_not_import_frontdoors_or_llm():
    for path in sorted(CORE.glob("*.py")):
        text = path.read_text(encoding="utf-8")
        assert "twtrust_catalogue.llm" not in text
        assert "twtrust_catalogue.frontdoors" not in text
