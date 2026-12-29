"""Start-up preflight: target existence and root readability only (AC-18, AC-19).

Output writability is deliberately *not* checked here: AC-20 places that failure
after static inspection, when saving. See ADR-003 / ruling R5.
"""

from __future__ import annotations

import os
from pathlib import Path

from .exceptions import TargetNotFound, TargetReadDenied


def _is_readable_directory(path: Path) -> bool:
    if not os.access(path, os.R_OK | os.X_OK):
        return False
    try:
        with os.scandir(path) as entries:
            next(entries, None)
    except OSError:
        return False
    return True


def ensure_target(target: Path) -> None:
    target = Path(target)
    if not target.exists() or not target.is_dir():
        raise TargetNotFound()
    if not _is_readable_directory(target):
        raise TargetReadDenied()
