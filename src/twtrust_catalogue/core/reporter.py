"""Report rendering and atomic dual write.

One model renders both formats, so AC-07 (identical data) is structural rather
than asserted. Writes are temporary-file + fsync + rename, with rollback so a
failed run leaves zero partial files (AC-23, AC-24, AC-21).
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from . import messages as m
from .exceptions import (
    JsonReportWriteFailed,
    MarkdownReportWriteFailed,
    OutputWriteDenied,
    ReportCollision,
    ScanTimeout,
)
from .schemas import AuditReport
from .timestamps import format_duration, report_prefix

_DURATION_MARKER = "@@SCAN_DURATION@@"


# ---------------------------------------------------------------------------
# Output folder (AC-06, AC-20)
# ---------------------------------------------------------------------------
def ensure_output_dir(output: Path) -> Path:
    output = Path(output)
    try:
        output.mkdir(parents=True, exist_ok=True)
    except PermissionError as exc:
        raise OutputWriteDenied() from exc
    except OSError as exc:
        raise OutputWriteDenied() from exc
    if not output.is_dir():
        raise OutputWriteDenied()
    return output


def probe_writable(output: Path) -> None:
    """Discover write denial at save time, exactly where AC-20 places it."""
    try:
        fd, name = tempfile.mkstemp(prefix=".twtrust-probe-", dir=str(output))
    except PermissionError as exc:
        raise OutputWriteDenied() from exc
    except OSError as exc:
        raise OutputWriteDenied() from exc
    try:
        os.close(fd)
    finally:
        try:
            os.unlink(name)
        except OSError:  # pragma: no cover - best effort
            pass


# ---------------------------------------------------------------------------
# Prefix allocation (AC-16, ruling R6)
# ---------------------------------------------------------------------------
def resolve_prefix(
    output: Path,
    moment: datetime,
    *,
    sleep: Callable[[float], None] = time.sleep,
    max_wait: float = 5.0,
) -> tuple[datetime, str]:
    """Never overwrite, never break the format: wait for the next wall-clock second."""
    output = Path(output)
    waited = 0.0
    while True:
        prefix = report_prefix(moment)
        if not (output / f"{prefix}.json").exists() and not (
            output / f"{prefix}.md"
        ).exists():
            return moment, prefix
        if waited >= max_wait:
            raise ReportCollision()
        sleep(0.05)
        waited += 0.05
        moment = datetime.now()


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------
def render_json(report: AuditReport) -> str:
    payload = report.to_json_obj()
    payload["scanDurationSeconds"] = _DURATION_MARKER
    text = json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    )
    text = text.replace(
        f'"{_DURATION_MARKER}"', format_duration(report.scan_duration_seconds)
    )
    return text + "\n"


def _cell(value: object) -> str:
    if value is None:
        return ""
    text = " ".join(str(value).split())
    return text.replace("|", "\\|")


def render_markdown(report: AuditReport) -> str:
    lines: list[str] = [
        f"# {m.REPORT_TITLE}",
        "",
        f"- Scan timestamp: {_cell(report.scan_timestamp)}",
        f"- Report file name prefix: {_cell(report.report_file_name_prefix)}",
        f"- Target codebase identifier: {_cell(report.target_codebase_identifier)}",
        f"- Scan status: {_cell(report.scan_status)}",
        f"- Scan duration (seconds): {format_duration(report.scan_duration_seconds)}",
        f"- Total agents discovered: {report.total_agents_discovered}",
        f"- Warning count: {report.warning_count}",
        "- Informational notice: "
        + (_cell(report.informational_notice) if report.informational_notice else "(none)"),
        "",
        "## Discovered agents",
        "",
        "| Unique agent identifier | Agent name | Scope | Data consumed | Output | "
        "Source file location | Scan timestamp |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for agent in report.agents:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(agent.unique_agent_identifier),
                    _cell(agent.agent_name),
                    _cell(agent.scope),
                    _cell(agent.data_consumed),
                    _cell(agent.output),
                    _cell(agent.source_file_location),
                    _cell(agent.scan_timestamp),
                ]
            )
            + " |"
        )
    lines += [
        "",
        "## Warnings",
        "",
        "| Warning identifier | Warning category | Source file location | "
        "Affected attribute | Warning message |",
        "| --- | --- | --- | --- | --- |",
    ]
    for warning in report.warnings:
        lines.append(
            "| "
            + " | ".join(
                [
                    _cell(warning.warning_identifier),
                    _cell(warning.warning_category),
                    _cell(warning.source_file_location),
                    _cell(warning.affected_attribute),
                    _cell(warning.warning_message),
                ]
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Atomic write (AC-07, AC-21, AC-23, AC-24)
# ---------------------------------------------------------------------------
def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def write_pair(
    output: Path,
    prefix: str,
    json_text: str,
    markdown_text: str,
    *,
    deadline_check: Callable[[], None] | None = None,
) -> tuple[Path, Path]:
    """Write Markdown then JSON; on any failure remove everything created here."""
    md_path = Path(output) / f"{prefix}.md"
    json_path = Path(output) / f"{prefix}.json"
    created: list[Path] = []
    phase = "markdown"

    def rollback() -> None:
        for path in [*created, md_path, json_path]:
            for candidate in (path, path.with_name(path.name + ".tmp")):
                try:
                    candidate.unlink()
                except FileNotFoundError:
                    pass
                except OSError:  # pragma: no cover - best effort
                    pass

    try:
        if deadline_check:
            deadline_check()
        _write_atomic(md_path, markdown_text)
        created.append(md_path)

        phase = "json"
        if deadline_check:
            deadline_check()
        _write_atomic(json_path, json_text)
        created.append(json_path)
    except ScanTimeout:
        rollback()
        raise
    except PermissionError as exc:
        rollback()
        raise OutputWriteDenied() from exc
    except OSError as exc:
        rollback()
        if phase == "markdown":
            raise MarkdownReportWriteFailed() from exc
        raise JsonReportWriteFailed() from exc
    return json_path, md_path
