"""Daily CryptoLake pipeline.

extract_to_lake  -> raw JSON snapshot in the S3 data lake (partitioned by date)
load_to_warehouse -> idempotent load into Postgres `raw.coin_markets`
dbt_run          -> staging view + dimensional/mart tables in schema `analytics`
dbt_test         -> data quality tests (not_null, unique, relationships, custom)

CoinGecko's markets endpoint only returns the *current* market state, so the
snapshot date is the UTC date of extraction. Re-running a task on the same day
replaces that day's partition instead of duplicating it.
"""

from __future__ import annotations

import os
from datetime import UTC, datetime, timedelta

from airflow.decorators import dag, task
from airflow.operators.bash import BashOperator

DBT_BIN = "/opt/airflow/dbt_venv/bin/dbt"
DBT_DIR = "/opt/airflow/dbt"
BUCKET = os.environ.get("S3_BUCKET", "cryptolake-raw")

default_args = {
    "owner": "data-engineering",
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}


@dag(
    dag_id="cryptolake_daily",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["cryptolake", "batch", "elt"],
    doc_md=__doc__,
)
def cryptolake_daily():
    @task
    def extract_to_lake() -> dict:
        from cryptolake import extract, storage

        snapshot_date = datetime.now(UTC).date().isoformat()
        records = extract.fetch_markets(per_page=int(os.environ.get("TOP_N_COINS", "50")))
        key = storage.raw_key(snapshot_date)
        storage.put_json(BUCKET, key, records)
        return {"snapshot_date": snapshot_date, "bucket": BUCKET, "key": key}

    @task
    def load_to_warehouse(meta: dict) -> int:
        from cryptolake import load, storage

        records = storage.get_json(meta["bucket"], meta["key"])
        return load.load_snapshot(records, meta["snapshot_date"])

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} run --profiles-dir .",
    )
    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && {DBT_BIN} test --profiles-dir .",
    )

    loaded = load_to_warehouse(extract_to_lake())
    loaded >> dbt_run >> dbt_test


cryptolake_daily()
