WITH date_range AS (
    SELECT
        MIN(order_date)::date AS start_date,
        MAX(order_date)::date AS end_date
    FROM {{ ref('stg_orders') }}
),

dates AS (
    SELECT
        generate_series(
            start_date,
            end_date,
            INTERVAL '1 day'
        )::date AS full_date
    FROM date_range
    WHERE start_date IS NOT NULL
      AND end_date IS NOT NULL
)

SELECT
    TO_CHAR(full_date, 'YYYYMMDD')::INTEGER AS date_key,
    full_date,
    EXTRACT(DAY FROM full_date)::INTEGER AS day,
    EXTRACT(MONTH FROM full_date)::INTEGER AS month,
    TO_CHAR(full_date, 'Month') AS month_name,
    EXTRACT(QUARTER FROM full_date)::INTEGER AS quarter,
    EXTRACT(YEAR FROM full_date)::INTEGER AS year,
    EXTRACT(ISODOW FROM full_date)::INTEGER AS day_of_week
FROM dates