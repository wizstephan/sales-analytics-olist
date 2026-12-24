-- Data quality check: a delivery date before the purchase date is impossible.
-- Olist's raw data has none at the time of writing; set to warn so a new extract does not break the build.
{{ config(severity='warn') }}
select order_id, purchased_at, delivered_at
from {{ ref('fct_orders') }}
where delivered_at < purchased_at
