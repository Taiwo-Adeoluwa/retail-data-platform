## Capstone Project Guide: Online Retail Data Platform

### 1. Overview

You have been hired as a data engineer by **an online retail company**. The company runs its store on a PostgreSQL database (the **source system**). Analysts cannot report on this database directly because the data is messy, normalized for transactions, and changing every day.

Your job is to build a pipeline that:

1. **Extracts** data from the source database
2. **Loads** it into a separate data warehouse
3. **Transforms** it into a clean star schema with dbt

This capstone brings together everything from the course: SQL, data modeling, Python, ingestion, and dbt.

### 2. Learning objectives

By the end, you will be able to:

- Set up a professional project with Git, a virtual environment, and a scalable folder structure
- Design a star schema from a normalized OLTP database
- Build a reliable extract-and-load process, using either **Python** or **Airbyte**, with logging, error handling, and retries
- Load data **incrementally** instead of re-copying everything
- Build tested, modular dbt models

### 3. Architecture

```
Source DB (Supabase PostgreSQL, schema: shop)     <- read-only for you
        |
        |  Extract + load: Python scripts OR Airbyte (full + incremental)
        v
Warehouse: staging schema (raw copies of source tables)
        |
        |  dbt (staging -> marts)
        v
Warehouse: analytics schema (star schema: facts and dimensions)
        |
        v
SQL analysis (5 business questions)
```

> **Rule:** You only ever **read** from the source database. All writes go to your own warehouse.

### 4. The source database

The source is a PostgreSQL database hosted on Supabase, in the `shop` schema. This is the **source ERD**, which describes the transactional (OLTP) system you will read from. Your own **warehouse ERD** (the star schema) is something you design in Part B.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ADDRESSES : "has"
    CUSTOMERS ||--o{ ORDERS : "places"
    ADDRESSES ||--o{ ORDERS : "ships to"
    CATEGORIES ||--o{ PRODUCTS : "classifies"
    ORDERS ||--|{ ORDER_ITEMS : "contains"
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"
    ORDERS ||--o{ PAYMENTS : "paid by"

    CATEGORIES {
        int category_id PK
        text category_name UK
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    CUSTOMERS {
        bigint customer_id PK
        text first_name
        text last_name
        text email
        text phone
        date signup_date
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    ADDRESSES {
        bigint address_id PK
        bigint customer_id FK
        text address_type
        text address_line
        text city
        text state
        text country
        text postal_code
        boolean is_default
        timestamptz created_at
        timestamptz updated_at
    }

    PRODUCTS {
        bigint product_id PK
        int category_id FK
        text sku UK
        text product_name
        numeric unit_price
        numeric cost_price
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    ORDERS {
        bigint order_id PK
        bigint customer_id FK
        bigint shipping_address_id FK
        timestamptz order_date
        text status
        numeric total_amount
        timestamptz created_at
        timestamptz updated_at
    }

    ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id FK
        bigint product_id FK
        int quantity
        numeric unit_price
        numeric discount_pct
        timestamptz created_at
        timestamptz updated_at
    }

    PAYMENTS {
        bigint payment_id PK
        bigint order_id FK
        text payment_method
        text payment_status
        numeric amount
        text transaction_ref
        timestamptz paid_at
        timestamptz created_at
        timestamptz updated_at
    }
```

| Table | What it holds |
|---|---|
| `categories` | Product categories |
| `customers` | Registered customers |
| `addresses` | Billing and shipping addresses |
| `products` | Product catalogue with price and cost |
| `orders` | Order headers (status, total, date) |
| `order_items` | Line items per order (**the largest table**) |
| `payments` | Payment attempts per order |

**Important facts about this data:**

- Every table has `created_at` and `updated_at`. Use `updated_at` to detect new and changed rows.
- The data **changes over time**. New orders arrive and existing orders change status.
- The data is **not clean**. Expect problems such as missing values, duplicates, inconsistent text, and invalid numbers. Finding and handling them is part of the project.
- Some attributes change over time (for example a customer's city or a product's price). Think about how your model should handle history.

### 5. Getting started

#### 5.1 Connection details

Your instructor will give you:

| Item | Value |
|---|---|
| Host | `<provided by instructor>` |
| Port | `<provided by instructor>` |
| Database | `postgres` |
| User | `learner_ro.<project-ref>` |
| Password | `<provided by instructor>` |

Use the **session pooler** connection details. Do not use the admin account.

#### 5.2 Never commit credentials

Store credentials in a `.env` file and load them in Python.

```
# .env  (never commit this file)
SOURCE_DB_HOST=
SOURCE_DB_PORT=
SOURCE_DB_NAME=
SOURCE_DB_USER=
SOURCE_DB_PASSWORD=

WAREHOUSE_DB_HOST=localhost
WAREHOUSE_DB_PORT=5432
WAREHOUSE_DB_NAME=retail_dw
WAREHOUSE_DB_USER=
WAREHOUSE_DB_PASSWORD=
```

Add `.env` to `.gitignore`, and commit a `.env.example` with empty values instead.

#### 5.3 Set up the project

```bash
git clone <your-repo-url>
cd retail-data-platform
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then fill in your values
```

Suggested packages: `dbt-postgres` (everyone), plus `pandas`, `sqlalchemy`, `psycopg2-binary`, and `python-dotenv` if you extract with Python.

If you extract with **Airbyte**, use the **Airbyte cloud** option.

#### 5.4 Test your connection first

Before building anything, confirm you can run `select count(*) from shop.customers;` from Python.

### 6. Suggested folder structure

```
retail-data-platform/
├── README.md
├── .env.example
├── .gitignore
├── requirements.txt
├── docs/
│   ├── warehouse_erd.md
│   └── architecture.png
├── sql/
│   ├── warehouse_ddl.sql        # staging + production tables
│   └── analysis_queries.sql     # 5 business questions
├── src/
│   ├── config.py                # loads environment variables
│   ├── db.py                    # connection helpers
│   ├── extract.py               # read from source
│   ├── load.py                  # write to staging
│   ├── logger.py
│   └── main.py
├── dbt_project/
│   ├── dbt_project.yml
│   ├── models/
│   │   ├── staging/
│   │   └── marts/
│   ├── seeds/
│   └── tests/
├── airbyte/                     # Airbyte option only: connection settings, screenshots
├── logs/                        # git-ignored
└── tests/
```

If you use **Airbyte**, `src/` can stay small or be removed, and `airbyte/` holds your documented configuration. If you use **Python**, you can delete `airbyte/`.

### 7. Requirements

#### Part A: Project setup
- Git repository with meaningful commits (at least 15 across the project)
- Virtual environment and `requirements.txt`
- Folder structure like the one above
- README with setup steps, architecture diagram, and how to run

#### Part B: Data model
- A warehouse **star schema** with at least **one fact table and three dimension tables** (for example `fact_order_items`, `dim_customer`, `dim_product`, `dim_date`)
- Surrogate keys on dimensions
- A **staging** layer and a **production (analytics)** layer
- A **warehouse ERD** (Mermaid) saved in `docs/warehouse_erd.md` and embedded in your own README. The source ERD above is provided, so yours should show the star schema you designed
- A short note explaining your **grain** (what one row in the fact table represents) and one design decision you made

#### Part C: Extract and load

Choose **one** extraction approach. Both are valid and are graded against the same requirements.

| | Option 1: Python | Option 2: Airbyte |
|---|---|---|
| How | Write extract and load scripts with pandas and SQLAlchemy | Configure a Postgres source and a Postgres destination in Airbyte |
| What you show | Your code and log files | Your connection settings and sync history |
| Good if | You want full control and more Python practice | You want to learn a managed ingestion tool |

**Requirements for both options**
- Extract all seven source tables into a **staging** schema in your warehouse
- **Full load** for small tables (`categories`, `products`)
- **Incremental load** for large or fast-changing tables (for example `orders`, `order_items`, `payments`), using `updated_at`
- Re-runs must **not create duplicate rows**
- Show what happens when a run **fails** (for example a wrong password or a dropped connection) and how you recover
- Keep a **record of every run** (log file or sync history) showing when it ran and how many rows moved
- State in your README which option you chose, why, and how to run it

**Option 1 only: Python**
- Store a "last successful run" **watermark** and extract only rows with `updated_at` after it
- Read `order_items` in **chunks** instead of loading it all into memory
- Make loads **idempotent** (for example `INSERT ... ON CONFLICT`, or delete-then-insert per batch)
- **Log** to a file in `logs/` (start, end, rows read, rows loaded, errors)
- **Retry** connection failures (for example 3 attempts with a wait between them)

**Option 2 only: Airbyte**
- Run Airbyte as instructed
- Source: Postgres, using the read-only user, the **session pooler** host, and SSL if required
- Select only the `shop` tables
- Sync modes: full refresh (overwrite) for small tables, and **incremental** with `updated_at` as the cursor and the table's primary key for large ones. Use a deduplicating mode if available so repeat syncs do not create duplicates
- Destination: Postgres, writing to your staging schema
- Run a second sync after new data arrives in the source and show that only new or changed rows moved
- Save screenshots of your connection settings and sync history in `airbyte/`
- Explain in your README where you would look if a sync failed, and how Airbyte retries
- Airbyte adds its own metadata columns to every table. Decide in your dbt staging models which to keep and which to drop

> Row-level change capture (CDC) is not part of this project. Use cursor-based incremental syncs with `updated_at`.

#### Part D: Transformations with dbt
- Declare the staging tables as dbt **sources**
- Build **staging models** (`stg_*`) that clean and standardize each table
- Build **marts** containing your dimensions and fact table
- At least **one incremental model**
- At least **one seed** (for example a state-to-region mapping)
- At least **8 tests**, including `not_null`, `unique`, `relationships`, and `accepted_values`
- Run `dbt docs generate` and include a screenshot of the lineage graph

#### Part E: SQL analysis
Answer these five questions using your **analytics** tables. Save the queries in `sql/analysis_queries.sql`.

1. What is the monthly revenue, and how does it compare with the previous month? (CTE + `LAG`)
2. What are the top 5 products by revenue within each category? (window function ranking)
3. What is each customer's lifetime value, and which tier (Gold, Silver, Bronze) are they in? (`CASE` or `NTILE`)
4. What is the payment success rate by payment method?
5. How many customers are new versus returning each month?

### 8. Deliverables checklist

- [ ] GitHub repository with clear commit history
- [ ] README with setup, architecture diagram, and your warehouse ERD (the source ERD is provided)
- [ ] Working pipeline: extract and load (`python src/main.py`, or an Airbyte connection with sync history), then `dbt run` and `dbt test`
- [ ] dbt project with tests passing, and a lineage graph screenshot
- [ ] `sql/analysis_queries.sql` with the 5 queries and a one-line interpretation of each result
- [ ] A short **Data Quality Report** (`docs/data_quality.md`) listing the problems you found in the source and how you handled each one
- [ ] 5 to 10 minute demo

### 9. Timeline (2 weeks)

| Day | Focus |
|---|---|
| 1 | Project setup, connect to source, explore the data |
| 2 | Design the warehouse model and ERD, create staging and production tables |
| 3 | Build full-load extract and load into staging (Python script or Airbyte connection) |
| 4 | Add incremental loading and run records (Python: chunked reads, logging, retries. Airbyte: sync modes and sync history) |
| 5 | **Mid-point check-in** with the instructor |
| 6-7 | dbt sources, staging models, dimensions |
| 8 | Fact table, incremental model, tests |
| 9 | SQL analysis and the Data Quality Report |
| 10 | README polish, test from a fresh clone, demo rehearsal |

### 10. Grading rubric (100 points)

| Area | Points |
|---|---|
| Data model design (grain, keys, staging vs analytics) | 20 |
| Extract and load quality (incremental, no duplicates, handles failures) | 25 |
| dbt models and tests | 25 |
| SQL analysis | 10 |
| Reliability (run records, error handling, recovery) | 10 |
| Repo structure, README, Git history | 5 |
| Demo and explanation | 5 |

### 11. Rules

- **Read-only source.** Never try to modify the source database.
- **No credentials in Git.** Anything in `.env` stays out of the repository.
- **Close your connections.** The source database has a limited number of connections shared by everyone, so use context managers and avoid parallel extracts. With Airbyte, sync only the tables you need and do not run several syncs at the same time.
- **Be honest about help.** You may discuss ideas with classmates, but your code and write-up must be your own (or your pair's).

### 12. Troubleshooting

| Problem | What to check |
|---|---|
| `could not translate host name` or connection timeout | You may be using the direct connection string. Use the **session pooler** host instead |
| `password authentication failed` | The username must include the project reference (`learner_ro.<project-ref>`) |
| `permission denied for schema shop` | You are connecting with the wrong user, or the schema name is missing in your query (`shop.orders`) |
| Too many connections | Close connections after each use and avoid running several extracts at the same time |
| Re-running creates duplicate rows | Python: use `INSERT ... ON CONFLICT`, truncate-and-reload for staging, or delete-then-insert on the batch. Airbyte: check the sync mode and primary key |
| Airbyte cannot connect to the source | Use the session pooler host, the full username (`learner_ro.<project-ref>`), and SSL settings |
| dbt cannot connect | Check `profiles.yml` and that your warehouse is running |

### 13. Tips for a strong submission

- **Explore before you build.** Run counts, null checks, and `GROUP BY` queries on every table first.
- **Write the grain of your fact table down** before you write any SQL.
- **Commit small and often.** A clean Git history is part of your grade.
- **Make it run from a fresh clone.** Ask a classmate to follow your README and see if it works.
- **Log what matters.** A good log lets you understand a failed run without re-running it.

### 14. Stretch goals (optional)

- Add an external API source (for example exchange rates) and convert order totals
- Implement **SCD Type 2** for customer city or product price
- Add a `pipeline_run_log` table that records every run's status and row counts
- Add data freshness checks with `dbt source freshness`
- Build a simple dashboard on top of your marts