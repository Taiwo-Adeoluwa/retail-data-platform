SELECT *
FROM {{ source('retail_raw', 'addresses') }}