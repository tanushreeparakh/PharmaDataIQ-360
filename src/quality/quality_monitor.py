
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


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

QUALITY_THRESHOLD = 90.0


def determine_severity(score):
    if score < 70:
        return "Critical"
    elif score < QUALITY_THRESHOLD:
        return "Warning"
    return "Healthy"


def monitor_quality():

    print("Starting data quality monitoring...")

    query = text("""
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

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    if df.empty:
        print("No quality results found. Run quality_engine.py first.")
        return

    issues = []

    for _, row in df.iterrows():

        score = float(row["quality_score"])
        severity = determine_severity(score)

        print(
            f"{row['domain']} | {row['dimension']} | "
            f"{score:.2f}% | {severity}"
        )

        if score < QUALITY_THRESHOLD:

            description = (
                f"{row['failed_records']} of "
                f"{row['total_records']} records failed "
                f"the {row['dimension']} check."
            )

            issues.append({
                "domain": row["domain"],
                "dimension": row["dimension"],
                "quality_score": score,
                "threshold": QUALITY_THRESHOLD,
                "severity": severity,
                "issue_description": description
            })

    if issues:

        insert_query = text("""
            INSERT INTO quality_issues (
                domain,
                dimension,
                quality_score,
                threshold,
                severity,
                issue_description
            )
            VALUES (
                :domain,
                :dimension,
                :quality_score,
                :threshold,
                :severity,
                :issue_description
            )
        """)

        with engine.begin() as connection:
            connection.execute(insert_query, issues)

    report_dir = ROOT_DIR / "reports/quality"
    report_dir.mkdir(parents=True, exist_ok=True)

    issue_report = pd.DataFrame(issues)

    issue_report.to_csv(
        report_dir / "quality_issues.csv",
        index=False
    )

    print("\nMonitoring completed.")
    print(f"Total dimensions evaluated: {len(df)}")
    print(f"Quality issues detected: {len(issues)}")


if __name__ == "__main__":
    monitor_quality()
