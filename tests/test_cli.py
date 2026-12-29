"""CLI front door: message order, exit codes, flags (AC-01, AC-02, AC-07, AC-09)."""

from __future__ import annotations

import json

import pytest
from typer.testing import CliRunner

from twtrust_catalogue.core import messages as m
from twtrust_catalogue.core.orchestrator import Deadline
from twtrust_catalogue.frontdoors.cli import app

runner = CliRunner()


def output_of(result) -> str:
    text = result.output or ""
    stderr = getattr(result, "stderr", "") or ""
    return text + stderr


def test_scan_success_prints_started_completed_and_paths(tmp_path, fixture_tree):
    target = fixture_tree("complete-scan")
    output = tmp_path / "out"
    result = runner.invoke(
        app, ["scan", "--target", str(target), "--output", str(output), "--no-llm"]
    )
    assert result.exit_code == 0, output_of(result)
    text = output_of(result)
    assert m.UI_SCAN_STARTED in text
    assert m.UI_SCAN_COMPLETED in text
    assert "Agent output was not determined statically" in text
    assert ".json" in text and ".md" in text
    payload = json.loads(
        next(output.glob("agent_catalogue_audit_*.json")).read_text(encoding="utf-8")
    )
    assert payload["totalAgentsDiscovered"] == 3


def test_scan_zero_agents_prints_the_notice(tmp_path, fixture_tree):
    result = runner.invoke(
        app,
        [
            "scan",
            "--target",
            str(fixture_tree("zero-agents")),
            "--output",
            str(tmp_path / "out"),
            "--no-llm",
        ],
    )
    assert result.exit_code == 0
    assert m.UI_ZERO_AGENTS in output_of(result)


def test_warning_notices_are_deduplicated(tmp_path, fixture_tree):
    result = runner.invoke(
        app,
        [
            "scan",
            "--target",
            str(fixture_tree("complete-scan")),
            "--output",
            str(tmp_path / "out"),
            "--no-llm",
        ],
    )
    text = output_of(result)
    assert text.count(m.UI_MISSING_OUTPUT) == 1
    assert text.count(m.UI_MISSING_DATA_CONSUMED) == 1


def test_missing_target_exits_two(tmp_path):
    result = runner.invoke(
        app,
        [
            "scan",
            "--target",
            str(tmp_path / "absent"),
            "--output",
            str(tmp_path / "out"),
            "--no-llm",
        ],
    )
    assert result.exit_code == 2
    text = output_of(result)
    # Ruling R9: the started line precedes preflight.
    assert m.UI_SCAN_STARTED in text
    assert m.UI_TARGET_NOT_FOUND in text
    assert not (tmp_path / "out").exists()


def test_llm_endpoint_unavailable_exits_two(tmp_path, fixture_tree, monkeypatch):
    monkeypatch.setenv("TWTRUST_LLM_BASE_URL", "http://127.0.0.1:9/v1")
    monkeypatch.setenv("TWTRUST_LLM_TIMEOUT", "1")
    result = runner.invoke(
        app,
        [
            "scan",
            "--target",
            str(fixture_tree("complete-scan")),
            "--output",
            str(tmp_path / "out"),
        ],
    )
    assert result.exit_code == 2
    assert m.UI_LLM_UNAVAILABLE in output_of(result)
    # No cataloguing report is written. The human-involvement assessment still runs on
    # every cataloguing exit (ruling H1), so its own report may exist in the output folder.
    out = tmp_path / "out"
    assert not (out.exists() and any(out.glob("agent_catalogue_audit_*")))


def test_debug_flag_does_not_change_artifacts(tmp_path, fixture_tree):
    target = fixture_tree("complete-scan")
    plain = tmp_path / "plain"
    debug = tmp_path / "debug"
    first = runner.invoke(
        app, ["scan", "--target", str(target), "--output", str(plain), "--no-llm"]
    )
    second = runner.invoke(
        app,
        ["scan", "--target", str(target), "--output", str(debug), "--no-llm", "--debug"],
    )
    assert first.exit_code == 0 and second.exit_code == 0
    plain_payload = json.loads(
        next(plain.glob("agent_catalogue_audit_*.json")).read_text(encoding="utf-8")
    )
    debug_payload = json.loads(
        next(debug.glob("agent_catalogue_audit_*.json")).read_text(encoding="utf-8")
    )
    for key in (
        "reportTitle",
        "targetCodebaseIdentifier",
        "scanStatus",
        "totalAgentsDiscovered",
        "warningCount",
        "agents",
        "warnings",
    ):
        assert plain_payload[key] == debug_payload[key]


def test_version_command():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert "twtrust-catalogue" in output_of(result)


@pytest.mark.parametrize("limit", [300.0, 10.0, 2.5, 1.0])
def test_timeout_messages(tmp_path, monkeypatch, limit):
    def expire(config):
        Deadline(config.timeout, lambda: limit + 0.1, 0.0).check()

    monkeypatch.setattr("twtrust_catalogue.frontdoors.cli.run_scan", expire)
    args = ["scan", "--target", str(tmp_path), "--no-llm", "--debug"]
    if limit != 300:
        args.extend(["--timeout", str(limit)])
    result = runner.invoke(app, args)
    assert result.exit_code == 4
    if limit == 300:
        assert m.UI_SCAN_TIMEOUT in result.output
        assert m.BE_SCAN_TIMEOUT in result.output
    else:
        unit = "second" if limit == 1 else "seconds"
        assert f"The scan exceeded the {limit:g}-second time limit" in result.output
        assert f"Static scan timed out after {limit:g} {unit}." in result.output
