
CREATE TABLE IF NOT EXISTS quality_results (
    result_id SERIAL PRIMARY KEY,
    domain VARCHAR(100) NOT NULL,
    dimension VARCHAR(100) NOT NULL,
    total_records INTEGER NOT NULL,
    passed_records INTEGER NOT NULL,
    failed_records INTEGER NOT NULL,
    quality_score FLOAT NOT NULL,
    evaluated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
