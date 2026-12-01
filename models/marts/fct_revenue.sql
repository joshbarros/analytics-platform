select
    date_trunc('month', o.order_ts) as month,
    c.country,
    count(*) as orders,
    sum(o.amount_usd) as revenue_usd,
    avg(o.amount_usd) as aov_usd
from {{ ref('stg_orders') }} as o
join {{ ref('stg_customers') }} as c using (customer_id)
where o.status = 'paid'
group by date_trunc('month', o.order_ts), c.country
