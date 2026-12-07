
-- Use the dedicated project database role
SET ROLE retail_user;

-- Create the warehouse schemas
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;

-- Track incremental extraction watermarks
CREATE TABLE IF NOT EXISTS staging.etl_watermarks (
    source_table VARCHAR(100) PRIMARY KEY,
    watermark_column VARCHAR(100) NOT NULL DEFAULT 'updated_at',
    last_watermark TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Track every pipeline execution
CREATE TABLE IF NOT EXISTS staging.etl_run_log (
    run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_table VARCHAR(100) NOT NULL,
    run_status VARCHAR(20) NOT NULL
        CHECK (run_status IN ('running', 'success', 'failed')),
    records_extracted INTEGER NOT NULL DEFAULT 0,
    records_loaded INTEGER NOT NULL DEFAULT 0,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    error_message TEXT
);

RESET ROLE;
