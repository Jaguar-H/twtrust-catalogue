"""Typer CLI - the primary trigger (AC-02).

Message order (ruling R9): the started line is printed once a scan is initiated,
before target preflight. Warnings are deduplicated per category per run.
"""

from __future__ import annotations

import traceback
from dataclasses import replace
from pathlib import Path

import typer

from .. import __version__
from ..app import run_scan, run_scan_with_assessment, run_standalone_assessment
from ..core import hi_messages as hm
from ..core import messages as m
from ..core.config import DEFAULT_TIMEOUT, LlmConfig, ScanConfig
from ..core.exceptions import CatalogueError
from ..core.timestamps import format_duration

app = typer.Typer(add_completion=False, help="TWTrust AI cataloguing agent (v1.0).")


def _echo(message: str, *, err: bool = False) -> None:
    typer.echo(message, err=err)


def _notices(categories: set[str], attributes: set[str]) -> list[str]:
    found: list[str] = []
    for key, text in m.UI_WARNING_NOTICES:
        if key in categories or key in attributes:
            found.append(text)
    return found


@app.command()
def scan(
    target: Path = typer.Option(
        ...,
        "--target",
        "-t",
        help="Root folder of the codebase to catalogue (mandatory).",
        exists=False,
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Output folder for the report pair. Defaults to <target>/reports.",
    ),
    identifier: str | None = typer.Option(
        None,
        "--identifier",
        help="Value for targetCodebaseIdentifier. Defaults to the target folder name.",
    ),
    no_llm: bool = typer.Option(
        False,
        "--no-llm",
        help="Use deterministic static extraction instead of the configured model.",
    ),
    model: str | None = typer.Option(
        None,
        "--model",
        help="Override TWTRUST_LLM_MODEL for this run.",
    ),
    base_url: str | None = typer.Option(
        None,
        "--base-url",
        help="Override TWTRUST_LLM_BASE_URL for this run (OpenAI-compatible root).",
    ),
    timeout: float = typer.Option(
        DEFAULT_TIMEOUT,
        "--timeout",
        help=(
            "Scan budget in seconds, checked between operations. "
            "LLM requests have a separate timeout."
        ),
    ),
    debug: bool = typer.Option(
        False, "--debug", help="Show tracebacks and back-end diagnostics."
    ),
) -> None:
    """Run one on-demand catalogue scan and write a JSON + Markdown report pair."""
    _echo(m.UI_SCAN_STARTED)

    config: ScanConfig | None = None
    try:
        llm = LlmConfig.from_env()
        if model is not None:
            llm = replace(llm, model=model)
        if base_url is not None:
            llm = replace(llm, base_url=base_url)
        config = ScanConfig(
            target=target,
            output=output,
            identifier=identifier,
            activation_setting=True,
            activation_command=True,
            timeout=timeout,
            use_llm=not no_llm,
            llm=llm,
            debug=debug,
        )
        # Look up run_scan here, at call time, so the front door's seam stays patchable.
        handoff = run_scan_with_assessment(
            config, cataloguing=lambda cfg: run_scan(cfg)
        )
    except CatalogueError as exc:
        _echo(exc.ui_message, err=True)
        if debug:
            _echo(exc.backend_message, err=True)
        raise typer.Exit(code=exc.exit_code) from exc
    except Exception as exc:  # pragma: no cover - unexpected
        _echo(f"The scan failed: {exc}", err=True)
        if debug:
            traceback.print_exc()
        raise typer.Exit(code=1) from exc

    if handoff is None or handoff.cataloguing is None:  # pragma: no cover - always activates
        raise typer.Exit(code=0)
    result = handoff.cataloguing

    report = result.report
    categories = {warning.warning_category for warning in report.warnings}
    attributes = {warning.affected_attribute for warning in report.warnings}
    for notice in _notices(categories, attributes):
        _echo(notice)

    if report.total_agents_discovered == 0:
        _echo(m.UI_ZERO_AGENTS)
    else:
        _echo(m.UI_SCAN_COMPLETED)

    _echo(str(result.json_path))
    _echo(str(result.markdown_path))

    assessment = handoff.assessment
    if assessment is not None:
        _echo(hm.UI_COMPLETED)
        _echo(f"Scan instance: {handoff.scan_instance_identifier}")
        _echo(str(assessment.json_path))
        _echo(str(assessment.markdown_path))

    if debug:
        _echo(
            f"[debug] reader={result.reader} "
            f"model={config.llm.model if config else '(n/a)'} "
            f"base_url={config.llm.base_url if config else '(n/a)'} "
            f"duration={format_duration(report.scan_duration_seconds)}s "
            f"agents={report.total_agents_discovered} "
            f"warnings={report.warning_count}",
            err=True,
        )


@app.command()
def assess(
    target: Path = typer.Option(
        ...,
        "--target",
        "-t",
        help="Root folder of the codebase to assess (mandatory).",
        exists=False,
    ),
    output: Path | None = typer.Option(
        None,
        "--output",
        "-o",
        help="Output folder for the report pair. Defaults to <target>/reports.",
    ),
    identifier: str | None = typer.Option(
        None,
        "--identifier",
        help="Value for targetCodebaseIdentifier. Defaults to the target folder name.",
    ),
    debug: bool = typer.Option(
        False, "--debug", help="Show tracebacks and back-end diagnostics."
    ),
) -> None:
    """Run the GDPR human-involvement assessment on its own (standalone, no cataloguing report)."""
    _echo(hm.UI_STARTED)
    try:
        config = ScanConfig(
            target=target,
            output=output,
            identifier=identifier,
            activation_command=True,
            use_llm=False,
        )
        result = run_standalone_assessment(config)
    except CatalogueError as exc:
        _echo(exc.ui_message, err=True)
        if debug:
            _echo(exc.backend_message, err=True)
        raise typer.Exit(code=exc.exit_code) from exc
    except Exception as exc:  # pragma: no cover - unexpected
        _echo(f"The assessment failed: {exc}", err=True)
        if debug:
            traceback.print_exc()
        raise typer.Exit(code=1) from exc

    if result is None:  # pragma: no cover - the command always activates
        raise typer.Exit(code=0)
    _echo(f"Scan instance: {result.scan_instance_identifier}")
    _echo(hm.UI_COMPLETED)
    _echo(str(result.json_path))
    _echo(str(result.markdown_path))


@app.command()
def version() -> None:
    """Print the package version."""
    _echo(f"twtrust-catalogue {__version__}")


if __name__ == "__main__":  # pragma: no cover
    app()
