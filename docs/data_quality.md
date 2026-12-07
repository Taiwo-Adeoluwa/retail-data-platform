# Data Quality Report — Online Retail Data Platform

## 1. Overview

This report documents the data quality checks and ETL validation performed on the Online Retail Data Platform.

The project uses a PostgreSQL source database hosted on Supabase and a separate PostgreSQL data warehouse. Python handles data extraction and loading, while dbt performs data cleaning, transformation, and testing.

The source database is a personal Supabase PostgreSQL project populated with generated sample retail data for this capstone project.

All monetary values are represented in Nigerian Naira (NGN).

## 2. Source Data and Record Counts

Seven source tables were extracted from the `shop` schema and loaded into the warehouse `staging` schema.

| Source table | Source records | Warehouse records |
|---|---:|---:|
| categories | 5 | 5 |
| customers | 10 | 10 |
| addresses | 10 | 10 |
| products | 15 | 15 |
| orders | 15 | 15 |
| order_items | 15 | 15 |
| payments | 15 | 15 |
| **Total** | **85** | **85** |

The source and warehouse record counts match for all seven tables.

The warehouse counts were checked again after a second ETL execution. All seven tables retained their expected record counts, confirming that repeated loading did not create duplicate records.

## 3. Data Cleaning and Transformation

The dbt staging models apply the following cleaning operations:

- Removed leading and trailing whitespace from relevant text fields.
- Converted empty category names and descriptions to NULL.
- Standardized customer email addresses to lowercase.
- Standardized order statuses to lowercase.
- Standardized payment methods and payment statuses to lowercase.
- Trimmed product SKUs, product names, customer names, and address fields.
- Selected explicit source columns to maintain consistent model structures.

The analytics models also create surrogate keys for dimensions and calculate order-item revenue, discounts, costs, and profit.

## 4. dbt Data Quality Testing

The dbt project contains 52 data tests.

The most recent full dbt test execution completed successfully:

| Test result | Count |
|---|---:|
| Passed | 52 |
| Warnings | 0 |
| Failed | 0 |
| Skipped | 0 |
| **Total** | **52** |

The tests cover:

- `not_null` checks for required identifiers and attributes.
- `unique` checks for primary and surrogate keys.
- `relationships` checks for referential integrity between related models.
- `accepted_values` checks for supported order statuses, payment methods, and payment statuses.

## 5. ETL Validation

### 5.1 Initial Execution

The first ETL execution successfully processed all seven source tables.

| Source table | Records extracted | Records loaded | Status |
|---|---:|---:|---|
| categories | 5 | 5 | Success |
| customers | 10 | 10 | Success |
| addresses | 10 | 10 | Success |
| products | 15 | 15 | Success |
| orders | 15 | 15 | Success |
| order_items | 15 | 15 | Success |
| payments | 15 | 15 | Success |
| **Total** | **85** | **85** | **Success** |

All seven execution records were successfully written to `staging.etl_run_log`.

### 5.2 Subsequent Execution

The pipeline was executed a second time to validate repeated loading and incremental extraction.

| Source table | Records extracted | Records loaded | Loading approach |
|---|---:|---:|---|
| categories | 5 | 5 | Full refresh |
| customers | 10 | 10 | Incremental |
| addresses | 10 | 10 | Incremental |
| products | 15 | 15 | Full refresh |
| orders | 15 | 15 | Incremental |
| order_items | 15 | 15 | Incremental |
| payments | 2 | 2 | Incremental |
| **Total** | **74** | **74** | |

All seven execution records reported `success`, with no error messages.

The incremental tables use the `updated_at` timestamp and the last successfully processed watermark stored in `staging.etl_watermarks`.

Records with timestamps greater than or equal to the saved watermark are re-extracted. This approach handles records that share the same timestamp and reduces the risk of missing updates.

In this sample dataset, several tables have identical `updated_at` timestamps across their records. Consequently, those records were re-extracted during the second execution. This is expected behaviour for the current watermark strategy.

### 5.3 Duplicate Prevention

The warehouse was checked after the second execution.

| Warehouse table | Expected records | Actual records |
|---|---:|---:|
| categories | 5 | 5 |
| customers | 10 | 10 |
| addresses | 10 | 10 |
| products | 15 | 15 |
| orders | 15 | 15 |
| order_items | 15 | 15 |
| payments | 15 | 15 |
| **Total** | **85** | **85** |

The warehouse retained exactly 85 records after both executions.

This confirms that the primary-key-based upsert operation prevented duplicate records during repeated loads.

### 5.4 ETL Monitoring and Error Handling

The pipeline maintains two warehouse metadata tables:

- `staging.etl_watermarks` stores the latest successfully processed timestamp for incremental extraction.
- `staging.etl_run_log` records each table execution, its status, extracted and loaded record counts, timestamps, and any error message.

The pipeline also implements:

- Up to three attempts for retryable database connection errors.
- Two-second and four-second delays between retry attempts.
- Transactional loading operations.
- Atomic updates to the watermark and successful run status.
- Database connection cleanup after execution.

Both observed ETL executions completed successfully without requiring retries.

### 5.5 Source Database Access

The source connection was verified successfully.

The extraction account operates in read-only mode, ensuring that the pipeline retrieves data without modifying the source database.

## 6. Known Data Limitations

The current dataset is intentionally small and generated for demonstration purposes.

Known limitations include:

1. Only 10 customers, 15 products, 15 orders, and 15 order items are available.
2. Each order currently contains one order-item record.
3. All order items currently have zero discount.
4. The dataset covers selected months in 2024 and 2025 rather than a continuous period.
5. Several records share identical `updated_at` timestamps, so the incremental extraction process may reprocess multiple records at the same watermark.
6. The small dataset is not representative of the volume or complexity of a production retail environment.
7. Payment success rates and customer purchasing patterns should not be treated as statistically representative business performance.

These limitations should be considered when interpreting analytical results.

## 7. Conclusion

The data quality and ETL validation exercises confirm that all 85 source records were successfully loaded into the warehouse staging tables.

Two successful ETL executions were recorded. The second execution extracted and loaded 74 records while the warehouse retained exactly 85 records, demonstrating that repeated loads did not introduce duplicates.

The ETL pipeline supports full refresh loading, incremental extraction, watermark tracking, retry handling, and execution logging.

The dbt test suite passed all 52 tests in its latest full execution, with no warnings or failures.

The staging transformations provide consistent text formatting, while the analytics models support reporting on revenue, products, customers, and payments.

Further validation with a larger and more varied dataset would be necessary before using this platform for production business reporting.