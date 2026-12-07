SELECT *
FROM {{ source('retail_raw', 'categories') }}