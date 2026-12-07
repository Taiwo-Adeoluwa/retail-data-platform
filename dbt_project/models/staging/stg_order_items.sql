SELECT *
FROM {{ source('retail_raw', 'order_items') }}