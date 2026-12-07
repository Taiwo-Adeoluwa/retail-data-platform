# Retail Data Warehouse — Star Schema Design

## 1. Overview

The warehouse uses a dimensional data model to support sales, product, customer, payment, and time-based analysis.

The warehouse contains two fact tables:

- `fact_order_items` — records individual product lines within customer orders.
- `fact_payments` — records payment transactions associated with customer orders.

The supporting dimension tables are:

- `dim_customers`
- `dim_products`
- `dim_dates`
- `dim_addresses`

The two fact tables serve different analytical purposes and are kept separate to prevent double-counting sales and payment amounts.

## 2. Fact Tables

### 2.1 fact_order_items

**Grain:** One row represents one individual product line (order item) within a customer order.

For example, if an order contains three different product lines, it produces three rows in `fact_order_items`.

**Unique identifier:** `order_item_id`

#### Measures

- `quantity`
- `unit_price`
- `discount_pct`
- `gross_revenue`
- `discount_amount`
- `net_revenue`
- `unit_cost`
- `total_cost`
- `gross_profit`

#### Foreign keys

- `customer_key`
- `product_key`
- `date_key`
- `address_key`

#### Additional identifier

- `order_id` — source order identifier, retained for order-level analysis.

### 2.2 fact_payments

**Grain:** One row represents one individual payment transaction associated with a customer order.

An order may have multiple payment transactions, so each transaction is stored as a separate row.

**Unique identifier:** `payment_id`

#### Measures

- `amount`

#### Attributes

- `order_id`
- `payment_method`
- `payment_status`
- `transaction_ref`
- `paid_at`
- `created_at`
- `updated_at`

#### Incremental loading

`fact_payments` is configured as an incremental dbt model.

- The first run loads the available payment records.
- Subsequent runs select records whose `updated_at` timestamp is greater than or equal to the maximum timestamp already loaded.
- The `payment_id` is used as the unique key.
- The `delete+insert` incremental strategy replaces existing records when their payment information changes, avoiding duplicate payment records.

This supports payment transaction analysis and incremental data updates.

## 3. Dimension Tables

### dim_customers

Stores customer information.

- `customer_key` — MD5-based string surrogate primary key
- `customer_id` — source business key
- `first_name`
- `last_name`
- `email`
- `phone`
- `signup_date`
- `is_active`

### dim_products

Stores product and category information.

- `product_key` — MD5-based string surrogate primary key
- `product_id` — source business key
- `category_id`
- `sku`
- `product_name`
- `category_name`
- `unit_price`
- `cost_price`
- `is_active`

### dim_dates

Stores calendar attributes for time-based analysis.

- `date_key` — integer surrogate primary key in YYYYMMDD format
- `full_date`
- `day`
- `month`
- `month_name`
- `quarter`
- `year`
- `day_of_week`

### dim_addresses

Stores customer shipping address information.

- `address_key` — MD5-based string surrogate primary key
- `address_id` — source business key
- `customer_id`
- `address_type`
- `address_line`
- `city`
- `state`
- `country`
- `postal_code`
- `is_default`

## 4. Warehouse Entity Relationship Diagram

```mermaid
erDiagram
    DIM_CUSTOMERS ||--o{ FACT_ORDER_ITEMS : "customer_key"
    DIM_PRODUCTS ||--o{ FACT_ORDER_ITEMS : "product_key"
    DIM_DATES ||--o{ FACT_ORDER_ITEMS : "date_key"
    DIM_ADDRESSES ||--o{ FACT_ORDER_ITEMS : "address_key"

    ORDERS ||--o{ FACT_PAYMENTS : "order_id"

    DIM_CUSTOMERS {
        string customer_key PK
        bigint customer_id
        string first_name
        string last_name
        string email
        string phone
        boolean is_active
    }

    DIM_PRODUCTS {
        string product_key PK
        bigint product_id
        int category_id
        string sku
        string product_name
        string category_name
    }

    DIM_DATES {
        int date_key PK
        date full_date
        int day
        int month
        string month_name
        int quarter
        int year
        int day_of_week
    }

    DIM_ADDRESSES {
        string address_key PK
        bigint address_id
        bigint customer_id
        string address_type
        string city
        string state
        string country
    }

    ORDERS {
        bigint order_id PK
    }

    FACT_ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id
        string customer_key FK
        string product_key FK
        int date_key FK
        string address_key FK
        int quantity
        numeric unit_price
        numeric discount_pct
        numeric gross_revenue
        numeric discount_amount
        numeric net_revenue
        numeric unit_cost
        numeric total_cost
        numeric gross_profit
    }

    FACT_PAYMENTS {
        bigint payment_id PK
        bigint order_id FK
        string payment_method
        string payment_status
        numeric amount
        string transaction_ref
        timestamp paid_at
        timestamp created_at
        timestamp updated_at
    }
```

**Diagram note:** `ORDERS` represents the source order entity referenced by `fact_payments.order_id`. It is not an additional warehouse dimension or materialized warehouse table in the current implementation.

## 5. Design Decisions

1. **Surrogate keys:** Customer, product, and address dimensions use MD5-generated string surrogate keys. The date dimension uses an integer YYYYMMDD key.
2. **Fact table grain:** Each row in `fact_order_items` represents one order item, allowing detailed product-level sales analysis.
3. **Separate fact tables:** Sales and payment transactions are stored separately because their grains differ. This prevents payment amounts from being duplicated across order-item rows.
4. **Date dimension:** A dedicated date dimension supports monthly, quarterly, yearly, and other calendar-based reporting.
5. **Address dimension:** Shipping addresses are represented separately to support geographical sales analysis.
6. **Category attributes:** Category information is included in `dim_products` to simplify product and category reporting.
7. **Source preservation:** The source database remains read-only. All transformations and warehouse tables are created in the warehouse.
8. **Missing dimension records:** Left joins are used in the order-item fact model so that missing dimension matches do not automatically remove order items.
9. **Incremental payment processing:** `fact_payments` uses `payment_id` as its unique key and `updated_at` to identify new or changed payment records.

## 6. Revenue Calculation

The `fact_order_items` table calculates:

- Gross revenue = quantity × unit price
- Discount amount = gross revenue × discount rate
- Net revenue = gross revenue − discount amount
- Total cost = quantity × unit cost
- Gross profit = net revenue − total cost

The discount percentage is normalized to a decimal fraction before calculation if the source stores it as a percentage from 0 to 100.

Payment amounts are stored separately in `fact_payments.amount` and should not be added to order-item revenue when calculating sales.

## 7. Implementation Notes

- The source business identifiers are preserved alongside warehouse surrogate keys where applicable.
- Dimension keys are generated deterministically using MD5.
- `fact_order_items` joins to the customer, product, date, and shipping address dimensions.
- The fact table uses `order_item_id` as its unique row identifier.
- `fact_payments` uses `payment_id` as its unique row identifier.
- `fact_payments` is incrementally loaded using the `updated_at` column and the `delete+insert` strategy.
- Payment analysis can be performed independently using payment method, payment status, transaction amount, and payment timestamps.
