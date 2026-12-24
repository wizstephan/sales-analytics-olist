-- Singular test: the monthly mart must add up to the order fact for the same window.
with mart as (select sum(gmv) as total from {{ ref('mart_monthly_sales') }}),
fact as (
    select sum(order_value) as total
    from {{ ref('fct_orders') }}
    where is_valid_sale
      and purchase_date between date '{{ var("analysis_start") }}' and date '{{ var("analysis_end") }}'
)
select * from mart, fact where abs(mart.total - fact.total) > 1
