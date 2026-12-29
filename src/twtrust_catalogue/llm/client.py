"""OpenAI-compatible chat client over the standard library.

Deliberately no vendor SDK: the tool must work against a local model server
(Ollama, vLLM, llama.cpp) and must not add a dependency that can reach the
network from :mod:`twtrust_catalogue.core`. Only this module talks to a model,
and only when the operator did not pass ``--no-llm``.

Nothing here logs payloads or the key.
"""

from __future__ import annotations

import json
import random
import time
import urllib.error
import urllib.request

from ..core.config import LlmConfig
from ..core.exceptions import LlmUnavailable

# Retry policy. A shared gateway can answer 429 under load; degrading a file on
# the first throttle would drop that agent from the report with no warning at
# all, which is the one failure a catalogue must not have silently.
ATTEMPTS = 3
BASE_DELAY = 0.4
MAX_DELAY = 4.0
# 401/403/404 mean the configuration is wrong: retrying cannot help.
FATAL_IMMEDIATELY = frozenset({401, 403, 404})
# The endpoint itself is broken: retry, then abort rather than emit a report
# that quietly omitted files.
ABORT_AFTER_RETRY = frozenset({500, 502, 503, 504})
# Per-request back pressure: retry, then degrade this file only.
DEGRADE_AFTER_RETRY = frozenset({408, 429})


class LlmError(Exception):
    """Per-file failure: degrade that file to no extraction, keep scanning."""


class LlmClient:
    def __init__(self, config: LlmConfig) -> None:
        self._config = config
        self._base = config.base_url.rstrip("/")

    # ------------------------------------------------------------------
    def ping(self) -> None:
        """Fail fast when the endpoint is unreachable, before spending the budget."""
        request = urllib.request.Request(
            f"{self._base}/models", method="GET", headers=self._headers()
        )
        try:
            with urllib.request.urlopen(request, timeout=min(10.0, self._config.request_timeout)):
                return
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                raise LlmUnavailable() from exc
            return  # reachable; the model may still reject a specific request
        except (urllib.error.URLError, TimeoutError) as exc:
            raise LlmUnavailable() from exc

    # ------------------------------------------------------------------
    def chat_json(self, system: str, user: str) -> dict:
        payload = {
            "model": self._config.model,
            "temperature": 0,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {"type": "json_object"},
        }
        body = self._post(f"{self._base}/chat/completions", payload)
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmError("response did not contain a message") from exc
        if not isinstance(content, str) or not content.strip():
            raise LlmError("empty completion")
        return _loads_json(content)

    # ------------------------------------------------------------------
    def _headers(self) -> dict[str, str]:
        headers = {"content-type": "application/json", "accept": "application/json"}
        if self._config.api_key:
            headers["authorization"] = f"Bearer {self._config.api_key}"
        return headers

    def _post(self, url: str, payload: dict) -> dict:
        raw = self._fetch(url, json.dumps(payload).encode("utf-8"))
        try:
            return json.loads(raw.decode("utf-8", errors="replace"))
        except json.JSONDecodeError as exc:
            raise LlmError("response was not JSON") from exc

    # ------------------------------------------------------------------
    def _fetch(self, url: str, data: bytes | None) -> bytes:
        """POST (or GET when ``data`` is None), retrying transient statuses."""
        delay = BASE_DELAY
        for attempt in range(1, ATTEMPTS + 1):
            request = urllib.request.Request(
                url,
                data=data,
                method="POST" if data is not None else "GET",
                headers=self._headers(),
            )
            try:
                with urllib.request.urlopen(
                    request, timeout=self._config.request_timeout
                ) as response:
                    return response.read()
            except urllib.error.HTTPError as exc:
                if exc.code in FATAL_IMMEDIATELY:
                    raise LlmUnavailable() from exc
                retryable = exc.code in ABORT_AFTER_RETRY or exc.code in DEGRADE_AFTER_RETRY
                if not retryable:
                    raise LlmError(f"HTTP {exc.code}") from exc
                if attempt == ATTEMPTS:
                    if exc.code in ABORT_AFTER_RETRY:
                        raise LlmUnavailable() from exc
                    raise LlmError(f"HTTP {exc.code}") from exc
                time.sleep(_backoff(delay, exc))
                delay = min(delay * 2, MAX_DELAY)
            except (urllib.error.URLError, TimeoutError) as exc:
                raise LlmUnavailable() from exc
            except OSError as exc:
                raise LlmError(str(exc)) from exc
        raise LlmError("no response")  # pragma: no cover - loop always returns or raises


def _backoff(delay: float, exc: urllib.error.HTTPError | None = None) -> float:
    """Exponential backoff with jitter, honouring ``Retry-After`` when present."""
    retry_after = _retry_after(exc) if exc is not None else None
    if retry_after is not None:
        return min(retry_after, MAX_DELAY)
    return delay + random.uniform(0.0, delay / 2)


def _retry_after(exc: urllib.error.HTTPError) -> float | None:
    headers = getattr(exc, "headers", None)
    if headers is None:
        return None
    try:
        raw = headers.get("retry-after")
    except (AttributeError, TypeError):  # pragma: no cover - defensive
        return None
    if not raw:
        return None
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        return None  # an HTTP-date is not worth parsing for a 3-attempt retry


def _loads_json(content: str) -> dict:
    text = content.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        if text.rstrip().endswith("```"):
            text = text.rstrip()[: -3]
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise LlmError("completion was not a JSON object") from None
        try:
            parsed = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LlmError("completion was not valid JSON") from exc
    if not isinstance(parsed, dict):
        raise LlmError("completion JSON was not an object")
    return parsed
