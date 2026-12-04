
CREATE TABLE IF NOT EXISTS quality_issues (
    issue_id SERIAL PRIMARY KEY,
    domain VARCHAR(100) NOT NULL,
    dimension VARCHAR(100) NOT NULL,
    quality_score FLOAT NOT NULL,
    threshold FLOAT NOT NULL,
    severity VARCHAR(50) NOT NULL,
    issue_description TEXT,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
