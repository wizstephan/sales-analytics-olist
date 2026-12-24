-- One row per month: the sales KPIs a manager looks at first.
with valid as (
    select * from {{ ref('fct_orders') }}
    where is_valid_sale
      and purchase_date between date '{{ var("analysis_start") }}' and date '{{ var("analysis_end") }}'
)
select
    purchase_month as month,
    count(*) as orders,
    count(distinct customer_unique_id) as customers,
    count(distinct case when customer_order_number = 1 then customer_unique_id end) as new_customers,
    count(distinct case when customer_order_number > 1 then customer_unique_id end) as returning_customers,
    round(sum(product_revenue), 2) as product_revenue,
    round(sum(freight_revenue), 2) as freight_revenue,
    round(sum(order_value), 2) as gmv,
    round(avg(order_value), 2) as avg_order_value,
    round(avg(review_score), 3) as avg_review_score,
    round(avg(case when is_late then 1.0 when is_late = false then 0.0 end), 4) as late_delivery_rate,
    round(avg(delivery_days), 2) as avg_delivery_days
from valid
group by purchase_month
order by purchase_month
