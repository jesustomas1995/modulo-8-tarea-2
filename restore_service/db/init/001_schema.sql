CREATE TABLE IF NOT EXISTS restore_jobs (
    id UUID PRIMARY KEY,
    schedule_id UUID,
    server_id UUID NOT NULL,
    database_id UUID NOT NULL,
    status VARCHAR(30) DEFAULT 'pending' NOT NULL,
    log TEXT,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);
