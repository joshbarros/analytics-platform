.PHONY: up down dbt psql
up:
	docker compose up -d db metabase
	docker compose up dbt

dbt:
	docker compose rm -f dbt || true
	docker compose up dbt

down:
	docker compose down

psql:
	docker compose exec db psql -U analytics -d analytics
