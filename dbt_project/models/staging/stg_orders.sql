SELECT *
FROM {{ source('retail_raw', 'orders') }}