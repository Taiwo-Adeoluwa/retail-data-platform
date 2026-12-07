SELECT
    MD5('product:' || p.product_id::text) AS product_key,
    p.product_id,
    p.category_id,
    NULLIF(TRIM(c.category_name), '') AS category_name,
    p.sku,
    p.product_name,
    p.unit_price,
    p.cost_price,
    p.is_active,
    p.created_at,
    p.updated_at
FROM {{ ref('stg_products') }} AS p
LEFT JOIN {{ ref('stg_categories') }} AS c
    ON p.category_id = c.category_id