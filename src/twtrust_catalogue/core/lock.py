"""Cross-process scan lock keyed to the target (AC-22)."""

from __future__ import annotations

import hashlib
import tempfile
from pathlib import Path

from filelock import FileLock, Timeout

from .exceptions import ScanConcurrent


class ScanLock:
    """Non-blocking exclusive lock. Keyed to the target, never stored inside it."""

    def __init__(self, target: Path) -> None:
        digest = hashlib.sha256(str(Path(target).resolve()).encode("utf-8")).hexdigest()
        lock_dir = Path(tempfile.gettempdir()) / "twtrust-catalogue-locks"
        lock_dir.mkdir(parents=True, exist_ok=True)
        self._path = lock_dir / f"{digest}.lock"
        self._lock = FileLock(str(self._path))

    def acquire(self) -> None:
        try:
            self._lock.acquire(timeout=0)
        except Timeout as exc:  # already held by someone else
            raise ScanConcurrent() from exc

    def release(self) -> None:
        try:
            if self._lock.is_locked:
                self._lock.release()
        except Exception:  # pragma: no cover - release must never raise
            pass

    def __enter__(self) -> ScanLock:
        self.acquire()
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.release()

    @property
    def path(self) -> Path:
        return self._path
