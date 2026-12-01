with source as (
    select * from {{ ref('raw_orders') }}
)

select
    order_id,
    customer_id,
    cast(order_ts as timestamp) as order_ts,
    amount_cents,
    amount_cents / 100.0 as amount_usd,
    lower(status) as status
from source
