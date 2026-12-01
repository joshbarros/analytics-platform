select
    c.customer_id,
    c.name,
    c.country,
    c.signup_date,
    count(o.order_id) as orders_count,
    coalesce(sum(o.amount_usd), 0) as lifetime_usd
from {{ ref('stg_customers') }} as c
left join {{ ref('stg_orders') }} as o using (customer_id)
group by c.customer_id, c.name, c.country, c.signup_date
