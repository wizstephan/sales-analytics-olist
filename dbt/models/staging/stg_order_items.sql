select
    order_id,
    order_item_id,
    order_id || '-' || order_item_id as order_item_key,
    product_id,
    seller_id,
    shipping_limit_date as shipping_limit_at,
    price,
    freight_value
from {{ source('raw', 'order_items') }}
