"""Domain errors carrying the spec's UI text, back-end text, exit code and HTTP status."""

from __future__ import annotations

from dataclasses import dataclass

from . import messages as m
from .config import DEFAULT_TIMEOUT


@dataclass
class CatalogueError(Exception):
    ui_message: str
    backend_message: str
    exit_code: int
    http_status: int

    def __str__(self) -> str:  # pragma: no cover - trivial
        return self.ui_message


class TargetNotFound(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_TARGET_NOT_FOUND, m.BE_TARGET_NOT_FOUND, 2, 404)


class TargetReadDenied(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_TARGET_READ_DENIED, m.BE_TARGET_READ_DENIED, 2, 403)


class OutputWriteDenied(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_OUTPUT_WRITE_DENIED, m.BE_OUTPUT_WRITE_DENIED, 2, 403)


class ScanTimeout(CatalogueError):
    def __init__(self, limit: float = DEFAULT_TIMEOUT) -> None:
        ui, backend = m.scan_timeout_messages(limit)
        super().__init__(ui, backend, 4, 504)


class ScanConcurrent(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_SCAN_CONCURRENT, m.BE_SCAN_CONCURRENT, 3, 409)


class JsonReportWriteFailed(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_JSON_WRITE_FAILED, m.BE_JSON_WRITE_FAILED, 5, 500)


class MarkdownReportWriteFailed(CatalogueError):
    def __init__(self) -> None:
        super().__init__(
            m.UI_MARKDOWN_WRITE_FAILED, m.BE_MARKDOWN_WRITE_FAILED, 5, 500
        )


class ReportCollision(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_REPORT_COLLISION, m.BE_REPORT_COLLISION, 5, 500)


class LlmUnavailable(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_LLM_UNAVAILABLE, m.BE_LLM_UNAVAILABLE, 2, 503)


class LlmKeyUnreadable(CatalogueError):
    def __init__(self) -> None:
        super().__init__(m.UI_LLM_KEY_UNREADABLE, m.BE_LLM_KEY_UNREADABLE, 2, 503)


class UsageError(CatalogueError):
    def __init__(self, ui_message: str, backend_message: str) -> None:
        super().__init__(ui_message, backend_message, 64, 422)
