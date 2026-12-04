
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# --------------------------------------------------
# 1. DATABASE CONNECTION
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = URL.create(
    "postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(DATABASE_URL)


# --------------------------------------------------
# 2. DATASET CONFIGURATION
# --------------------------------------------------

DATASETS = {
    "clinical_trials": {
        "primary_key": "trial_id",
        "required": [
            "trial_id", "title", "status", "study_type"
        ],
        "date_column": "ingested_at"
    },
    "drug_research": {
        "primary_key": "drug_id",
        "required": [
            "drug_name", "molecular_formula",
            "molecular_weight", "pubchem_cid"
        ],
        "date_column": "ingested_at"
    },
    "manufacturing_batches": {
        "primary_key": "batch_id",
        "required": [
            "batch_id", "product_name",
            "batch_quantity", "defect_count"
        ],
        "date_column": "ingested_at"
    },
    "sales_transactions": {
        "primary_key": "transaction_id",
        "required": [
            "transaction_id", "product_name",
            "quantity", "unit_price", "revenue"
        ],
        "date_column": "ingested_at"
    },
    "supply_chain": {
        "primary_key": "shipment_id",
        "required": [
            "shipment_id", "product_name",
            "supplier", "inventory_quantity",
            "shipment_status"
        ],
        "date_column": "ingested_at"
    }
}


# --------------------------------------------------
# 3. QUALITY CHECK FUNCTIONS
# --------------------------------------------------

def completeness_check(df, required_columns):
    """Check whether required fields are populated."""

    return df[required_columns].notna().all(axis=1) & (
        df[required_columns]
        .astype(str)
        .apply(lambda column: column.str.strip().ne(""))
        .all(axis=1)
    )


def uniqueness_check(df, primary_key):
    """Check whether primary identifiers are present and unique."""

    return (
        df[primary_key].notna()
        & ~df[primary_key].duplicated(keep=False)
    )


def validity_check(domain, df):
    """Check whether individual values follow domain rules."""

    if domain == "clinical_trials":
        return (
            df["trial_id"].astype(str).str.startswith("NCT")
            & df["status"].notna()
        )

    if domain == "drug_research":
        return (
            df["molecular_weight"].notna()
            & (df["molecular_weight"] > 0)
            & df["pubchem_cid"].notna()
            & (df["pubchem_cid"] > 0)
        )

    if domain == "manufacturing_batches":
        return (
            (df["batch_quantity"] > 0)
            & (df["defect_count"] >= 0)
            & (df["temperature"].between(15, 35))
            & (df["humidity"].between(20, 80))
        )

    if domain == "sales_transactions":
        return (
            (df["quantity"] > 0)
            & (df["unit_price"] > 0)
            & (df["revenue"] >= 0)
        )

    if domain == "supply_chain":
        allowed_statuses = [
            "Delivered", "In Transit", "Delayed", "Pending"
        ]

        return (
            (df["inventory_quantity"] >= 0)
            & df["shipment_status"].isin(allowed_statuses)
        )


# --------------------------------------------------
# 4. CONSISTENCY CHECKS
# --------------------------------------------------

def consistency_check(domain, df):

    if domain == "clinical_trials":
        start = pd.to_datetime(df["start_date"], errors="coerce")
        completion = pd.to_datetime(
            df["completion_date"], errors="coerce"
        )

        # Only compare dates when both are available.
        return (
            start.isna()
            | completion.isna()
            | (completion >= start)
        )

    if domain == "drug_research":
        return (
            df["molecular_weight"].notna()
            & (df["molecular_weight"] > 0)
            & df["molecular_formula"].notna()
        )

    if domain == "manufacturing_batches":
        return (
            (df["defect_count"] <= df["batch_quantity"])
            & (df["defect_count"] >= 0)
        )

    if domain == "sales_transactions":
        expected_revenue = df["quantity"] * df["unit_price"]

        return (
            (df["revenue"] - expected_revenue).abs() < 0.01
        )

    if domain == "supply_chain":
        shipment_dates = pd.to_datetime(
            df["shipment_date"], errors="coerce"
        )

        return (
            shipment_dates.notna()
            & (shipment_dates.dt.date <= pd.Timestamp.now().date())
        )


# --------------------------------------------------
# 5. TIMELINESS CHECK
# --------------------------------------------------

def timeliness_check(df, date_column="ingested_at"):
    """Pass records ingested within the last 30 days."""

    ingestion_dates = pd.to_datetime(
        df[date_column], errors="coerce"
    )

    cutoff = pd.Timestamp.now() - pd.Timedelta(days=30)

    return (
        ingestion_dates.notna()
        & (ingestion_dates >= cutoff)
        & (ingestion_dates <= pd.Timestamp.now())
    )


# --------------------------------------------------
# 6. CALCULATE QUALITY SCORES
# --------------------------------------------------

def calculate_score(domain, dimension, results):

    total = len(results)
    passed = int(results.fillna(False).sum())
    failed = total - passed

    score = (passed / total * 100) if total else 0

    return {
        "domain": domain,
        "dimension": dimension,
        "total_records": total,
        "passed_records": passed,
        "failed_records": failed,
        "quality_score": round(score, 2)
    }


# --------------------------------------------------
# 7. RUN ALL QUALITY CHECKS
# --------------------------------------------------

def run_quality_engine():

    all_results = []

    with engine.connect() as connection:

        for domain, config in DATASETS.items():

            print(f"\nEvaluating: {domain}")

            df = pd.read_sql(
                text(f"SELECT * FROM {domain}"),
                connection
            )

            checks = {
                "Completeness": completeness_check(
                    df, config["required"]
                ),
                "Uniqueness": uniqueness_check(
                    df, config["primary_key"]
                ),
                "Validity": validity_check(domain, df),
                "Consistency": consistency_check(domain, df),
                "Timeliness": timeliness_check(
                    df, config["date_column"]
                )
            }

            for dimension, result in checks.items():

                result = pd.Series(result, index=df.index)

                score_data = calculate_score(
                    domain, dimension, result
                )

                all_results.append(score_data)

                print(
                    f"{dimension}: "
                    f"{score_data['quality_score']}% "
                    f"({score_data['passed_records']}/"
                    f"{score_data['total_records']} passed)"
                )

    # Store this run's results in PostgreSQL.
    insert_query = text("""
        INSERT INTO quality_results (
            domain,
            dimension,
            total_records,
            passed_records,
            failed_records,
            quality_score
        )
        VALUES (
            :domain,
            :dimension,
            :total_records,
            :passed_records,
            :failed_records,
            :quality_score
        )
    """)

    with engine.begin() as connection:
        connection.execute(insert_query, all_results)

    # Save a report locally as well.
    report_dir = ROOT_DIR / "reports/quality"
    report_dir.mkdir(parents=True, exist_ok=True)

    report = pd.DataFrame(all_results)
    report.to_csv(
        report_dir / "quality_report.csv",
        index=False
    )

    print("\nQuality evaluation completed successfully.")
    print("Results saved in PostgreSQL and reports/quality/quality_report.csv")


if __name__ == "__main__":
    run_quality_engine()
