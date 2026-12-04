
-- ============================================
-- 1. CLINICAL TRIALS ANALYTICS
-- ============================================

-- Number of clinical trials by status

SELECT
    status,
    COUNT(*) AS total_trials
FROM clinical_trials
GROUP BY status
ORDER BY total_trials DESC;


-- Number of trials by study type

SELECT
    study_type,
    COUNT(*) AS total_trials
FROM clinical_trials
GROUP BY study_type
ORDER BY total_trials DESC;


-- ============================================
-- 2. DRUG RESEARCH ANALYTICS
-- ============================================

-- Drug molecular information

SELECT
    drug_name,
    molecular_formula,
    molecular_weight,
    pubchem_cid
FROM drug_research
ORDER BY molecular_weight DESC;


-- Average molecular weight

SELECT
    ROUND(AVG(molecular_weight)::numeric, 2)
        AS average_molecular_weight,
    COUNT(*) AS total_drugs
FROM drug_research;


-- ============================================
-- 3. MANUFACTURING ANALYTICS
-- ============================================

-- Manufacturing performance by product

SELECT
    product_name,
    COUNT(*) AS total_batches,
    SUM(batch_quantity) AS total_units,
    SUM(defect_count) AS total_defects,
    ROUND(
        SUM(defect_count)::numeric
        / NULLIF(SUM(batch_quantity), 0) * 100,
        2
    ) AS defect_percentage
FROM manufacturing_batches
GROUP BY product_name
ORDER BY defect_percentage DESC;


-- Temperature and humidity analysis

SELECT
    ROUND(AVG(temperature)::numeric, 2)
        AS average_temperature,
    ROUND(AVG(humidity)::numeric, 2)
        AS average_humidity
FROM manufacturing_batches;


-- ============================================
-- 4. SALES ANALYTICS
-- ============================================

-- Revenue by product

SELECT
    product_name,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue)::numeric, 2) AS total_revenue
FROM sales_transactions
GROUP BY product_name
ORDER BY total_revenue DESC;


-- Revenue by region

SELECT
    region,
    ROUND(SUM(revenue)::numeric, 2) AS total_revenue
FROM sales_transactions
GROUP BY region
ORDER BY total_revenue DESC;


-- Monthly sales performance

SELECT
    DATE_TRUNC('month', transaction_date)::date
        AS sales_month,
    SUM(quantity) AS units_sold,
    ROUND(SUM(revenue)::numeric, 2) AS monthly_revenue
FROM sales_transactions
GROUP BY sales_month
ORDER BY sales_month;


-- ============================================
-- 5. SUPPLY CHAIN ANALYTICS
-- ============================================

-- Shipment status distribution

SELECT
    shipment_status,
    COUNT(*) AS total_shipments
FROM supply_chain
GROUP BY shipment_status
ORDER BY total_shipments DESC;


-- Inventory by product

SELECT
    product_name,
    SUM(inventory_quantity) AS total_inventory,
    COUNT(*) AS shipment_count
FROM supply_chain
GROUP BY product_name
ORDER BY total_inventory DESC;


-- Supplier performance overview

SELECT
    supplier,
    COUNT(*) AS total_shipments,
    SUM(inventory_quantity) AS total_inventory
FROM supply_chain
GROUP BY supplier
ORDER BY total_shipments DESC;


-- ============================================
-- 6. DATA QUALITY OVERVIEW
-- ============================================

SELECT
    domain,
    ROUND(AVG(quality_score)::numeric, 2)
        AS average_quality_score,
    MIN(quality_score) AS lowest_quality_score,
    COUNT(*) AS dimensions_evaluated
FROM (
    SELECT DISTINCT ON (domain, dimension)
        domain,
        dimension,
        quality_score
    FROM quality_results
    ORDER BY domain, dimension, evaluated_at DESC, result_id DESC
) latest_results
GROUP BY domain
ORDER BY average_quality_score DESC;
