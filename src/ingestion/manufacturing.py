
import json
import random
import os
from datetime import date, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# --------------------------------------------------
# 1. PROJECT CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

required_vars = [
    "DB_HOST", "DB_PORT", "DB_NAME",
    "DB_USER", "DB_PASSWORD"
]

missing = [v for v in required_vars if not os.getenv(v)]
if missing:
    raise ValueError(f"Missing environment variables: {missing}")

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(connection_url)


# --------------------------------------------------
# 2. GENERATE SYNTHETIC MANUFACTURING BATCHES
# --------------------------------------------------

def generate_batches(number_of_batches=100):

    random.seed(42)

    products = [
        "Paracetamol 500mg",
        "Ibuprofen 200mg",
        "Amoxicillin 250mg",
        "Metformin 500mg",
        "Cetirizine 10mg"
    ]

    batches = []

    for i in range(1, number_of_batches + 1):

        batch_date = date.today() - timedelta(
            days=random.randint(0, 180)
        )

        quantity = random.randint(5000, 20000)
        defect_count = random.randint(0, 250)

        batches.append({
            "batch_id": f"BATCH-{i:04d}",
            "product_name": random.choice(products),
            "batch_quantity": quantity,
            "defect_count": defect_count,
            "temperature": round(random.uniform(18, 30), 2),
            "humidity": round(random.uniform(30, 70), 2),
            "batch_date": batch_date
        })

    return batches


# --------------------------------------------------
# 3. SAVE SYNTHETIC BATCH DATA
# --------------------------------------------------

def save_batch_data(batches):

    raw_folder = (
        PROJECT_ROOT / "data" / "raw" / "manufacturing"
    )

    raw_folder.mkdir(parents=True, exist_ok=True)

    raw_file = raw_folder / "manufacturing_batches.json"

    serializable_batches = []

    for batch in batches:
        record = batch.copy()
        record["batch_date"] = record["batch_date"].isoformat()
        serializable_batches.append(record)

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(serializable_batches, file, indent=4)

    print(f"Saved synthetic batches: {raw_file}")


# --------------------------------------------------
# 4. LOAD BATCHES INTO POSTGRESQL
# --------------------------------------------------

def load_batches(batches):

    query = text("""
        INSERT INTO manufacturing_batches (
            batch_id,
            product_name,
            batch_quantity,
            defect_count,
            temperature,
            humidity,
            batch_date
        )
        VALUES (
            :batch_id,
            :product_name,
            :batch_quantity,
            :defect_count,
            :temperature,
            :humidity,
            :batch_date
        )
        ON CONFLICT (batch_id)
        DO UPDATE SET
            product_name = EXCLUDED.product_name,
            batch_quantity = EXCLUDED.batch_quantity,
            defect_count = EXCLUDED.defect_count,
            temperature = EXCLUDED.temperature,
            humidity = EXCLUDED.humidity,
            batch_date = EXCLUDED.batch_date
    """)

    with engine.begin() as connection:
        connection.execute(query, batches)

    print(f"Loaded/updated {len(batches)} manufacturing batches.")


# --------------------------------------------------
# 5. FETCH REAL FDA RECALL DATA
# --------------------------------------------------

FDA_API_URL = (
    "https://api.fda.gov/drug/enforcement.json"
)


def parse_fda_date(value):

    if not value:
        return None

    try:
        return date(
            int(value[0:4]),
            int(value[4:6]),
            int(value[6:8])
        )
    except (ValueError, TypeError):
        return None


def fetch_fda_recalls():

    print("Fetching real FDA drug recall records...")

    params = {
        "limit": 100
    }

    response = requests.get(
        FDA_API_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    return data


# --------------------------------------------------
# 6. SAVE RAW FDA RECALL DATA
# --------------------------------------------------

def save_recall_data(data):

    raw_folder = (
        PROJECT_ROOT / "data" / "raw" / "manufacturing"
    )

    raw_folder.mkdir(parents=True, exist_ok=True)

    raw_file = raw_folder / "fda_recalls.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    print(f"Saved FDA recall data: {raw_file}")


# --------------------------------------------------
# 7. PREPROCESS FDA RECALL DATA
# --------------------------------------------------

def clean_recalls(data):

    results = data.get("results", [])
    records = []

    for item in results:

        recall_number = item.get("recall_number")

        if not recall_number:
            continue

        records.append({
            "recall_number": recall_number,
            "product_description": item.get("product_description"),
            "reason_for_recall": item.get("reason_for_recall"),
            "status": item.get("status"),
            "classification": item.get("classification"),
            "recalling_firm": item.get("recalling_firm"),
            "report_date": parse_fda_date(item.get("report_date")),
            "state": item.get("state"),
            "country": item.get("country"),
            "source": "FDA openFDA"
        })

    return records


# --------------------------------------------------
# 8. LOAD FDA RECALLS INTO POSTGRESQL
# --------------------------------------------------

def load_recalls(records):

    if not records:
        print("No valid FDA recall records to load.")
        return

    query = text("""
        INSERT INTO fda_recalls (
            recall_number,
            product_description,
            reason_for_recall,
            status,
            classification,
            recalling_firm,
            report_date,
            state,
            country,
            source
        )
        VALUES (
            :recall_number,
            :product_description,
            :reason_for_recall,
            :status,
            :classification,
            :recalling_firm,
            :report_date,
            :state,
            :country,
            :source
        )
        ON CONFLICT (recall_number)
        DO UPDATE SET
            product_description = EXCLUDED.product_description,
            reason_for_recall = EXCLUDED.reason_for_recall,
            status = EXCLUDED.status,
            classification = EXCLUDED.classification,
            recalling_firm = EXCLUDED.recalling_firm,
            report_date = EXCLUDED.report_date,
            state = EXCLUDED.state,
            country = EXCLUDED.country
    """)

    with engine.begin() as connection:
        connection.execute(query, records)

    print(f"Loaded/updated {len(records)} FDA recall records.")


# --------------------------------------------------
# 9. MAIN EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    try:

        print("\n--- MANUFACTURING BATCH PIPELINE ---")

        batches = generate_batches(100)

        save_batch_data(batches)

        load_batches(batches)

        print("\n--- FDA RECALL PIPELINE ---")

        raw_data = fetch_fda_recalls()

        save_recall_data(raw_data)

        recall_records = clean_recalls(raw_data)

        load_recalls(recall_records)

        print("\nManufacturing ingestion completed successfully!")

    except requests.RequestException as error:
        print("FDA API request failed:", error)

    except Exception as error:
        print("Manufacturing ingestion failed:", error)

    finally:
        engine.dispose()
