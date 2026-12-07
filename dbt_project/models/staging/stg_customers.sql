SELECT
    customer_id,
    NULLIF(TRIM(first_name), '') AS first_name,
    NULLIF(TRIM(last_name), '') AS last_name,
    LOWER(NULLIF(TRIM(email), '')) AS email,
    NULLIF(TRIM(phone), '') AS phone,
    signup_date,
    is_active,
    created_at,
    updated_at
FROM {{ source('retail_raw', 'customers') }}