SELECT
    MD5('address:' || address_id::text) AS address_key,
    address_id,
    customer_id,
    address_type,
    address_line,
    city,
    state,
    country,
    postal_code,
    is_default,
    created_at,
    updated_at
FROM {{ ref('stg_addresses') }}