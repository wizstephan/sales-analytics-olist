-- Cohort retention: customers grouped by the month of their first purchase,
-- then the share of them who bought again N months later.
with orders as (
    select o.customer_unique_id, o.purchase_month, c.cohort_month
    from {{ ref('fct_orders') }} o
    join {{ ref('dim_customers') }} c using (customer_unique_id)
    where o.is_valid_sale
      and o.purchase_date between date '{{ var("analysis_start") }}' and date '{{ var("analysis_end") }}'
      and c.cohort_month >= date '{{ var("analysis_start") }}'
),

activity as (
    select
        cohort_month,
        date_diff('month', cohort_month, purchase_month) as month_number,
        count(distinct customer_unique_id) as active_customers
    from orders
    group by 1, 2
),

sizes as (
    select cohort_month, active_customers as cohort_size
    from activity
    where month_number = 0
)

select
    a.cohort_month,
    a.month_number,
    s.cohort_size,
    a.active_customers,
    round(a.active_customers / s.cohort_size, 4) as retention_rate
from activity a
join sizes s using (cohort_month)
order by 1, 2
