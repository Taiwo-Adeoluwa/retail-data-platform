{{
    config(
        materialized='incremental',
        unique_key='payment_id',
        incremental_strategy='delete+insert'
    )
}}

SELECT
    payment_id,
    order_id,
    payment_method,
    payment_status,
    amount,
    transaction_ref,
    paid_at,
    created_at,
    updated_at

FROM {{ ref('stg_payments') }}

{% if is_incremental() %}

WHERE updated_at >= (
    SELECT COALESCE(
        MAX(updated_at),
        TIMESTAMP '1900-01-01'
    )
    FROM {{ this }}
)

{% endif %}