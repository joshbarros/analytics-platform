"""Export aggregated marts to a static metrics.json for the dashboard.

Reads only the dbt marts (fct_repo_snapshot, agg_repos_by_language) and writes a
small JSON blob consumed by the static data app. Safe/idempotent.
"""
import datetime
import json
import os

import psycopg2

DB = dict(
    host=os.environ.get("DB_HOST", "localhost"),
    port=int(os.environ.get("DB_PORT", "5432")),
    dbname=os.environ.get("DB_NAME", "analytics"),
    user=os.environ.get("DB_USER", "analytics"),
    password=os.environ.get("DB_PASSWORD", "analytics"),
)
OUT = os.environ.get("OUT", "dashboard/metrics.json")


def main():
    conn = psycopg2.connect(**DB)
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                select
                    count(*) filter (where not is_fork),
                    count(distinct language),
                    coalesce(round(sum(size_kb) filter (where not is_fork) / 1024.0, 1), 0),
                    count(*) filter (where not is_fork and pushed_at > now() - interval '30 days'),
                    coalesce(sum(stars) filter (where not is_fork), 0)
                from analytics.fct_repo_snapshot
                """
            )
            own, langs, mb, active, stars = cur.fetchone()

            cur.execute(
                """
                select language, repos, total_mb
                from analytics.agg_repos_by_language
                where language <> 'Unknown'
                order by repos desc
                limit 12
                """
            )
            languages = [
                {"language": l, "repos": int(r), "total_mb": float(t or 0)}
                for l, r, t in cur.fetchall()
            ]

            cur.execute(
                """
                select to_char(date_trunc('month', pushed_at), 'YYYY-MM') as m,
                       count(*) as c
                from analytics.fct_repo_snapshot
                where not is_fork and pushed_at is not null
                group by 1 order by 1
                """
            )
            activity = [{"month": m, "repos_pushed": int(c)} for m, c in cur.fetchall()]

            cur.execute(
                """
                select name, coalesce(size_mb, 0), coalesce(language, 'Unknown')
                from analytics.fct_repo_snapshot
                where not is_fork
                order by size_kb desc
                limit 10
                """
            )
            largest = [
                {"name": n, "size_mb": float(s or 0), "language": lg}
                for n, s, lg in cur.fetchall()
            ]
    finally:
        conn.close()

    data = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": "github:joshbarros",
        "kpis": {
            "own_repos": int(own),
            "languages": int(langs),
            "own_size_mb": float(mb or 0),
            "active_30d": int(active),
            "stars": int(stars or 0),
        },
        "languages": languages,
        "activity": activity,
        "largest": largest,
    }

    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(data, f, indent=2)
    print(f"metrics written to {OUT} ({len(data['activity'])} activity points)")


if __name__ == "__main__":
    main()
