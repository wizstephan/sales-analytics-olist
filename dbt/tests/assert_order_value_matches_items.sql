-- Singular test: an order's value must equal the sum of its item lines.
select o.order_id, o.order_value, sum(i.line_value) as items_total
from {{ ref('fct_orders') }} o
join {{ ref('fct_order_items') }} i using (order_id)
group by o.order_id, o.order_value
having abs(o.order_value - sum(i.line_value)) > 0.01
