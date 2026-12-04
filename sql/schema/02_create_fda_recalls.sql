
CREATE TABLE IF NOT EXISTS fda_recalls (
    recall_number VARCHAR(100) PRIMARY KEY,
    product_description TEXT,
    reason_for_recall TEXT,
    status VARCHAR(100),
    classification VARCHAR(100),
    recalling_firm TEXT,
    report_date DATE,
    state VARCHAR(100),
    country VARCHAR(100),
    source VARCHAR(100) DEFAULT 'FDA openFDA',
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
