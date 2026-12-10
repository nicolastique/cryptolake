from __future__ import annotations

import pytest
import requests

from cryptolake import extract


class FakeResponse:
    def __init__(self, status_code: int, payload=None):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeSession:
    """Returns queued responses (or raises queued exceptions) in order."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def get(self, url, params=None, timeout=None):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def no_sleep(_seconds: float) -> None:
    return None


def test_fetch_markets_returns_records():
    session = FakeSession([FakeResponse(200, [{"id": "bitcoin"}])])
    result = extract.fetch_markets(session=session, sleep=no_sleep)
    assert result == [{"id": "bitcoin"}]
    assert session.calls == 1


def test_fetch_markets_retries_on_rate_limit_then_succeeds():
    session = FakeSession([FakeResponse(429), FakeResponse(200, [{"id": "ethereum"}])])
    result = extract.fetch_markets(session=session, sleep=no_sleep)
    assert result == [{"id": "ethereum"}]
    assert session.calls == 2


def test_fetch_markets_retries_on_network_error():
    session = FakeSession([requests.ConnectionError("boom"), FakeResponse(200, [{"id": "x"}])])
    assert extract.fetch_markets(session=session, sleep=no_sleep) == [{"id": "x"}]


def test_fetch_markets_gives_up_after_max_retries():
    session = FakeSession([FakeResponse(503)] * 3)
    with pytest.raises(extract.ExtractionError):
        extract.fetch_markets(session=session, max_retries=3, sleep=no_sleep)
    assert session.calls == 3


def test_fetch_markets_does_not_retry_client_errors():
    session = FakeSession([FakeResponse(404)])
    with pytest.raises(extract.ExtractionError):
        extract.fetch_markets(session=session, sleep=no_sleep)
    assert session.calls == 1


def test_fetch_markets_rejects_empty_payload():
    session = FakeSession([FakeResponse(200, [])])
    with pytest.raises(extract.ExtractionError):
        extract.fetch_markets(session=session, sleep=no_sleep)
