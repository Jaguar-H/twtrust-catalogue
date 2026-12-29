"""Transport semantics: retry transient statuses, fail fast on configuration errors.

The distinction matters: a 429 that degrades a file removes an agent from the
report with no warning, while a 401 means the run cannot be trusted at all.
"""

from __future__ import annotations

import json
import urllib.error

import pytest

import twtrust_catalogue.llm.client as client_module
from twtrust_catalogue.core.config import LlmConfig
from twtrust_catalogue.core.exceptions import LlmUnavailable
from twtrust_catalogue.llm.client import ATTEMPTS, LlmClient, LlmError

CONFIG = LlmConfig(
    base_url="http://127.0.0.1:9999/v1", model="test-model", api_key=None, request_timeout=5
)
OK_BODY = {"choices": [{"message": {"content": '{"is_agent": false}'}}]}


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> FakeResponse:  # noqa: PYI034 - test double
        return self

    def __exit__(self, *exc: object) -> bool:
        return False


def _http_error(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
    headers = {"retry-after": retry_after} if retry_after else {}
    return urllib.error.HTTPError("http://127.0.0.1:9999/v1", code, "err", headers, None)


def _patch(monkeypatch, responses):
    """Serve ``responses`` in order; each item is either a dict or an exception."""
    calls: list[int] = []

    def fake_urlopen(request, timeout=None):
        calls.append(1)
        item = responses[min(len(calls) - 1, len(responses) - 1)]
        if isinstance(item, Exception):
            raise item
        return FakeResponse(item)

    monkeypatch.setattr(client_module.urllib.request, "urlopen", fake_urlopen)
    return calls


def _record_sleeps(monkeypatch):
    sleeps: list[float] = []
    monkeypatch.setattr(client_module.time, "sleep", sleeps.append)
    return sleeps


def test_throttle_is_retried_and_then_succeeds(monkeypatch):
    calls = _patch(monkeypatch, [_http_error(429), _http_error(429), OK_BODY])
    sleeps = _record_sleeps(monkeypatch)

    answer = LlmClient(CONFIG).chat_json("system", "user")

    assert answer == {"is_agent": False}
    assert len(calls) == 3
    assert len(sleeps) == 2


def test_persistent_throttle_degrades_only_this_file(monkeypatch):
    calls = _patch(monkeypatch, [_http_error(429)])
    _record_sleeps(monkeypatch)

    with pytest.raises(LlmError):
        LlmClient(CONFIG).chat_json("system", "user")
    assert len(calls) == ATTEMPTS


def test_broken_endpoint_aborts_after_retries(monkeypatch):
    calls = _patch(monkeypatch, [_http_error(503)])
    _record_sleeps(monkeypatch)

    with pytest.raises(LlmUnavailable):
        LlmClient(CONFIG).chat_json("system", "user")
    assert len(calls) == ATTEMPTS


def test_bad_key_is_not_retried(monkeypatch):
    calls = _patch(monkeypatch, [_http_error(401)])
    sleeps = _record_sleeps(monkeypatch)

    with pytest.raises(LlmUnavailable):
        LlmClient(CONFIG).chat_json("system", "user")
    assert len(calls) == 1
    assert sleeps == []


def test_unknown_status_is_not_retried(monkeypatch):
    calls = _patch(monkeypatch, [_http_error(400)])
    _record_sleeps(monkeypatch)

    with pytest.raises(LlmError):
        LlmClient(CONFIG).chat_json("system", "user")
    assert len(calls) == 1


def test_retry_after_header_is_honoured(monkeypatch):
    _patch(monkeypatch, [_http_error(429, retry_after="2"), OK_BODY])
    sleeps = _record_sleeps(monkeypatch)

    LlmClient(CONFIG).chat_json("system", "user")

    assert sleeps == [2.0]


def test_backoff_grows_between_attempts(monkeypatch):
    _patch(monkeypatch, [_http_error(429), _http_error(429), OK_BODY])
    sleeps = _record_sleeps(monkeypatch)

    LlmClient(CONFIG).chat_json("system", "user")

    assert sleeps[0] < sleeps[1]
