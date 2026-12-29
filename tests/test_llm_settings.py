"""LLM settings: key file loading, key redaction, and CLI overrides."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

from twtrust_catalogue.core.config import LlmConfig
from twtrust_catalogue.core.exceptions import LlmKeyUnreadable
from twtrust_catalogue.frontdoors.cli import app

runner = CliRunner()


def test_key_file_is_read_and_stripped(tmp_path, monkeypatch):
    key_file = tmp_path / "gateway.key"
    key_file.write_text("  sk-local-test\n", encoding="utf-8")
    monkeypatch.delenv("TWTRUST_LLM_API_KEY", raising=False)
    monkeypatch.setenv("TWTRUST_LLM_KEY_FILE", str(key_file))

    assert LlmConfig.from_env().api_key == "sk-local-test"


def test_direct_key_wins_over_key_file(tmp_path, monkeypatch):
    key_file = tmp_path / "gateway.key"
    key_file.write_text("from-file", encoding="utf-8")
    monkeypatch.setenv("TWTRUST_LLM_KEY_FILE", str(key_file))
    monkeypatch.setenv("TWTRUST_LLM_API_KEY", "from-env")

    assert LlmConfig.from_env().api_key == "from-env"


def test_missing_key_file_is_a_configuration_error(tmp_path, monkeypatch):
    monkeypatch.delenv("TWTRUST_LLM_API_KEY", raising=False)
    monkeypatch.setenv("TWTRUST_LLM_KEY_FILE", str(tmp_path / "absent.key"))

    with pytest.raises(LlmKeyUnreadable) as caught:
        LlmConfig.from_env()
    assert caught.value.exit_code == 2
    assert caught.value.http_status == 503


def test_empty_key_file_means_no_key(tmp_path, monkeypatch):
    key_file = tmp_path / "gateway.key"
    key_file.write_text("\n", encoding="utf-8")
    monkeypatch.delenv("TWTRUST_LLM_API_KEY", raising=False)
    monkeypatch.setenv("TWTRUST_LLM_KEY_FILE", str(key_file))

    assert LlmConfig.from_env().api_key is None


def test_key_is_absent_from_repr():
    config = LlmConfig(api_key="sk-must-not-appear")

    assert "sk-must-not-appear" not in repr(config)
    assert "sk-must-not-appear" not in str(config)
    assert config.api_key == "sk-must-not-appear"


def test_cli_model_and_base_url_override_the_environment(tmp_path, fixture_tree, monkeypatch):
    seen: dict[str, str] = {}

    def fake_run_scan(config):
        seen["model"] = config.llm.model
        seen["base_url"] = config.llm.base_url
        raise KeyboardInterrupt  # stop before touching the filesystem

    monkeypatch.setattr("twtrust_catalogue.frontdoors.cli.run_scan", fake_run_scan)
    monkeypatch.setenv("TWTRUST_LLM_MODEL", "env-model")
    monkeypatch.setenv("TWTRUST_LLM_BASE_URL", "http://127.0.0.1:9/v1")

    runner.invoke(
        app,
        [
            "scan",
            "--target",
            str(fixture_tree("complete-scan")),
            "--model",
            "cli-model",
            "--base-url",
            "http://127.0.0.1:9999/v1",
        ],
    )

    assert seen == {"model": "cli-model", "base_url": "http://127.0.0.1:9999/v1"}


def test_cli_reports_an_unreadable_key_file_as_exit_2(tmp_path, fixture_tree, monkeypatch):
    monkeypatch.delenv("TWTRUST_LLM_API_KEY", raising=False)
    monkeypatch.setenv("TWTRUST_LLM_KEY_FILE", str(tmp_path / "absent.key"))

    result = runner.invoke(
        app, ["scan", "--target", str(fixture_tree("complete-scan"))]
    )

    assert result.exit_code == 2
    assert "key file could not be read" in result.output
    # The variable is named; the path on disk is not echoed into the console.
    assert "TWTRUST_LLM_KEY_FILE" in result.output
    assert "absent.key" not in result.output


def test_cli_debug_names_the_model(tmp_path, fixture_tree, monkeypatch):
    output = tmp_path / "out"
    result = runner.invoke(
        app,
        [
            "scan",
            "--target",
            str(fixture_tree("complete-scan")),
            "--output",
            str(output),
            "--no-llm",
            "--model",
            "reported-model",
            "--debug",
        ],
    )

    assert result.exit_code == 0, result.output
    assert "model=reported-model" in result.output
