# analytics-platform

A small but real modern analytics stack: **dbt** models with tests, **Postgres** as the warehouse,
**Metabase** for BI, orchestrated with Docker Compose and validated in CI. Designed to run on a single
VPS (or locally) and to be a template for production-style ELT.

## Stack

- **dbt-postgres 1.9** -- staging + marts models, `unique`/`not_null`/`accepted_values` tests
- **Postgres 16** -- warehouse
- **Metabase** -- BI dashboards on top of the marts
- **Docker Compose** -- one command to bring everything up
- **GitHub Actions** -- `dbt parse` on every push (compiles all models and tests, no DB needed)

## Data flow

`seeds/` (raw CSVs) -> `stg_*` (staging views) -> `dim_customers` / `fct_revenue` (marts) -> Metabase.

- `stg_orders`, `stg_customers`: light typing/casing/normalization
- `dim_customers`: one row per customer, lifetime value, order count
- `fct_revenue`: paid revenue by month and country (AOV included)

## Quickstart

```bash
docker compose up -d db metabase   # start warehouse + BI
docker compose up dbt              # dbt seed + run + test (one shot)
# Metabase: http://localhost:3001
```

Or:

```bash
make up
```

Point Metabase at Postgres (`db:5432`, database `analytics`, user/password `analytics`) and explore
the `analytics` schema (`DIM_CUSTOMERS`, `FCT_REVENUE`).

## Quality gates

- `dbt test`: uniqueness + not-null on keys, accepted order statuses, non-null revenue
- CI runs `dbt parse` so any Jinja/SQL breakage fails the build

## Deploy notes

The compose stack is VPS-friendly. For a reverse-proxied host (Traefik/Caddy), expose Metabase on
a subdomain and keep Postgres internal. `profiles.yml` reads DB connection from env vars
(`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `DB_PORT`).
