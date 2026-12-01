with source as (
    select * from {{ ref('raw_customers') }}
)

select
    customer_id,
    name,
    upper(country) as country,
    cast(signup_date as date) as signup_date
from source
