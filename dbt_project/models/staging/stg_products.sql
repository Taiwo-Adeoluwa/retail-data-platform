SELECT
    product_id,
    category_id,
    NULLIF(TRIM(sku), '') AS sku,
    NULLIF(TRIM(product_name), '') AS product_name,
    unit_price,
    cost_price,
    is_active,
    created_at,
    updated_at
FROM {{ source('retail_raw', 'products') }}