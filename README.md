
# Online Retail Data Platform

## Project Overview

This project builds an end-to-end data platform for an online retail company using PostgreSQL, Python, and dbt.

The platform extracts data from a source PostgreSQL database, loads it into a separate data warehouse, and transforms it into analytics-ready models.

## Technology Stack

- Python
- PostgreSQL
- SQLAlchemy
- Pandas
- dbt
- Git and GitHub

## Project Architecture

Source PostgreSQL Database
        |
        v
Python Data Ingestion Pipeline
        |
        v
Data Warehouse (Staging Schema)
        |
        v
dbt Transformations
        |
        v
Analytics Schema

## Project Structure

- `src/` - Python pipeline code
- `sql/` - SQL scripts
- `dbt_project/` - dbt models and transformations
- `docs/` - Project documentation
- `tests/` - Automated tests
- `logs/` - Pipeline execution logs

## Project Status

Initial project setup completed. Data ingestion and warehouse development are upcoming.
