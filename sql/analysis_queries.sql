
-- ============================================================
-- RETAIL DATA WAREHOUSE: BUSINESS ANALYSIS QUERIES
-- ============================================================

-- 1. MONTHLY REVENUE VS PREVIOUS MONTH
-- Calculates monthly net revenue and compares it with
-- the previous month's revenue.

WITH monthly_revenue AS (
    SELECT
        d.year,
        d.month,
        d.month_name,
        SUM(f.net_revenue) AS revenue
    FROM analytics.fact_order_items f
    JOIN analytics.dim_dates d
        ON f.date_key = d.date_key
    GROUP BY
        d.year,
        d.month,
        d.month_name
),
revenue_comparison AS (
    SELECT
        year,
        month,
        month_name,
        revenue,
        LAG(revenue) OVER (
            ORDER BY year, month
        ) AS previous_month_revenue
    FROM monthly_revenue
)
SELECT
    year,
    month,
    month_name,
    revenue,
    previous_month_revenue,
    revenue - previous_month_revenue AS revenue_change,
    ROUND(
        100.0 * (revenue - previous_month_revenue)
        / NULLIF(previous_month_revenue, 0),
        2
    ) AS percentage_change
FROM revenue_comparison
ORDER BY year, month;


-- ============================================================
-- 2. TOP 5 PRODUCTS BY REVENUE PER CATEGORY
-- Ranks products within each category using net revenue.

WITH product_revenue AS (
    SELECT
        p.category_name,
        p.product_id,
        p.product_name,
        SUM(f.net_revenue) AS total_revenue
    FROM analytics.fact_order_items f
    JOIN analytics.dim_products p
        ON f.product_key = p.product_key
    GROUP BY
        p.category_name,
        p.product_id,
        p.product_name
),
ranked_products AS (
    SELECT
        category_name,
        product_id,
        product_name,
        total_revenue,
        ROW_NUMBER() OVER (
            PARTITION BY category_name
            ORDER BY total_revenue DESC, product_id
        ) AS product_rank
    FROM product_revenue
)
SELECT
    category_name,
    product_id,
    product_name,
    total_revenue,
    product_rank
FROM ranked_products
WHERE product_rank <= 5
ORDER BY category_name, product_rank;


-- ============================================================
-- 3. CUSTOMER LIFETIME VALUE AND CUSTOMER TIERS
-- Calculates each customer's total net revenue and assigns
-- a tier using the customer_tiers seed.

WITH customer_revenue AS (
    SELECT
        c.customer_key,
        c.customer_id,
        c.first_name,
        c.last_name,
        c.email,
        COALESCE(SUM(f.net_revenue), 0) AS lifetime_value
    FROM analytics.dim_customers c
    LEFT JOIN analytics.fact_order_items f
        ON c.customer_key = f.customer_key
    GROUP BY
        c.customer_key,
        c.customer_id,
        c.first_name,
        c.last_name,
        c.email
)
SELECT
    cr.customer_id,
    cr.first_name,
    cr.last_name,
    cr.email,
    cr.lifetime_value,
    COALESCE(t.tier, 'Unclassified') AS customer_tier
FROM customer_revenue cr
LEFT JOIN LATERAL (
    SELECT
        tier
    FROM staging.customer_tiers
    WHERE min_lifetime_value <= cr.lifetime_value
    ORDER BY min_lifetime_value DESC
    LIMIT 1
) t ON TRUE
ORDER BY cr.lifetime_value DESC;


-- ============================================================
-- 4. PAYMENT SUCCESS RATE BY PAYMENT METHOD
-- Calculates the number of payments, successful payments,
-- total payment amount, and success rate per method.
--
-- The success-status values below should be checked against
-- the actual source data before finalizing the analysis.

SELECT
    payment_method,
    COUNT(*) AS total_payments,
    COUNT(*) FILTER (
        WHERE LOWER(payment_status) IN (
            'success',
            'successful',
            'completed',
            'paid'
        )
    ) AS successful_payments,
    SUM(amount) AS total_payment_amount,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE LOWER(payment_status) IN (
                'success',
                'successful',
                'completed',
                'paid'
            )
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS success_rate_percentage
FROM analytics.fact_payments
GROUP BY payment_method
ORDER BY success_rate_percentage DESC;


-- ============================================================
-- 5. NEW VS RETURNING CUSTOMERS MONTHLY
-- A new customer is someone whose first recorded order
-- occurred in that month.
-- A returning customer ordered previously and also ordered
-- during the current month.

WITH customer_first_order AS (
    SELECT
        customer_key,
        MIN(date_key) AS first_order_date_key
    FROM analytics.fact_order_items
    GROUP BY customer_key
),
monthly_customer_activity AS (
    SELECT DISTINCT
        f.customer_key,
        d.year,
        d.month,
        f.date_key
    FROM analytics.fact_order_items f
    JOIN analytics.dim_dates d
        ON f.date_key = d.date_key
),
customer_months AS (
    SELECT DISTINCT
        customer_key,
        year,
        month
    FROM monthly_customer_activity
),
classified_customers AS (
    SELECT
        cm.year,
        cm.month,
        cm.customer_key,
        CASE
            WHEN first_date.year = cm.year
             AND first_date.month = cm.month
            THEN 'New'
            ELSE 'Returning'
        END AS customer_type
    FROM customer_months cm
    JOIN customer_first_order cfo
        ON cm.customer_key = cfo.customer_key
    JOIN analytics.dim_dates first_date
        ON cfo.first_order_date_key = first_date.date_key
)
SELECT
    year,
    month,
    COUNT(DISTINCT customer_key) AS total_customers,
    COUNT(DISTINCT customer_key) FILTER (
        WHERE customer_type = 'New'
    ) AS new_customers,
    COUNT(DISTINCT customer_key) FILTER (
        WHERE customer_type = 'Returning'
    ) AS returning_customers
FROM classified_customers
GROUP BY year, month
ORDER BY year, month;
