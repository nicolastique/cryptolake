"""Idempotent load of raw snapshots into the Postgres warehouse (raw layer)."""

from __future__ import annotations

import os
from datetime import date
from typing import Any

COLUMNS = [
    "snapshot_date",
    "coin_id",
    "symbol",
    "name",
    "current_price",
    "market_cap",
    "market_cap_rank",
    "total_volume",
    "high_24h",
    "low_24h",
    "price_change_percentage_24h",
    "circulating_supply",
    "ath",
    "last_updated",
]

DDL = """
create schema if not exists raw;

create table if not exists raw.coin_markets (
    snapshot_date date not null,
    coin_id text not null,
    symbol text,
    name text,
    current_price numeric,
    market_cap numeric,
    market_cap_rank integer,
    total_volume numeric,
    high_24h numeric,
    low_24h numeric,
    price_change_percentage_24h numeric,
    circulating_supply numeric,
    ath numeric,
    last_updated timestamptz,
    ingested_at timestamptz not null default now(),
    primary key (snapshot_date, coin_id)
);
"""


def to_rows(records: list[dict[str, Any]], snapshot_date: str | date) -> list[tuple]:
    """Turn raw API records into tuples ordered like COLUMNS.

    Records without an ``id`` are skipped (they cannot be keyed).
    """
    rows: list[tuple] = []
    for rec in records:
        if not rec.get("id"):
            continue
        values = {
            "snapshot_date": snapshot_date,
            "coin_id": rec["id"],
            **{col: rec.get(col) for col in COLUMNS if col not in ("snapshot_date", "coin_id")},
        }
        rows.append(tuple(values[col] for col in COLUMNS))
    return rows


def get_connection() -> Any:
    import psycopg2

    return psycopg2.connect(
        host=os.environ.get("WAREHOUSE_HOST", "localhost"),
        port=int(os.environ.get("WAREHOUSE_PORT", "5432")),
        user=os.environ.get("WAREHOUSE_USER", "warehouse"),
        password=os.environ.get("WAREHOUSE_PASSWORD", "warehouse"),
        dbname=os.environ.get("WAREHOUSE_DB", "warehouse"),
    )


def load_snapshot(records: list[dict[str, Any]], snapshot_date: str, conn: Any = None) -> int:
    """Replace the partition for ``snapshot_date`` with ``records``.

    Delete + insert run in a single transaction, so re-running the same day
    never duplicates data (idempotent) and never leaves a half-loaded state.
    """
    from psycopg2.extras import execute_values

    rows = to_rows(records, snapshot_date)
    if not rows:
        raise ValueError("No loadable rows in snapshot")

    owns_connection = conn is None
    conn = conn or get_connection()
    try:
        with conn, conn.cursor() as cur:
            cur.execute(DDL)
            cur.execute("delete from raw.coin_markets where snapshot_date = %s", (snapshot_date,))
            execute_values(
                cur,
                f"insert into raw.coin_markets ({', '.join(COLUMNS)}) values %s",
                rows,
            )
    finally:
        if owns_connection:
            conn.close()
    return len(rows)
