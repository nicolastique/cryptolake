from __future__ import annotations

from cryptolake import load, storage


def test_to_rows_orders_values_like_columns():
    records = [
        {
            "id": "bitcoin",
            "symbol": "btc",
            "name": "Bitcoin",
            "current_price": 100000.5,
            "market_cap": 2_000_000_000_000,
            "market_cap_rank": 1,
        }
    ]
    rows = load.to_rows(records, "2026-12-10")
    assert len(rows) == 1
    row = dict(zip(load.COLUMNS, rows[0], strict=True))
    assert row["snapshot_date"] == "2026-12-10"
    assert row["coin_id"] == "bitcoin"
    assert row["symbol"] == "btc"
    assert row["current_price"] == 100000.5
    assert row["total_volume"] is None  # missing fields become NULL


def test_to_rows_skips_records_without_id():
    rows = load.to_rows([{"symbol": "x"}, {"id": "", "symbol": "y"}, {"id": "ok"}], "2026-12-10")
    assert [r[1] for r in rows] == ["ok"]


def test_raw_key_is_partitioned_by_date():
    assert storage.raw_key("2026-12-10") == "coingecko/markets/dt=2026-12-10/markets.json"
