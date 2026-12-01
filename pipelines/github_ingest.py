"""Ingest GitHub repo telemetry for a user into Postgres (raw snapshot table).

Pure stdlib for the HTTP call + psycopg2 for the load. Snapshot-per-run so dbt
can build time-series marts. Safe to run on a schedule (idempotent per fetched_at).
"""
import datetime
import json
import os
import urllib.request

import psycopg2

GH_USER = os.environ.get("GH_USER", "joshbarros")
GH_TOKEN = os.environ.get("GITHUB_TOKEN", "").strip()
DB = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    port=int(os.environ.get("DB_PORT", "5432")),
    dbname=os.environ.get("DB_NAME", "analytics"),
    user=os.environ.get("DB_USER", "analytics"),
    password=os.environ.get("DB_PASSWORD", "analytics"),
)


def ts(value):
    if not value:
        return None
    return datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))


def fetch_repos(user):
    repos, page = [], 1
    while page <= 5:
        url = f"https://api.github.com/users/{user}/repos?per_page=100&page={page}&sort=updated"
        req = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "portfolio-pipeline"},
        )
        if GH_TOKEN:
            req.add_header("Authorization", f"Bearer {GH_TOKEN}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            batch = json.load(resp)
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos


DDL = """
create schema if not exists analytics;
create table if not exists analytics.raw_github_repos (
    full_name   text not null,
    name        text,
    language    text,
    size_kb     int,
    stars       int,
    forks       int,
    open_issues int,
    archived    boolean,
    is_fork     boolean,
    pushed_at   timestamptz,
    created_at  timestamptz,
    fetched_at  timestamptz not null,
    primary key (full_name, fetched_at)
);
"""

INSERT = """
insert into analytics.raw_github_repos
    (full_name, name, language, size_kb, stars, forks, open_issues,
     archived, is_fork, pushed_at, created_at, fetched_at)
values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
on conflict do nothing
"""


def main():
    repos = fetch_repos(GH_USER)
    fetched_at = datetime.datetime.now(datetime.timezone.utc)
    rows = [
        (
            r.get("full_name"),
            r.get("name"),
            r.get("language"),
            r.get("size"),
            r.get("stargazers_count"),
            r.get("forks_count"),
            r.get("open_issues_count"),
            r.get("archived"),
            r.get("fork"),
            ts(r.get("pushed_at")),
            ts(r.get("created_at")),
            fetched_at,
        )
        for r in repos
    ]
    conn = psycopg2.connect(**DB)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(DDL)
            cur.executemany(INSERT, rows)
    finally:
        conn.close()
    print(f"ingested {len(rows)} repos for {GH_USER} at {fetched_at.isoformat()}")


if __name__ == "__main__":
    main()
