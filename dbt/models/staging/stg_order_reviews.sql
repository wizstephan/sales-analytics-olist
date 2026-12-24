-- A few orders have more than one review. Keep the most recently answered one per order.
with ranked as (
    select
        *,
        row_number() over (
            partition by order_id
            order by review_answer_timestamp desc, review_creation_date desc, review_id
        ) as rn
    from {{ source('raw', 'order_reviews') }}
)
select
    review_id,
    order_id,
    review_score,
    review_comment_message is not null as has_comment,
    review_creation_date as review_created_at,
    review_answer_timestamp as review_answered_at
from ranked
where rn = 1
