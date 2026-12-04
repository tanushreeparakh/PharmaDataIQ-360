
import json
import os
from pathlib import Path
from datetime import datetime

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
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD"
]

missing = [var for var in required_vars if not os.getenv(var)]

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
# 2. FETCH DATA FROM CLINICALTRIALS.GOV
# --------------------------------------------------

API_URL = "https://clinicaltrials.gov/api/v2/studies"


params = {
    "format": "json",
    "pageSize": 100
}


def fetch_clinical_trials():

    print("Fetching clinical trial data...")

    response = requests.get(
        API_URL,
        params=params,
        timeout=30
    )

    response.raise_for_status()

    data = response.json()

    studies = data.get("studies", [])

    print(f"Fetched {len(studies)} clinical trial records.")

    return data, studies


# --------------------------------------------------
# 3. SAVE RAW JSON DATA
# --------------------------------------------------

def save_raw_data(data):

    raw_folder = PROJECT_ROOT / "data" / "raw" / "clinical_trials"

    raw_folder.mkdir(parents=True, exist_ok=True)

    raw_file = raw_folder / "clinical_trials.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    print(f"Raw data saved to: {raw_file}")


# --------------------------------------------------
# 4. DATA PREPROCESSING
# --------------------------------------------------

def parse_date(date_value):

    if not date_value:
        return None

    try:
        return datetime.strptime(
            date_value,
            "%Y-%m-%d"
        ).date()

    except ValueError:
        # Some API dates contain only month/year.
        return None


def clean_study(study):

    protocol = study.get("protocolSection", {})

    identification = protocol.get("identificationModule", {})
    status = protocol.get("statusModule", {})
    design = protocol.get("designModule", {})
    conditions = protocol.get("conditionsModule", {})

    phases = design.get("phases", [])
    condition_list = conditions.get("conditions", [])

    start_date = status.get("startDateStruct", {}).get("date")
    completion_date = status.get("completionDateStruct", {}).get("date")

    return {
        "trial_id": identification.get("nctId"),
        "title": identification.get("briefTitle"),
        "status": status.get("overallStatus"),
        "phase": ", ".join(phases) if phases else None,
        "study_type": design.get("studyType"),
        "condition": ", ".join(condition_list) if condition_list else None,
        "start_date": parse_date(start_date),
        "completion_date": parse_date(completion_date)
    }


# --------------------------------------------------
# 5. LOAD DATA INTO POSTGRESQL
# --------------------------------------------------

def load_into_postgres(records):

    insert_query = text("""
        INSERT INTO clinical_trials (
            trial_id,
            title,
            status,
            phase,
            study_type,
            condition,
            start_date,
            completion_date
        )
        VALUES (
            :trial_id,
            :title,
            :status,
            :phase,
            :study_type,
            :condition,
            :start_date,
            :completion_date
        )
        ON CONFLICT (trial_id)
        DO UPDATE SET
            title = EXCLUDED.title,
            status = EXCLUDED.status,
            phase = EXCLUDED.phase,
            study_type = EXCLUDED.study_type,
            condition = EXCLUDED.condition,
            start_date = EXCLUDED.start_date,
            completion_date = EXCLUDED.completion_date
    """)

    valid_records = [
        record for record in records
        if record["trial_id"]
    ]

    if not valid_records:
        print("No valid records available to insert.")
        return

    with engine.begin() as connection:
        connection.execute(insert_query, valid_records)

    print(f"Loaded/updated {len(valid_records)} records in PostgreSQL.")


# --------------------------------------------------
# 6. MAIN EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    try:
        raw_data, studies = fetch_clinical_trials()

        save_raw_data(raw_data)

        cleaned_records = [
            clean_study(study)
            for study in studies
        ]

        load_into_postgres(cleaned_records)

        print("Clinical trials ingestion completed successfully!")

    except requests.RequestException as error:
        print("API request failed:", error)

    except Exception as error:
        print("Ingestion failed:", error)

    finally:
        engine.dispose()
