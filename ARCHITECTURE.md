# Architecture

A small but production-shaped **ELT + BI** platform: a real API is ingested into Postgres,
transformed with **dbt** (staging → marts, tested), and served three ways — a data app, Metabase
dashboards, and generated dbt docs — all behind Caddy with automatic TLS and hourly refresh.

## Live endpoints

| Surface | URL | Stack |
| --- | --- | --- |
| Data app (custom dashboard) | https://data.portfolio.josuebarros.com | static HTML + Chart.js, reads `metrics.json` |
| Metabase (BI) | https://analytics.portfolio.josuebarros.com | Metabase |
| dbt docs (lineage + column docs) | https://dbt.portfolio.josuebarros.com | dbt docs + nginx |

## System overview

```mermaid
flowchart LR
    API[GitHub API<br/>/users/:user/repos] --> ING[Python ingester<br/>snapshot per run]
    ING --> RAW[(Postgres · analytics.raw_github_repos)]
    RAW --> STG[dbt staging<br/>stg_github_repos]
    STG --> MART1[fct_repo_snapshot]
    STG --> MART2[agg_repos_by_language]
    STG --> MART3[agg_repo_activity]
    MART1 --> EXP[export_metrics.py]
    MART2 --> EXP
    MART3 --> EXP
    EXP --> JSON[dashboard/metrics.json]
    JSON --> APP[Data app<br/>data.portfolio...]
    MART1 --> MB[Metabase dashboards]
    MART2 --> MB
    MART3 --> MB
    MART1 --> DOCS[dbt docs<br/>dbt.portfolio...]
```

## dbt DAG

```mermaid
graph TD
    SRC[source: raw.raw_github_repos] --> STG[stg_github_repos]
    ORD[seed: raw_orders] --> STGO[stg_orders]
    CUS[seed: raw_customers] --> STGC[stg_customers]
    STGO --> DIM[dim_customers]
    STGC --> DIM
    STGO --> FCT[fct_revenue]
    STGC --> FCT
    STG --> SNAP[fct_repo_snapshot]
    STG --> LANG[agg_repos_by_language]
    STG --> ACT[agg_repo_activity]
```

- **staging**: light typing/normalization, one view per source/seed
- **marts**: `fct_repo_snapshot` (latest per repo, days-since-push), `agg_repos_by_language`,
  `agg_repo_activity`; plus the commerce marts `dim_customers` / `fct_revenue`
- **tests**: `unique`, `not_null`, `accepted_values` on keys and enums (19 data tests)

## Orchestration

```mermaid
sequenceDiagram
    participant Cron as cron (hourly :17)
    participant Pipeline as pipeline container
    participant GH as GitHub API
    participant PG as Postgres
    participant DBT as dbt
    participant FS as dashboard/metrics.json
    Cron->>Pipeline: docker compose run pipeline
    Pipeline->>GH: fetch repos (paginated)
    Pipeline->>PG: insert snapshot rows
    Pipeline->>DBT: dbt seed + run + test
    DBT->>PG: build views/tables, run tests
    Pipeline->>DBT: dbt docs generate
    Pipeline->>FS: export_metrics.py
```

## Deployment topology

```mermaid
flowchart LR
    U[Internet] --> CADDY[Caddy :80/:443<br/>auto TLS]
    CADDY -->|data.portfolio| DASH[nginx dashboard :8102]
    CADDY -->|analytics.portfolio| MB[Metabase :8100]
    CADDY -->|dbt.portfolio| DOCS[nginx docs :8101]
    DASH -. metrics.json .- FS[(dashboard/)]
    MB --> PG[(Postgres)]
    DOCS -. target/ .- DBTDSK[(dbt target/)]
    PIPE[pipeline job] --> PG
    PIPE --> FS
    PIPE --> DBTDSK
```

Everything is defined in `docker-compose.yml`: `db`, `pipeline`, `metabase`, `docs`, `dashboard`.
Caddy terminates TLS and reverse-proxies each subdomain to the matching container on `127.0.0.1`.

## CI/CD

```mermaid
flowchart LR
    DEV[git push] --> CI[GitHub Actions: dbt parse]
    CI -->|green| DONE[artifact validated]
    CRON[cron :17] --> RUN[ingest → dbt run/test → docs → metrics]
    RUN --> LIVE[live dashboards + docs]
```

- Every push runs `dbt parse` (compiles all models + tests, no DB needed)
- On the host, a cron job runs the full pipeline hourly and regenerates `metrics.json` + dbt docs

## Quality gates

- dbt `unique` / `not_null` / `accepted_values` tests (19 tests, green on every run)
- Snapshot ingestion is idempotent: primary key `(full_name, fetched_at)`
- dbt models are re-runnable; marts are deterministic given the latest snapshot

## Repository layout

```
analytics-platform/
├─ db/                      # Postgres (compose service, pgdata volume)
├─ pipelines/
│  ├─ github_ingest.py      # GitHub API → raw_github_repos
│  └─ export_metrics.py     # marts → dashboard/metrics.json
├─ models/
│  ├─ staging/              # stg_* views
│  └─ marts/                # fct_* / agg_* / dim_*
├─ seeds/                   # raw_orders.csv, raw_customers.csv
├─ dashboard/index.html     # static data app (Chart.js, reads /metrics.json)
├─ target/                  # dbt artifacts + docs (served by nginx)
├─ docker-compose.yml       # db, pipeline, metabase, docs, dashboard
├─ Dockerfile               # python + dbt-postgres + psycopg2 (pipeline image)
└─ ARCHITECTURE.md
```
