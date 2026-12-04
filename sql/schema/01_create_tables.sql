
CREATE TABLE IF NOT EXISTS clinical_trials (
    trial_id VARCHAR(50) PRIMARY KEY,
    title TEXT,
    status VARCHAR(100),
    phase VARCHAR(100),
    study_type VARCHAR(100),
    condition TEXT,
    start_date DATE,
    completion_date DATE,
    source VARCHAR(100) DEFAULT 'ClinicalTrials.gov',
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS drug_research (
    drug_id SERIAL PRIMARY KEY,
    drug_name VARCHAR(255) NOT NULL,
    molecular_formula VARCHAR(100),
    molecular_weight FLOAT,
    pubchem_cid BIGINT UNIQUE,
    source VARCHAR(100),
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS manufacturing_batches (
    batch_id VARCHAR(50) PRIMARY KEY,
    product_name VARCHAR(255),
    batch_quantity INTEGER,
    defect_count INTEGER,
    temperature FLOAT,
    humidity FLOAT,
    batch_date DATE,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sales_transactions (
    transaction_id VARCHAR(50) PRIMARY KEY,
    product_name VARCHAR(255),
    region VARCHAR(100),
    quantity INTEGER,
    unit_price FLOAT,
    revenue FLOAT,
    transaction_date DATE,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS supply_chain (
    shipment_id VARCHAR(50) PRIMARY KEY,
    product_name VARCHAR(255),
    supplier VARCHAR(255),
    inventory_quantity INTEGER,
    shipment_status VARCHAR(100),
    shipment_date DATE,
    ingested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
