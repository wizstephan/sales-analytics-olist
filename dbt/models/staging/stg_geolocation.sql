-- Already reduced to one row per zip code prefix in Python.
select
    geolocation_zip_code_prefix as zip_code_prefix,
    geolocation_lat as latitude,
    geolocation_lng as longitude,
    geolocation_city as city,
    geolocation_state as state
from {{ source('raw', 'geolocation') }}
