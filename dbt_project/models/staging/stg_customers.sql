SELECT *
FROM {{ source('retail_raw', 'customers') }}