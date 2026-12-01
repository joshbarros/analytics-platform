# Architecture

```mermaid
flowchart LR
    CSV[seeds/*.csv] --> DBT[dbt: staging views]
    DBT --> DIM[dim_customers]
    DBT --> FCT[fct_revenue]
    DIM --> MB[Metabase dashboards]
    FCT --> MB
    PG[(Postgres 16)] --- DBT
    PG --- MB
    CI[GitHub Actions: dbt parse] -. validates .-> DBT
```

## Components

- **seeds**: raw CSVs loaded into Postgres by `dbt seed` (orders, customers)
- **staging**: `stg_orders`, `stg_customers` -- typed, normalized views
- **marts**: `dim_customers` (lifetime value) and `fct_revenue` (paid revenue by month/country)
- **Metabase**: connects to Postgres, visualizes the marts
- **CI**: `dbt parse` compiles every model and test on each push

## Deployment topology (single VPS)

```mermaid
flowchart LR
    U[Browser] --> T[Traefik :443]
    T --> MB[Metabase container]
    MB --> PG[(Postgres container)]
    DBT[dbt run job] --> PG
```

Metabase is the only public surface; Postgres stays on the internal Docker network. The dbt job
runs as a one-shot container (`docker compose up dbt`) or from cron for scheduled refreshes.
