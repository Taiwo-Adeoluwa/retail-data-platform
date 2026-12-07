WITH order_item_details AS (
    SELECT
        oi.order_item_id,
        oi.order_id,
        o.customer_id,
        o.shipping_address_id,
        o.order_date,
        oi.product_id,
        oi.quantity,
        oi.unit_price,
        oi.discount_pct,
        p.cost_price
    FROM {{ ref('stg_order_items') }} AS oi
    INNER JOIN {{ ref('stg_orders') }} AS o
        ON oi.order_id = o.order_id
    LEFT JOIN {{ ref('stg_products') }} AS p
        ON oi.product_id = p.product_id
),

calculations AS (
    SELECT
        *,
        CASE
            WHEN discount_pct > 1 THEN discount_pct / 100.0
            ELSE COALESCE(discount_pct, 0)
        END AS discount_rate
    FROM order_item_details
)

SELECT
    d.order_item_id,
    d.order_id,

    dc.customer_key,
    dp.product_key,
    dd.date_key,
    da.address_key,

    d.quantity,
    d.unit_price,
    d.discount_pct,

    d.quantity * d.unit_price AS gross_revenue,

    d.quantity * d.unit_price * d.discount_rate
        AS discount_amount,

    d.quantity * d.unit_price
        * (1 - d.discount_rate) AS net_revenue,

    d.cost_price AS unit_cost,

    d.quantity * d.cost_price AS total_cost,

    (d.quantity * d.unit_price * (1 - d.discount_rate))
        - (d.quantity * d.cost_price) AS gross_profit

FROM calculations AS d

LEFT JOIN {{ ref('dim_customers') }} AS dc
    ON d.customer_id = dc.customer_id

LEFT JOIN {{ ref('dim_products') }} AS dp
    ON d.product_id = dp.product_id

LEFT JOIN {{ ref('dim_dates') }} AS dd
    ON d.order_date::date = dd.full_date

LEFT JOIN {{ ref('dim_addresses') }} AS da
    ON d.shipping_address_id = da.address_id