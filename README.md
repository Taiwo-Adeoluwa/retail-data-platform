# Online Retail Data Platform

## 1. Project Overview

This project implements an end-to-end data engineering platform for an online retail business.

The platform extracts data from an official Supabase-hosted PostgreSQL source database, loads it into a separate PostgreSQL data warehouse, transforms the raw data using dbt, and prepares analytics-ready datasets for business reporting.

The project demonstrates data extraction, incremental loading, data transformation, data quality testing, dimensional modelling, and SQL-based business analysis.

**Dataset:** The project uses the official capstone retail source database hosted on Supabase. The source contains seven retail tables in the `shop` schema.

All monetary values are represented in Nigerian Naira (NGN).

## 2. Technology Stack

- **Python:** Data extraction and loading.
- **PostgreSQL:** Source database and data warehouse.
- **Supabase:** Hosted PostgreSQL source database.
- **SQLAlchemy:** Database connectivity and database operations.
- **Pandas:** Data extraction and processing.
- **dbt Core:** Data transformation, modelling, and testing.
- **Git:** Version control.

## 3. Project Architecture

The platform follows a layered data architecture:

```text
Supabase PostgreSQL Source
          |
          v
     Python ETL Pipeline
          |
          v
PostgreSQL Data Warehouse
          |
          v
      Staging Schema
          |
          v
       dbt Models
          |
          v
     Analytics Schema
          |
          v
    SQL Business Analysis
```

### Data Layers

**Source Layer**

The source database contains seven retail tables in the `shop` schema.

**Staging Layer**

The Python pipeline extracts source records and loads them into the warehouse `staging` schema.

**Transformation Layer**

dbt creates cleaned staging models and analytics models.

**Analytics Layer**

The `analytics` schema contains dimension and fact tables designed for business reporting.

## 4. Source Data

The official source database contains seven tables:

| Table | Description |
|---|---|
| categories | Product categories |
| customers | Customer information |
| addresses | Customer addresses |
| products | Product details and prices |
| orders | Customer orders |
| order_items | Individual order line items |
| payments | Payment transactions |

### Source Record Counts

The following counts were verified directly against the official source database.

| Table | Records |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |
| **Total** | **7,565** |

## 5. Python ETL Pipeline

The Python ETL pipeline extracts data from the official Supabase PostgreSQL source and loads it into the warehouse.

### Implementation Features

- PostgreSQL database connectivity using SQLAlchemy.
- Read-only access to the official source database.
- Extraction from all seven source tables.
- Chunk-based extraction with a default chunk size of 10,000 records.
- Full refresh loading for `categories` and `products`.
- Incremental extraction for `customers`, `addresses`, `orders`, `order_items`, and `payments`.
- Watermark tracking using the `updated_at` column.
- Primary-key-based upsert operations to prevent duplicate records.
- Transactional warehouse loading.
- Retry handling for transient database connection errors.
- Persistent ETL execution logging.
- Database connection cleanup.
- Protection against future-dated incremental watermarks.

### Incremental Loading

The pipeline uses two loading approaches.

**Full refresh**

The `categories` and `products` tables are fully extracted and upserted on each execution.

**Incremental loading**

The remaining five tables use the last successfully processed `updated_at` timestamp stored in `staging.etl_watermarks`.

Records with timestamps greater than or equal to the saved watermark are extracted. Using `>=` ensures that records sharing the same timestamp are not missed.

The pipeline retrieves the current time from the source database and prevents a saved watermark from advancing beyond that time.

If a previously saved watermark is later than the source database's current time, the pipeline recovers by using the source database time as its extraction starting point.

### Retry Handling

The pipeline supports up to three attempts for retryable database connection errors.

Retry delays are two seconds and four seconds before subsequent attempts.

Non-retryable errors are logged and raised rather than repeatedly retried.

### ETL Monitoring

The warehouse maintains two ETL metadata tables:

- `staging.etl_watermarks` stores the latest successfully processed timestamp for incremental tables.
- `staging.etl_run_log` records execution status, source table, extracted records, loaded records, execution timestamps, and error messages.

Watermark updates and successful run-log updates are committed together in a database transaction.

### ETL Validation Results

The ETL pipeline was successfully executed against the official source database.

**Initial full load:**

All seven source tables were extracted and loaded.

| Source table | Records loaded |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |
| **Total** | **7,565** |

**Subsequent execution:**

- All seven tables completed successfully.
- Categories and products were fully refreshed.
- The remaining five tables used incremental extraction.
- Existing records were handled through primary-key-based upsert operations.
- Warehouse row counts were verified and remained consistent at 7,565 records.
- The future-watermark recovery logic was exercised successfully for `order_items`.

The ETL pipeline completed successfully without connection errors or retry failures during the validated execution.

## 6. Data Warehouse Design

The warehouse uses two main schemas.

### Staging Schema

Contains raw copies of the seven source tables, ETL metadata tables, and the customer tier seed.

### Analytics Schema

Contains the following dimensional models.

**Dimension Tables**

- `dim_customers`
- `dim_products`
- `dim_addresses`
- `dim_dates`

**Fact Tables**

- `fact_order_items`
- `fact_payments`

The central sales fact table is `fact_order_items`, which supports product and revenue analysis.

The payment fact table supports payment transaction analysis.

The warehouse design is documented in `docs/warehouse_erd.md`.

## 7. dbt Transformations and Testing

The dbt project contains:

- Seven staging models.
- Six analytics models.
- One customer tier seed file.
- Source declarations for seven raw tables.
- Data quality tests.

The customer tier seed is stored in:

`dbt_project/seeds/customer_tiers.csv`

### dbt Validation Results

The full dbt build completed successfully.

| Component | Result |
|---|---:|
| Staging models | 7 successful |
| Analytics models | 6 successful |
| Seed files | 1 loaded |
| Data tests | 52 passed |
| Failed tests | 0 |
| Warnings | 0 |
| Errors | 0 |
| **Total successful operations** | **66** |

The tests include:

- `not_null`
- `unique`
- `relationships`
- `accepted_values`

Accepted-value tests reflect the actual statuses and payment methods present in the official source data.

The dbt lineage documentation screenshot is available at:

`docs/dbt_lineage.png`

## 8. Business Analysis

Five SQL business analysis queries were developed and successfully executed.

They answer the following questions:

1. **Monthly Revenue Analysis:** How does monthly revenue compare with the previous month?
2. **Top Products by Category:** Which products generate the highest revenue in each category?
3. **Customer Lifetime Value:** What is the lifetime value of each customer, and which customer tier do they belong to?
4. **Payment Performance:** What are the payment success rates across different payment methods?
5. **Customer Retention:** How many new and returning customers make purchases each month?

The queries are available in:

`sql/analysis_queries.sql`

## 9. Data Quality and Documentation

Project documentation is maintained in the `docs/` directory.

- `docs/warehouse_erd.md` - Warehouse entity relationship design.
- `docs/dbt_lineage.png` - dbt model lineage screenshot.
- `docs/data_quality.md` - Data quality checks and findings.

## 10. Project Structure

```text
retail-data-platform/
|
|-- dbt_project/
|   |-- models/
|   |   |-- staging/
|   |   |-- marts/
|   |-- seeds/
|   |-- macros/
|   |-- tests/
|   |-- dbt_project.yml
|
|-- docs/
|   |-- warehouse_erd.md
|   |-- dbt_lineage.png
|   |-- data_quality.md
|
|-- logs/
|
|-- sql/
|   |-- warehouse_ddl.sql
|   |-- analysis_queries.sql
|
|-- src/
|   |-- config.py
|   |-- db.py
|   |-- extract.py
|   |-- load.py
|   |-- logger.py
|   |-- main.py
|   |-- test_source_connection.py
|   |-- test_source_counts.py
|
|-- .env.example
|-- .gitignore
|-- README.md
|-- requirements.txt
```

## 11. Running the Project

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file using `.env.example` as a guide.

Configure the following connection settings:

**PostgreSQL warehouse**

- `WAREHOUSE_HOST`
- `WAREHOUSE_PORT`
- `WAREHOUSE_DB`
- `WAREHOUSE_USER`
- `WAREHOUSE_PASSWORD`

**Official Supabase PostgreSQL source**

- `OFFICIAL_SOURCE_HOST`
- `OFFICIAL_SOURCE_PORT`
- `OFFICIAL_SOURCE_DB`
- `OFFICIAL_SOURCE_USER`
- `OFFICIAL_SOURCE_PASSWORD`

Provide the actual database connection details privately in `.env`.

Never commit `.env` or database passwords to GitHub.

### Run the Python ETL pipeline

From the project root, run:

```powershell
python -m dotenv run -- .\.venv\Scripts\python.exe -m src.main
```

This command loads the environment variables from `.env` and runs the pipeline using the project's virtual environment.

### Run the dbt build

```powershell
python -m dotenv run -- dbt build --project-dir dbt_project
```

This command executes the dbt models, loads the seed, and runs the configured data quality tests.

### Generate dbt documentation

```powershell
python -m dotenv run -- dbt docs generate --project-dir dbt_project
```

## 12. Known Limitations

- The source dataset is a finite capstone dataset and is not representative of the scale or complexity of a large production retail platform.
- Some source records share identical `updated_at` timestamps. The incremental extraction strategy uses `>=` to avoid missing records, which can result in previously processed records being extracted again.
- Some `order_items` records have timestamps later than the source database's current time. The ETL pipeline handles this by clamping watermarks to the source database time and safely reprocessing affected records through upsert operations.
- The business analysis results reflect the available source data and should not be treated as statistically representative of the wider retail industry.

Further data quality findings are documented in `docs/data_quality.md`.

## 13. Current Project Status

The following project components have been implemented and validated:

- [x] Official PostgreSQL source database connection.
- [x] PostgreSQL warehouse setup.
- [x] Seven source tables extracted and loaded.
- [x] Warehouse record-count validation: 7,565 records.
- [x] Full refresh loading for reference tables.
- [x] Incremental ETL processing using watermarks.
- [x] Future-watermark recovery logic.
- [x] Transactional primary-key-based upsert operations.
- [x] Retry handling for transient database errors.
- [x] ETL run tracking and execution logging.
- [x] Successful initial and subsequent ETL executions.
- [x] dbt staging models.
- [x] Analytics dimension and fact models.
- [x] Customer tier seed.
- [x] 52 passing dbt data quality tests.
- [x] Successful dbt build with 66 operations and zero errors or warnings.
- [x] Warehouse ERD documentation.
- [x] dbt lineage documentation.
- [x] Data quality report.
- [x] Five SQL business analysis queries.

The project has completed its core implementation and validation. Remaining work is final repository review, version control, and project submission preparation.