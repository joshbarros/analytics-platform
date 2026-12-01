select
    full_name,
    name,
    coalesce(language, 'Unknown') as language,
    size_kb,
    round(size_kb / 1024.0, 1) as size_mb,
    stars,
    forks,
    open_issues,
    archived,
    is_fork,
    pushed_at,
    created_at,
    extract(day from (now() - pushed_at))::int as days_since_push
from {{ ref('stg_github_repos') }}
