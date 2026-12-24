select
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp as purchased_at,
    cast(order_purchase_timestamp as date) as purchase_date,
    order_approved_at as approved_at,
    order_delivered_carrier_date as shipped_at,
    order_delivered_customer_date as delivered_at,
    order_estimated_delivery_date as estimated_delivery_at,
    order_status not in (
        {%- for s in var('invalid_statuses') %}'{{ s }}'{{ "," if not loop.last }}{% endfor -%}
    ) as is_valid_sale
from {{ source('raw', 'orders') }}
