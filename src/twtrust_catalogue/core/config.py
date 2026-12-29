"""Scan configuration (spec section 3.1) plus local implementation knobs."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_TIMEOUT = 300.0
DEFAULT_LLM_BASE_URL = "http://127.0.0.1:11434/v1"
DEFAULT_LLM_MODEL = "qwen2.5-coder:7b"
KEY_FILE_ENV = "TWTRUST_LLM_KEY_FILE"
API_KEY_ENV = "TWTRUST_LLM_API_KEY"


def _api_key_from_env() -> str | None:
    """``TWTRUST_LLM_API_KEY`` wins; ``TWTRUST_LLM_KEY_FILE`` is the fallback.

    The file form exists so the key never has to be exported into every process
    environment (and so no key has to live in a file inside this repository).
    """
    direct = os.environ.get(API_KEY_ENV)
    if direct and direct.strip():
        return direct.strip()
    path_text = os.environ.get(KEY_FILE_ENV)
    if not path_text:
        return None
    try:
        return Path(path_text).expanduser().read_text(encoding="utf-8").strip() or None
    except OSError:
        # Never include the contents, only the fact that it could not be read.
        from .exceptions import LlmKeyUnreadable

        raise LlmKeyUnreadable() from None


@dataclass(frozen=True)
class LlmConfig:
    """OpenAI-compatible endpoint settings. Read from the environment, never hardcoded keys."""

    base_url: str = DEFAULT_LLM_BASE_URL
    model: str = DEFAULT_LLM_MODEL
    # repr=False: a traceback or debug print of this object must not leak the key.
    api_key: str | None = field(default=None, repr=False)
    request_timeout: float = 60.0

    @classmethod
    def from_env(cls) -> LlmConfig:
        return cls(
            base_url=os.environ.get("TWTRUST_LLM_BASE_URL", DEFAULT_LLM_BASE_URL),
            model=os.environ.get("TWTRUST_LLM_MODEL", DEFAULT_LLM_MODEL),
            api_key=_api_key_from_env(),
            request_timeout=float(os.environ.get("TWTRUST_LLM_TIMEOUT", "60")),
        )


@dataclass(frozen=True)
class ScanConfig:
    target: Path
    output: Path | None = None
    identifier: str | None = None
    activation_setting: bool = False
    activation_command: bool = False
    timeout: float = DEFAULT_TIMEOUT
    use_llm: bool = True
    llm: LlmConfig = field(default_factory=LlmConfig.from_env)
    debug: bool = False

    def __post_init__(self) -> None:
        if self.timeout <= 0:
            from .exceptions import UsageError

            raise UsageError(
                "The scan timeout must be greater than zero.",
                "Invalid scan timeout value.",
            )
        object.__setattr__(self, "target", Path(self.target).expanduser())

    # ------------------------------------------------------------------
    @property
    def is_active(self) -> bool:
        """AC-17: inactive unless the setting is enabled or a command was invoked."""
        return self.activation_setting or self.activation_command

    @property
    def output_dir(self) -> Path:
        if self.output is not None:
            return Path(self.output).expanduser()
        return self.target / "reports"

    @property
    def target_identifier(self) -> str:
        if self.identifier:
            return self.identifier
        resolved = self.target.resolve()
        return resolved.name or "pseudoclient"
