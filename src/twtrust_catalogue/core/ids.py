"""Sequential identifiers, per report (spec sections 3.3 and 3.4)."""

from __future__ import annotations


class AgentIdSequence:
    prefix = "PC-AGT"

    def __init__(self) -> None:
        self._n = 0

    def next(self) -> str:
        self._n += 1
        return f"{self.prefix}-{self._n:03d}"


class WarningIdSequence:
    prefix = "WARN"

    def __init__(self) -> None:
        self._n = 0

    def next(self) -> str:
        self._n += 1
        return f"{self.prefix}-{self._n:03d}"
