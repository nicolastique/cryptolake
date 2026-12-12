# CryptoLake

[![CI](https://github.com/nicolastique/cryptolake/actions/workflows/ci.yml/badge.svg)](https://github.com/nicolastique/cryptolake/actions/workflows/ci.yml)

A batch ELT pipeline for cryptocurrency market data. Every day it pulls the top 50 coins from the CoinGecko public API, stores the raw snapshots in an S3-compatible data lake, loads them into a Postgres warehouse, and transforms them with dbt into tested, analytics-ready models (daily returns, 7-day volatility, BTC dominance). Orchestrated with Airflow, with idempotent loads, retries and data quality tests; the whole stack runs locally with Docker Compose. Metabase is included for dashboards.

## Architecture

```mermaid
flowchart LR
    A[CoinGecko API] -->|extract + retries| B[(S3 data lake - SeaweedFS<br/>raw JSON, partitioned by date)]
    B -->|idempotent load| C[(Postgres warehouse<br/>schema raw)]
    C -->|dbt run| D[(schema analytics<br/>staging -> dim / fact -> marts)]
    D -->|dbt test| E[Data quality checks]
    D --> F[Metabase - BI layer]
    G[Airflow] -. orchestrates .-> A
    G -. orchestrates .-> B
    G -. orchestrates .-> C
    G -. orchestrates .-> D
```

| Layer | Tool | Why |
|---|---|---|
| Orchestration | Apache Airflow 2.10 | Scheduling, retries, task dependencies |
| Data lake | SeaweedFS (S3-compatible) | Keeps the raw, immutable source of truth; any S3 store works |
| Warehouse | PostgreSQL 16 | Simple, free, great for analytics at this scale |
| Transformation | dbt (dbt-postgres) | Versioned SQL, lineage, tests, docs |
| BI | Metabase | BI layer included; connect it to the `analytics` schema to build dashboards |
| Infra | Docker Compose | One-command, reproducible environment |
| Quality | pytest, ruff, dbt tests, GitHub Actions | Code and data quality gates |

## Data model

- `raw.coin_markets`: one row per coin per day, as received (primary key `snapshot_date, coin_id`).
- `stg_coin_markets` (view): renamed and typed columns.
- `dim_coin`: one row per coin with its latest attributes.
- `fct_coin_daily`: daily price, market cap and volume plus `daily_return`.
- `mart_coin_metrics`: 7-day moving average, 7-day volatility and rank movement.
- `mart_market_overview`: total market cap, volume and BTC dominance per day.

## Engineering decisions worth noting

- **Idempotent loads.** Each run deletes and reinserts its date partition in a single transaction, so retries and reruns never duplicate data.
- **Raw data is kept.** The lake stores the untouched API payload, so models can be rebuilt from scratch at any time (ELT, not ETL).
- **Resilient extraction.** Exponential backoff on HTTP 429/5xx, with unit tests for every retry path.
- **dbt isolated in its own virtualenv** inside the Airflow image to avoid dependency conflicts.
- **Data quality is part of the DAG.** `dbt test` runs after every `dbt run` (uniqueness, not-null, referential integrity and a custom positivity test), and source freshness is declared.
- **Snapshot semantics.** The markets endpoint only returns current data, so history is built up day by day by the daily schedule.
- **Pinned dbt Core 1.8.** An unpinned `dbt-core` install resolves to 2.x, which does not support the Postgres adapter yet, so the dbt version is pinned in both the Docker image and CI.

## Quickstart

Requirements: Docker with Compose.

```bash
cp .env.example .env
make up
```

| Service | URL | Credentials |
|---|---|---|
| Airflow | http://localhost:8080 | admin / admin |
| Data lake UI | http://localhost:8888/buckets/ | none |
| Metabase | http://localhost:3000 | created on first visit |
| Warehouse (psql) | localhost:5433 | warehouse / warehouse |

1. Open Airflow, unpause `cryptolake_daily` and trigger it manually.
2. Check the raw file in the lake UI (bucket `cryptolake-raw`).
3. In Metabase, add a PostgreSQL database (host `warehouse`, port `5432`, db `warehouse`) and explore the `analytics` schema.

## Development

```bash
pip install -r requirements-dev.txt
make test   # pytest
make lint   # ruff
```

CI runs lint and unit tests, and also builds the dbt models against a throwaway Postgres with seed data.

## Roadmap

- [ ] Historical backfill using the `/coins/{id}/market_chart` endpoint
- [ ] Spark job to compute rolling features at scale
- [ ] Great Expectations or Soda for richer data contracts
- [ ] Alerting on failures (Slack / email)
- [ ] Terraform + deploy to a cloud warehouse (BigQuery or Snowflake)
- [ ] Streaming ingestion with Kafka for real-time prices

## License

MIT
