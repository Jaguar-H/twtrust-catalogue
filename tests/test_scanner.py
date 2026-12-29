"""Walker and syntax validation (AC-03, AC-05, AC-14, AC-15)."""

from __future__ import annotations

from pathlib import Path

import pytest

from twtrust_catalogue.core.rules import load_ruleset
from twtrust_catalogue.core.scanner import read_text, syntax_error, walk


def test_walk_is_deterministic_and_relative(fixture_tree):
    root = fixture_tree("complete-scan")
    rules = load_ruleset()
    first = [ref.rel for ref in walk(root, rules)]
    second = [ref.rel for ref in walk(root, rules)]
    assert first == second
    assert first == sorted(first)
    assert all(not Path(rel).is_absolute() for rel in first)
    assert "agents/kyc_screening.agent.yaml" in first
    assert "agents/onboarding_verification_agent.py" in first
    assert "prompts/summarise_filing.md" in first
    # src/billing.py has no signal at all and must not be inspected.
    assert "src/billing.py" not in first


@pytest.mark.parametrize("relative", [True, False])
def test_walk_ignores_vendored_dirs_and_output(tmp_path, monkeypatch, relative):
    """Prune the whole output subtree for either spelling of the target."""
    monkeypatch.chdir(tmp_path)
    root = Path("tree") if relative else tmp_path / "tree"
    (root / "agents").mkdir(parents=True)
    (root / "node_modules" / "pkg").mkdir(parents=True)
    (root / "agents" / "a_agent.py").write_text("class A: pass\n", encoding="utf-8")
    (root / "node_modules" / "pkg" / "x_agent.py").write_text("class X: pass\n", encoding="utf-8")
    output = root / "custom" / "audit"
    (output / "nested").mkdir(parents=True)
    (output / "old_agent.json").write_text("{}", encoding="utf-8")
    (output / "nested" / "example_agent.py").write_text("", encoding="utf-8")

    rels = [ref.rel for ref in walk(root, load_ruleset(), exclude=(output,))]
    assert rels == ["agents/a_agent.py"]


def test_walk_skips_only_catalogue_filenames_outside_output(tmp_path):
    """An archived report pair should be skipped even in a prompt directory."""
    folder = tmp_path / "reports" / "prompts"
    folder.mkdir(parents=True)
    prefix = "agent_catalogue_audit_20261229_101538"
    for name in (f"{prefix}.json", f"{prefix}.md", f"{prefix}_notes.md", "agent.json"):
        (folder / name).touch()

    assert [ref.rel for ref in walk(tmp_path, load_ruleset())] == [
        "reports/prompts/agent.json",
        f"reports/prompts/{prefix}_notes.md",
    ]


def test_syntax_error_detection():
    rules = load_ruleset()
    good = next(
        ref
        for ref in walk(Path(__file__).parent / "fixtures" / "complete-scan", rules)
        if ref.rel.endswith("onboarding_verification_agent.py")
    )
    assert syntax_error(good, read_text(good)) is None

    broken = next(
        ref
        for ref in walk(Path(__file__).parent / "fixtures" / "malformed", rules)
        if ref.rel.endswith("broken_agent.py")
    )
    assert syntax_error(broken, read_text(broken)) == "SyntaxError"


def test_syntax_error_for_json_and_yaml(tmp_path):
    rules = load_ruleset()
    root = tmp_path / "tree"
    (root / "agents").mkdir(parents=True)
    (root / "agents" / "bad_agent.json").write_text('{"name": }', encoding="utf-8")
    (root / "agents" / "bad_agent.yaml").write_text("name: [unclosed\n", encoding="utf-8")
    refs = {ref.rel: ref for ref in walk(root, rules)}
    assert syntax_error(refs["agents/bad_agent.json"], '{"name": }') is not None
    assert syntax_error(refs["agents/bad_agent.yaml"], "name: [unclosed\n") is not None


def test_content_discovery_outside_agent_paths(tmp_path):
    from twtrust_catalogue.core.scanner import should_extract

    sources = {
        "support.py": "class SupportAgent: pass",
        "desk.ts": "const desk = createAgent({model})",
        "router.go": "type RouterAgent struct {}",
        "billing.py": "user_agent = 'browser'",
        "client.py": "import openai",
    }
    for name, source in sources.items():
        (tmp_path / name).write_text(source, encoding="utf-8")
    rules = load_ruleset()
    refs = walk(tmp_path, rules, include_sources=True)
    assert [ref.rel for ref in refs if should_extract(ref, read_text(ref), rules)] == [
        "desk.ts",
        "router.go",
        "support.py",
    ]
