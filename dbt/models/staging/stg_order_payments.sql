select
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value
from {{ source('raw', 'order_payments') }}
where payment_type <> 'not_defined'   -- 3 rows with value 0 and no payment method
