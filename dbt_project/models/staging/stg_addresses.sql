SELECT
    address_id,
    customer_id,
    NULLIF(TRIM(address_type), '') AS address_type,
    NULLIF(TRIM(address_line), '') AS address_line,
    NULLIF(TRIM(city), '') AS city,
    NULLIF(TRIM(state), '') AS state,
    NULLIF(TRIM(country), '') AS country,
    NULLIF(TRIM(postal_code), '') AS postal_code,
    is_default,
    created_at,
    updated_at
FROM {{ source('retail_raw', 'addresses') }}