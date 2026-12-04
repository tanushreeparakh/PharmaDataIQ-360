
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="PharmaDataIQ 360",
    page_icon="💊",
    layout="wide"
)

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

@st.cache_resource
def get_engine():

    database_url = URL.create(
        "postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME")
    )

    return create_engine(database_url)


engine = get_engine()


@st.cache_data(ttl=60)
def load_data(query):

    with engine.connect() as connection:
        return pd.read_sql(text(query), connection)


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("💊 PharmaDataIQ 360")
st.caption(
    "Pharmaceutical Data Quality, Analytics and "
    "Machine Learning Intelligence Platform"
)

st.divider()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("Navigation")

page = st.sidebar.radio(
    "Select Dashboard",
    [
        "Overview",
        "Clinical Trials",
        "Drug Research",
        "Manufacturing",
        "Sales Analytics",
        "Supply Chain",
        "Data Quality",
        "Anomaly Detection",
        "Missing Data Experiment"
    ]
)

if st.sidebar.button("Refresh Data"):
    st.cache_data.clear()
    st.rerun()


# --------------------------------------------------
# OVERVIEW
# --------------------------------------------------

if page == "Overview":

    st.header("Project Overview")

    counts = load_data("""
        SELECT
            (SELECT COUNT(*) FROM clinical_trials) AS trials,
            (SELECT COUNT(*) FROM drug_research) AS drugs,
            (SELECT COUNT(*) FROM manufacturing_batches) AS batches,
            (SELECT COUNT(*) FROM sales_transactions) AS sales,
            (SELECT COUNT(*) FROM supply_chain) AS shipments
    """)

    row = counts.iloc[0]

    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Clinical Trials", int(row["trials"]))
    c2.metric("Drugs", int(row["drugs"]))
    c3.metric("Manufacturing Batches", int(row["batches"]))
    c4.metric("Sales Transactions", int(row["sales"]))
    c5.metric("Shipments", int(row["shipments"]))

    st.subheader("Platform Modules")

    st.write("""
    - Clinical trial data analysis
    - Pharmaceutical drug research
    - Manufacturing quality analytics
    - Sales performance analytics
    - Supply chain monitoring
    - Automated data quality evaluation
    - Isolation Forest anomaly detection
    - Missing-data impact experiment
    """)


# --------------------------------------------------
# CLINICAL TRIALS
# --------------------------------------------------

elif page == "Clinical Trials":

    st.header("Clinical Trials Analytics")

    df = load_data("""
        SELECT status, COUNT(*) AS total_trials
        FROM clinical_trials
        GROUP BY status
        ORDER BY total_trials DESC
    """)

    st.subheader("Trials by Status")
    st.bar_chart(df.set_index("status"))

    details = load_data("""
        SELECT trial_id, title, status, phase, study_type,
               condition, start_date, completion_date
        FROM clinical_trials
        ORDER BY start_date DESC NULLS LAST
    """)

    st.subheader("Clinical Trial Records")
    st.dataframe(details, use_container_width=True)


# --------------------------------------------------
# DRUG RESEARCH
# --------------------------------------------------

elif page == "Drug Research":

    st.header("Drug Research Analytics")

    df = load_data("""
        SELECT drug_name, molecular_formula,
               molecular_weight, pubchem_cid
        FROM drug_research
        ORDER BY molecular_weight DESC
    """)

    st.metric("Total Drugs", len(df))

    st.subheader("Molecular Weight Comparison")

    st.bar_chart(
        df.set_index("drug_name")[["molecular_weight"]]
    )

    st.subheader("Drug Database")
    st.dataframe(df, use_container_width=True)


# --------------------------------------------------
# MANUFACTURING
# --------------------------------------------------

elif page == "Manufacturing":

    st.header("Manufacturing Analytics")

    df = load_data("""
        SELECT
            product_name,
            COUNT(*) AS total_batches,
            SUM(batch_quantity) AS total_quantity,
            SUM(defect_count) AS total_defects,
            ROUND(
                SUM(defect_count)::numeric /
                NULLIF(SUM(batch_quantity), 0) * 100,
                2
            ) AS defect_percentage
        FROM manufacturing_batches
        GROUP BY product_name
        ORDER BY defect_percentage DESC
    """)

    st.subheader("Manufacturing Performance")

    st.bar_chart(
        df.set_index("product_name")[["defect_percentage"]]
    )

    st.dataframe(df, use_container_width=True)

    batch_data = load_data("""
        SELECT *
        FROM manufacturing_batches
        ORDER BY batch_date DESC
    """)

    st.subheader("Batch Records")
    st.dataframe(batch_data, use_container_width=True)


# --------------------------------------------------
# SALES ANALYTICS
# --------------------------------------------------

elif page == "Sales Analytics":

    st.header("Sales Analytics")

    summary = load_data("""
        SELECT
            COUNT(*) AS transactions,
            SUM(quantity) AS units_sold,
            ROUND(SUM(revenue)::numeric, 2) AS total_revenue
        FROM sales_transactions
    """)

    row = summary.iloc[0]

    c1, c2, c3 = st.columns(3)

    c1.metric("Transactions", int(row["transactions"]))
    c2.metric("Units Sold", int(row["units_sold"]))
    c3.metric("Total Revenue", f"₹{row['total_revenue']:,.2f}")

    product_sales = load_data("""
        SELECT product_name,
               ROUND(SUM(revenue)::numeric, 2) AS revenue
        FROM sales_transactions
        GROUP BY product_name
        ORDER BY revenue DESC
    """)

    st.subheader("Revenue by Product")
    st.bar_chart(product_sales.set_index("product_name"))

    regional_sales = load_data("""
        SELECT region,
               ROUND(SUM(revenue)::numeric, 2) AS revenue
        FROM sales_transactions
        GROUP BY region
        ORDER BY revenue DESC
    """)

    st.subheader("Revenue by Region")
    st.bar_chart(regional_sales.set_index("region"))

    monthly_sales = load_data("""
        SELECT
            DATE_TRUNC('month', transaction_date)::date AS month,
            SUM(revenue) AS revenue
        FROM sales_transactions
        GROUP BY month
        ORDER BY month
    """)

    st.subheader("Monthly Revenue Trend")
    st.line_chart(monthly_sales.set_index("month"))

    st.subheader("Sales Transactions")
    transactions = load_data("""
        SELECT *
        FROM sales_transactions
        ORDER BY transaction_date DESC
    """)

    st.dataframe(transactions, use_container_width=True)


# --------------------------------------------------
# SUPPLY CHAIN
# --------------------------------------------------

elif page == "Supply Chain":

    st.header("Supply Chain Analytics")

    # Shipment status
    status = load_data("""
        SELECT shipment_status, COUNT(*) AS shipments
        FROM supply_chain
        GROUP BY shipment_status
        ORDER BY shipments DESC
    """)

    # Inventory summary
    inventory_summary = load_data("""
        SELECT
            COUNT(*) AS total_shipments,
            SUM(inventory_quantity) AS total_inventory,
            COUNT(DISTINCT supplier) AS total_suppliers
        FROM supply_chain
    """)

    row = inventory_summary.iloc[0]

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Shipments", int(row["total_shipments"]))
    c2.metric("Total Inventory", f"{int(row['total_inventory']):,}")
    c3.metric("Total Suppliers", int(row["total_suppliers"]))

    st.subheader("Shipment Status Distribution")
    st.bar_chart(status.set_index("shipment_status"))

    # Inventory by product
    inventory = load_data("""
        SELECT
            product_name,
            SUM(inventory_quantity) AS total_inventory
        FROM supply_chain
        GROUP BY product_name
        ORDER BY total_inventory DESC
    """)

    st.subheader("Inventory by Product")
    st.bar_chart(inventory.set_index("product_name"))

    # Supplier summary
    supplier_data = load_data("""
        SELECT
            supplier,
            COUNT(*) AS total_shipments,
            SUM(inventory_quantity) AS total_inventory
        FROM supply_chain
        GROUP BY supplier
        ORDER BY total_inventory DESC
    """)

    st.subheader("Supplier Performance")
    st.dataframe(supplier_data, use_container_width=True)

    # Shipment records
    shipments = load_data("""
        SELECT *
        FROM supply_chain
        ORDER BY shipment_date DESC
    """)

    st.subheader("Shipment Records")
    st.dataframe(shipments, use_container_width=True)

    # FDA drug shortages
    st.divider()
    st.subheader("FDA Drug Shortage Intelligence")
    st.caption("Shortage information retrieved from the FDA openFDA API.")

    shortage_summary = load_data("""
        SELECT
            COUNT(*) AS total_shortages,
            COUNT(DISTINCT generic_name) AS affected_drugs
        FROM fda_shortages
    """)

    shortage_row = shortage_summary.iloc[0]

    c1, c2 = st.columns(2)

    c1.metric("FDA Shortage Records", int(shortage_row["total_shortages"]))
    c2.metric("Affected Drug Names", int(shortage_row["affected_drugs"]))

    shortage_status = load_data("""
        SELECT
            COALESCE(status, 'Unknown') AS status,
            COUNT(*) AS total
        FROM fda_shortages
        GROUP BY status
        ORDER BY total DESC
    """)

    if not shortage_status.empty:
        st.subheader("Shortages by Status")
        st.bar_chart(shortage_status.set_index("status"))

    shortages = load_data("""
        SELECT
            generic_name,
            company_name,
            status,
            availability,
            dosage_form,
            presentation,
            update_date,
            initial_posting_date,
            notes
        FROM fda_shortages
        ORDER BY update_date DESC NULLS LAST
    """)

    st.subheader("FDA Shortage Records")

    if shortages.empty:
        st.warning("No FDA shortage records are currently available.")
    else:
        st.dataframe(shortages, use_container_width=True)


# --------------------------------------------------
# DATA QUALITY
# --------------------------------------------------

elif page == "Data Quality":

    st.header("Data Quality Monitoring")

    quality = load_data("""
        SELECT DISTINCT ON (domain, dimension)
            domain,
            dimension,
            total_records,
            passed_records,
            failed_records,
            quality_score,
            evaluated_at
        FROM quality_results
        ORDER BY domain, dimension, evaluated_at DESC, result_id DESC
    """)

    if quality.empty:
        st.warning("No quality results available.")
    else:

        average_score = quality["quality_score"].mean()

        st.metric(
            "Average Quality Score",
            f"{average_score:.2f}%"
        )

        st.subheader("Quality Scores by Domain and Dimension")

        pivot = quality.pivot(
            index="domain",
            columns="dimension",
            values="quality_score"
        )

        st.dataframe(pivot, use_container_width=True)

        st.subheader("Quality Evaluation Details")
        st.dataframe(quality, use_container_width=True)

    issues = load_data("""
        SELECT domain, dimension, quality_score,
               severity, issue_description, detected_at
        FROM quality_issues
        ORDER BY detected_at DESC
    """)

    st.subheader("Detected Quality Issues")

    if issues.empty:
        st.success("No quality issues currently recorded.")
    else:
        st.dataframe(issues, use_container_width=True)


# --------------------------------------------------
# ANOMALY DETECTION
# --------------------------------------------------

elif page == "Anomaly Detection":

    st.header("Manufacturing Anomaly Detection")

    anomalies = load_data("""
        SELECT *
        FROM manufacturing_anomalies
        ORDER BY anomaly_score
    """)

    if anomalies.empty:
        st.warning("Run the anomaly detection model first.")
    else:

        anomaly_count = (
            anomalies["anomaly_status"] == "Anomaly"
        ).sum()

        normal_count = (
            anomalies["anomaly_status"] == "Normal"
        ).sum()

        c1, c2, c3 = st.columns(3)

        c1.metric("Total Batches", len(anomalies))
        c2.metric("Anomalies", int(anomaly_count))
        c3.metric("Normal Batches", int(normal_count))

        st.subheader("Anomaly Distribution")

        distribution = (
            anomalies["anomaly_status"]
            .value_counts()
            .rename_axis("status")
            .to_frame("count")
        )

        st.bar_chart(distribution)

        st.subheader("Flagged Manufacturing Batches")

        st.dataframe(
            anomalies[
                anomalies["anomaly_status"] == "Anomaly"
            ],
            use_container_width=True
        )


# --------------------------------------------------
# MISSING DATA EXPERIMENT
# --------------------------------------------------

elif page == "Missing Data Experiment":

    st.header("Sales Missing-Data Experiment")

    experiment_file = (
        ROOT_DIR /
        "reports/experiments/sales_missing_data_results.csv"
    )

    if experiment_file.exists():

        results = pd.read_csv(experiment_file)

        st.subheader("Experimental Results")
        st.dataframe(results, use_container_width=True)

        chart_data = results.set_index(
            "missing_data_percentage"
        )[["MAE", "RMSE"]]

        st.subheader("Prediction Error vs Missingness")
        st.line_chart(chart_data)

        st.caption(
            "Lower MAE and RMSE indicate better prediction accuracy. "
            "The experiment evaluates revenue reconstruction, "
            "not future time-series forecasting."
        )

    else:
        st.warning("Run the sales missing-data experiment first.")


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "PharmaDataIQ 360 | Pharmaceutical Data Quality "
    "and Intelligence Platform"
)
