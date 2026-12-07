# Online Retail Data Platform

## 1. Project Overview

This project implements an end-to-end data engineering platform for an online retail business.

The platform extracts data from a PostgreSQL source database, loads it into a separate PostgreSQL data warehouse, transforms the raw data using dbt, and prepares analytics-ready datasets for business reporting.

The project demonstrates data extraction, incremental loading, data transformation, data quality testing, dimensional modelling, and SQL-based business analysis.

**Dataset note:** The source database is a personal Supabase PostgreSQL project populated with generated sample retail data for this capstone project.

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

The source database contains seven tables:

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

| Table | Records |
|---|---:|
| categories | 5 |
| customers | 10 |
| addresses | 10 |
| products | 15 |
| orders | 15 |
| order_items | 15 |
| payments | 15 |
| **Total** | **85** |

## 5. Python ETL Pipeline

The Python ETL pipeline extracts data from the Supabase PostgreSQL source and loads it into the warehouse.

### Implementation Features

- PostgreSQL database connectivity using SQLAlchemy.
- Read-only access to the source database.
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

### Incremental Loading

The pipeline uses two loading approaches:

**Full refresh**

The `categories` and `products` tables are fully extracted and upserted on each execution.

**Incremental loading**

The remaining five tables use the last successfully processed `updated_at` timestamp stored in `staging.etl_watermarks`.

Records with timestamps greater than or equal to the saved watermark are extracted. Using `>=` ensures that records sharing the same timestamp are not missed.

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

The pipeline was executed twice successfully.

**First execution:**

- All seven source tables were extracted and loaded.
- 85 records were extracted.
- 85 records were loaded.
- All seven execution records reported success.

**Second execution:**

- All seven tables completed successfully.
- The pipeline used incremental extraction for five tables.
- 72 records were extracted and loaded across the seven tables.
- Existing records were updated or ignored through primary-key-based upsert operations where appropriate.

The warehouse was checked after the second execution and still contained exactly 85 records, confirming that repeated execution did not create duplicates.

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

The latest full dbt test execution completed with:

| Result | Count |
|---|---:|
| Passed | 52 |
| Failed | 0 |
| Warnings | 0 |

The tests include:

- `not_null`
- `unique`
- `relationships`
- `accepted_values`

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

- `docs/warehouse_erd.md` — Warehouse entity relationship design.
- `docs/dbt_lineage.png` — dbt model lineage screenshot.
- `docs/data_quality.md` — Data quality checks and findings.

## 10. Project Structure

```text
retail-data-platform/
│
├── dbt_project/
│   ├── models/
│   │   ├── staging/
│   │   └── marts/
│   ├── seeds/
│   ├── macros/
│   ├── tests/
│   └── dbt_project.yml
│
├── docs/
│   ├── warehouse_erd.md
│   ├── dbt_lineage.png
│   └── data_quality.md
│
├── logs/
│
├── sql/
│   ├── warehouse_ddl.sql
│   └── analysis_queries.sql
│
├── src/
│   ├── config.py
│   ├── db.py
│   ├── extract.py
│   ├── load.py
│   ├── logger.py
│   └── main.py
│
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## 11. Running the Project

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file using `.env.example` as a guide.

Provide the source PostgreSQL and warehouse PostgreSQL connection settings privately in `.env`.

Never commit `.env` or database passwords to GitHub.

### Run the Python ETL pipeline

From the project root, run:

```powershell
python -m dotenv run -- .\.venv\Scripts\python.exe -m src.main
```

This command loads the environment variables from `.env` and runs the pipeline using the project's virtual environment.

### Run dbt transformations

```powershell
python -m dotenv run -- dbt run --project-dir dbt_project
```

### Run dbt tests

```powershell
python -m dotenv run -- dbt test --project-dir dbt_project
```

### Generate dbt documentation

```powershell
python -m dotenv run -- dbt docs generate --project-dir dbt_project
```

## 12. Known Limitations

The current dataset is small and generated for demonstration purposes.

- The dataset contains 85 records across seven source tables.
- Each order currently contains one order item.
- All order items currently have zero discounts.
- The dataset covers selected months in 2024 and 2025.
- Some tables contain records with identical `updated_at` timestamps, resulting in those records being re-extracted when the incremental watermark matches their timestamp.
- The results are not statistically representative of a production retail business.

The data quality findings and limitations are documented in `docs/data_quality.md`.

## 13. Current Project Status

The following project components have been implemented and validated:

- [x] PostgreSQL source database setup.
- [x] PostgreSQL warehouse setup.
- [x] Python extraction and loading pipeline.
- [x] Seven source tables loaded into staging.
- [x] Full refresh loading for reference tables.
- [x] Incremental ETL processing using watermarks.
- [x] Transactional primary-key-based upsert operations.
- [x] Retry handling for transient database errors.
- [x] ETL run tracking and execution logging.
- [x] Successful initial and subsequent ETL executions.
- [x] Warehouse record-count validation after repeated execution.
- [x] dbt staging models.
- [x] Analytics dimension and fact models.
- [x] Customer tier seed.
- [x] dbt data quality tests.
- [x] Warehouse ERD documentation.
- [x] dbt lineage documentation.
- [x] Data quality report.
- [x] Five SQL business analysis queries.

Remaining work includes final documentation review, Git commit history review, and final repository preparation.
