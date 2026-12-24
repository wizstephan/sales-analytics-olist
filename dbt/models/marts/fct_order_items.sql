-- Fact table: one row per product line in an order (what was sold, by whom, for how much).
select
    i.order_item_key,
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    o.customer_unique_id,
    o.purchase_date,
    o.purchase_month,
    o.order_status,
    o.is_valid_sale,
    i.price,
    i.freight_value,
    i.price + i.freight_value as line_value,
    o.review_score
from {{ ref('stg_order_items') }} i
join {{ ref('fct_orders') }} o using (order_id)
