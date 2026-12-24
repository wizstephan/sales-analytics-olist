-- RFM segmentation: Recency (days since last order), Frequency (number of orders),
-- Monetary (money spent). Measured on the day after the analysis window ends.
{% set reference_date = "date '" ~ var('analysis_end') ~ "' + interval 1 day" %}

with base as (
    select
        customer_unique_id,
        date_diff('day', max(purchase_date), {{ reference_date }}) as recency_days,
        count(*) as frequency,
        round(sum(order_value), 2) as monetary
    from {{ ref('fct_orders') }}
    where is_valid_sale and purchase_date <= date '{{ var("analysis_end") }}'
    group by customer_unique_id
),

scored as (
    select
        *,
        -- 5 = bought most recently / spent most (customer id breaks ties so results are repeatable)
        ntile(5) over (order by recency_days desc, customer_unique_id) as r_score,
        ntile(5) over (order by monetary, customer_unique_id) as m_score,
        -- about 97% of customers bought once, so quintiles of frequency make no sense:
        -- fixed buckets are clearer
        case when frequency >= 3 then 5 when frequency = 2 then 4 else 1 end as f_score
    from base
)

select
    *,
    r_score::varchar || f_score::varchar || m_score::varchar as rfm_code,
    case
        when f_score >= 4 and r_score >= 4 then 'Champions'
        when f_score >= 4 then 'Loyal, slipping away'
        when r_score >= 4 and m_score >= 4 then 'New big spenders'
        when r_score >= 4 then 'Recent first-timers'
        when m_score >= 4 then 'Big spenders at risk'
        when r_score <= 2 then 'Hibernating'
        else 'Needs attention'
    end as segment
from scored
