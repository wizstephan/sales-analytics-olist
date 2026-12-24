-- Fact table: one row per order, with money, delivery and review measures.
with items as (
    select
        order_id,
        count(*) as items_count,
        count(distinct seller_id) as sellers_count,
        sum(price) as product_revenue,
        sum(freight_value) as freight_revenue
    from {{ ref('stg_order_items') }}
    group by order_id
),

payments as (
    select
        order_id,
        sum(payment_value) as payment_value,
        max(payment_installments) as max_installments,
        -- the method that paid the biggest part of the order
        arg_max(payment_type, payment_value) as main_payment_type
    from {{ ref('stg_order_payments') }}
    group by order_id
),

orders as (
    select
        o.*,
        c.customer_unique_id,
        c.state as customer_state
    from {{ ref('stg_orders') }} o
    join {{ ref('stg_customers') }} c using (customer_id)
),

numbered as (
    select
        order_id,
        -- 1 = the customer's first valid purchase, 2 = second, ...
        case when is_valid_sale then
            row_number() over (
                partition by customer_unique_id, is_valid_sale
                order by purchased_at, order_id
            )
        end as customer_order_number
    from orders
)

select
    o.order_id,
    o.customer_id,
    o.customer_unique_id,
    o.customer_state,
    o.order_status,
    o.is_valid_sale,
    o.purchased_at,
    o.purchase_date,
    date_trunc('month', o.purchase_date)::date as purchase_month,
    o.approved_at,
    o.shipped_at,
    o.delivered_at,
    o.estimated_delivery_at,
    coalesce(i.items_count, 0) as items_count,
    coalesce(i.sellers_count, 0) as sellers_count,
    coalesce(i.product_revenue, 0) as product_revenue,
    coalesce(i.freight_revenue, 0) as freight_revenue,
    coalesce(i.product_revenue, 0) + coalesce(i.freight_revenue, 0) as order_value,
    p.payment_value,
    p.main_payment_type,
    p.max_installments,
    date_diff('day', o.purchased_at, o.delivered_at) as delivery_days,
    date_diff('day', o.purchased_at, o.estimated_delivery_at) as promised_days,
    case when o.delivered_at is not null
         then cast(o.delivered_at as date) > cast(o.estimated_delivery_at as date) end as is_late,
    r.review_score,
    r.has_comment as review_has_comment,
    n.customer_order_number,
    n.customer_order_number > 1 as is_repeat_purchase
from orders o
left join items i using (order_id)
left join payments p using (order_id)
left join {{ ref('stg_order_reviews') }} r using (order_id)
left join numbered n using (order_id)
