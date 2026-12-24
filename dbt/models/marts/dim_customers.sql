-- Dimension: one row per real customer (customer_unique_id), with location
-- taken from their most recent order and simple lifetime facts.
with latest_location as (
    select
        customer_unique_id,
        arg_max(zip_code_prefix, o.purchased_at) as zip_code_prefix,
        arg_max(city, o.purchased_at) as city,
        arg_max(state, o.purchased_at) as state
    from {{ ref('stg_customers') }} c
    join {{ ref('stg_orders') }} o using (customer_id)
    group by customer_unique_id
),

lifetime as (
    select
        customer_unique_id,
        min(purchase_date) as first_purchase_date,
        max(purchase_date) as last_purchase_date,
        count(*) as orders_count,
        sum(order_value) as lifetime_value
    from {{ ref('fct_orders') }}
    where is_valid_sale
    group by customer_unique_id
)

select
    l.customer_unique_id,
    l.zip_code_prefix,
    l.city,
    l.state,
    g.latitude,
    g.longitude,
    lt.first_purchase_date,
    date_trunc('month', lt.first_purchase_date)::date as cohort_month,
    lt.last_purchase_date,
    coalesce(lt.orders_count, 0) as orders_count,
    coalesce(lt.lifetime_value, 0) as lifetime_value,
    coalesce(lt.orders_count, 0) > 1 as is_repeat_customer
from latest_location l
left join lifetime lt using (customer_unique_id)
left join {{ ref('stg_geolocation') }} g using (zip_code_prefix)
