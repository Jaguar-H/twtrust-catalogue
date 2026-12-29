"""Local-only repository hygiene: nothing here may be publishable by accident."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "src"

FORBIDDEN_PATHS = [
    ".github",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "vercel.json",
    "netlify.toml",
    "render.yaml",
    "Procfile",
]

SECRET_MARKERS = (
    "BEGIN RSA PRIVATE KEY",
    "BEGIN OPENSSH PRIVATE KEY",
    "BEGIN EC PRIVATE KEY",
)


def test_no_deployment_artifacts():
    present = [name for name in FORBIDDEN_PATHS if (ROOT / name).exists()]
    assert present == []


def test_no_wildcard_bind_address_in_source():
    offenders = [
        str(path.relative_to(ROOT))
        for path in SOURCE.rglob("*.py")
        if "0.0.0.0" in path.read_text(encoding="utf-8")
    ]
    assert offenders == []


def test_no_real_env_file_is_present():
    assert not (ROOT / ".env").exists()
    assert (ROOT / ".env.example").exists()


def test_example_env_has_no_values_for_secrets():
    text = (ROOT / ".env.example").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.startswith("TWTRUST_LLM_API_KEY="):
            assert line.strip() == "TWTRUST_LLM_API_KEY="
    assert "sk-" not in text


def test_no_private_keys_in_tree():
    for path in list(SOURCE.rglob("*")) + list((ROOT / "tests").rglob("*")):
        if not path.is_file() or path.name == "test_repo_hygiene.py":
            continue
        if path.suffix not in {".py", ".md", ".yaml", ".yml", ".json"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert not any(marker in text for marker in SECRET_MARKERS), path


def test_readme_states_the_local_only_policy():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "no remote" in readme.lower() or "local only" in readme.lower()
    assert "--no-llm" in readme
