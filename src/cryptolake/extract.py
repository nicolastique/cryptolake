"""Extraction from the CoinGecko public API (no API key required)."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Any

import requests

log = logging.getLogger(__name__)

BASE_URL = "https://api.coingecko.com/api/v3"
MARKETS_ENDPOINT = f"{BASE_URL}/coins/markets"
RETRYABLE_STATUS = {429, 500, 502, 503, 504}


class ExtractionError(RuntimeError):
    """Raised when the API cannot return usable data."""


def fetch_markets(
    vs_currency: str = "usd",
    per_page: int = 50,
    page: int = 1,
    *,
    max_retries: int = 5,
    backoff_seconds: float = 2.0,
    timeout: int = 30,
    session: Any = None,
    sleep: Callable[[float], None] = time.sleep,
) -> list[dict[str, Any]]:
    """Return the top coins by market cap as a list of raw API records.

    Retries with exponential backoff on rate limits (429) and 5xx errors,
    because the free CoinGecko tier is rate limited.
    """
    http = session or requests
    params = {
        "vs_currency": vs_currency,
        "order": "market_cap_desc",
        "per_page": per_page,
        "page": page,
        "sparkline": "false",
    }

    for attempt in range(1, max_retries + 1):
        try:
            response = http.get(MARKETS_ENDPOINT, params=params, timeout=timeout)
        except requests.RequestException as exc:
            log.warning("Request failed (attempt %s/%s): %s", attempt, max_retries, exc)
        else:
            if response.status_code == 200:
                data = response.json()
                if not isinstance(data, list) or not data:
                    raise ExtractionError("API returned an empty or unexpected payload")
                log.info("Fetched %s records from CoinGecko", len(data))
                return data
            if response.status_code not in RETRYABLE_STATUS:
                raise ExtractionError(f"Non-retryable HTTP status {response.status_code}")
            log.warning(
                "HTTP %s (attempt %s/%s), will retry", response.status_code, attempt, max_retries
            )

        if attempt < max_retries:
            sleep(backoff_seconds * 2 ** (attempt - 1))

    raise ExtractionError(f"Gave up after {max_retries} attempts")
