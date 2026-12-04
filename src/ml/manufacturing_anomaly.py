
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


# Database connection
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


def run_anomaly_detection():

    print("Loading manufacturing data...")

    query = text("""
        SELECT
            batch_id,
            product_name,
            batch_quantity,
            defect_count,
            temperature,
            humidity,
            batch_date
        FROM manufacturing_batches
    """)

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    if len(df) < 10:
        raise ValueError("Not enough manufacturing records for anomaly detection.")

    features = [
        "batch_quantity",
        "defect_count",
        "temperature",
        "humidity"
    ]

    X = df[features].copy()

    # Scale features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    print("Training Isolation Forest model...")

    model = IsolationForest(
        n_estimators=100,
        contamination=0.05,
        random_state=42
    )

    predictions = model.fit_predict(X_scaled)

    # 1 = normal, -1 = anomaly
    df["anomaly_status"] = [
        "Anomaly" if prediction == -1 else "Normal"
        for prediction in predictions
    ]

    df["anomaly_score"] = model.decision_function(X_scaled)

    # Save results locally
    output_dir = ROOT_DIR / "reports/anomalies"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "manufacturing_anomalies.csv"

    df.to_csv(output_file, index=False)

    # Save anomaly results in PostgreSQL
    with engine.begin() as connection:

        connection.execute(text("""
            CREATE TABLE IF NOT EXISTS manufacturing_anomalies (
                batch_id VARCHAR(50) PRIMARY KEY,
                product_name VARCHAR(255),
                batch_quantity INTEGER,
                defect_count INTEGER,
                temperature FLOAT,
                humidity FLOAT,
                anomaly_status VARCHAR(50),
                anomaly_score FLOAT,
                detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """))

        insert_query = text("""
            INSERT INTO manufacturing_anomalies (
                batch_id,
                product_name,
                batch_quantity,
                defect_count,
                temperature,
                humidity,
                anomaly_status,
                anomaly_score
            )
            VALUES (
                :batch_id,
                :product_name,
                :batch_quantity,
                :defect_count,
                :temperature,
                :humidity,
                :anomaly_status,
                :anomaly_score
            )
            ON CONFLICT (batch_id)
            DO UPDATE SET
                product_name = EXCLUDED.product_name,
                batch_quantity = EXCLUDED.batch_quantity,
                defect_count = EXCLUDED.defect_count,
                temperature = EXCLUDED.temperature,
                humidity = EXCLUDED.humidity,
                anomaly_status = EXCLUDED.anomaly_status,
                anomaly_score = EXCLUDED.anomaly_score,
                detected_at = CURRENT_TIMESTAMP
        """)

        records = df[[
            "batch_id",
            "product_name",
            "batch_quantity",
            "defect_count",
            "temperature",
            "humidity",
            "anomaly_status",
            "anomaly_score"
        ]].to_dict(orient="records")

        connection.execute(insert_query, records)

    print("\nAnomaly detection completed.")
    print(f"Total batches: {len(df)}")
    print(f"Anomalies detected: {(df['anomaly_status'] == 'Anomaly').sum()}")
    print(f"Normal batches: {(df['anomaly_status'] == 'Normal').sum()}")
    print(f"Report saved: {output_file}")


if __name__ == "__main__":
    run_anomaly_detection()
