
CREATE TABLE IF NOT EXISTS fda_shortages (
    shortage_key VARCHAR(64) PRIMARY KEY,
    generic_name TEXT,
    company_name TEXT,
    status TEXT,
    availability TEXT,
    dosage_form TEXT,
    presentation TEXT,
    update_date DATE,
    initial_posting_date DATE,
    notes TEXT,
    source_record JSONB NOT NULL,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
