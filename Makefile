.PHONY: up down logs test lint dbt-docs reset

up:
	docker compose up -d --build
	@echo "Airflow:  http://localhost:8080  (admin / admin)"
	@echo "Lake UI:  http://localhost:8888/buckets/  (SeaweedFS filer)"
	@echo "Metabase: http://localhost:3000"

down:
	docker compose down

reset:
	docker compose down -v

logs:
	docker compose logs -f airflow-scheduler

test:
	pytest -q

lint:
	ruff check .

dbt-docs:
	docker compose exec airflow-scheduler bash -c \
	  "cd /opt/airflow/dbt && /opt/airflow/dbt_venv/bin/dbt docs generate --profiles-dir ."
