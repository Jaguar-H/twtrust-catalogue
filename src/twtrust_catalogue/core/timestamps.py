"""Timestamp and duration formatting (spec sections 3.2 and 3.3)."""

from __future__ import annotations

from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

DISPLAY_FORMAT = "%d/%m/%Y %H:%M:%S"
FILENAME_FORMAT = "%Y%m%d_%H%M%S"
PREFIX_STEM = "agent_catalogue_audit"
MAX_DURATION = Decimal("300.00")
CENT = Decimal("0.01")


def display_timestamp(moment: datetime) -> str:
    return moment.strftime(DISPLAY_FORMAT)


def filename_timestamp(moment: datetime) -> str:
    return moment.strftime(FILENAME_FORMAT)


def report_prefix(moment: datetime) -> str:
    return f"{PREFIX_STEM}_{filename_timestamp(moment)}"


def duration_seconds(elapsed: float) -> Decimal:
    """Two decimal places, never above 300.00."""
    value = Decimal(str(elapsed)).quantize(CENT, rounding=ROUND_HALF_UP)
    return min(value, MAX_DURATION)


def format_duration(value: Decimal) -> str:
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"
