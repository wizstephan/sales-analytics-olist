-- Calendar table: one row per day. Power BI needs this for time intelligence (YoY, MTD...).
with days as (
    select cast(d as date) as date_day
    from generate_series(date '2016-09-01', date '2018-12-31', interval 1 day) t(d)
)
select
    date_day,
    year(date_day) as year,
    quarter(date_day) as quarter,
    month(date_day) as month,
    strftime(date_day, '%Y-%m') as year_month,
    strftime(date_day, '%b') as month_name,
    dayofweek(date_day) as day_of_week,          -- 0 = Sunday
    strftime(date_day, '%a') as day_name,
    dayofweek(date_day) in (0, 6) as is_weekend,
    date_trunc('month', date_day)::date as month_start,
    date_day between date '{{ var("analysis_start") }}' and date '{{ var("analysis_end") }}' as in_analysis_window
from days
