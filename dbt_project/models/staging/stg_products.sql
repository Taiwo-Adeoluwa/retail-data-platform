SELECT *
FROM {{ source('retail_raw', 'products') }}