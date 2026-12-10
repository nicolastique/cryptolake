FROM apache/airflow:2.10.4-python3.11

USER airflow

RUN pip install --no-cache-dir boto3

# dbt lives in its own virtualenv so its dependencies never clash with Airflow's.
# Versions are pinned: an unpinned dbt-core resolves to 2.x, which does not
# support the Postgres adapter yet.
RUN python -m venv /opt/airflow/dbt_venv \
    && /opt/airflow/dbt_venv/bin/pip install --no-cache-dir --default-timeout=120 --retries 10 \
       "dbt-core==1.8.10" "dbt-postgres==1.8.2" "dbt-adapters==1.16.3" "dbt-common==1.27.1"