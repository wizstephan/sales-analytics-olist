select
    product_id,
    category,
    category_name_pt,
    photos_qty,
    weight_g,
    volume_cm3
from {{ ref('stg_products') }}
