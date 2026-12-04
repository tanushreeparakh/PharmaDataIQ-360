
import json
import os
from pathlib import Path
from urllib.parse import quote

import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# 1. PROJECT CONFIGURATION

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

connection_url = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(connection_url)


# 2. DRUG NAMES TO COLLECT

DRUG_NAMES = [
    "Aspirin",
    "Ibuprofen",
    "Paracetamol",
    "Metformin",
    "Amoxicillin",
    "Omeprazole",
    "Atorvastatin",
    "Losartan",
    "Cetirizine",
    "Azithromycin"
]

API_BASE_URL = (
    "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name"
)


# 3. FETCH DATA FROM PUBCHEM

def fetch_drug_data(drug_name):

    encoded_name = quote(drug_name)

    url = (
        f"{API_BASE_URL}/{encoded_name}/"
        "property/MolecularFormula,MolecularWeight/JSON"
    )

    response = requests.get(url, timeout=30)

    if response.status_code == 404:
        print(f"No PubChem record found for {drug_name}")
        return None

    response.raise_for_status()

    return response.json()


# 4. SAVE ORIGINAL API RESPONSES

def save_raw_data(raw_records):

    raw_folder = (
        PROJECT_ROOT / "data" / "raw" / "drug_research"
    )

    raw_folder.mkdir(parents=True, exist_ok=True)

    raw_file = raw_folder / "drug_research.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(raw_records, file, indent=4)

    print(f"Raw data saved to: {raw_file}")


# 5. EXTRACT REQUIRED FIELDS

def extract_drug_data(drug_name, api_response):

    if not api_response:
        return None

    properties = (
        api_response
        .get("PropertyTable", {})
        .get("Properties", [])
    )

    if not properties:
        return None

    record = properties[0]

    return {
        "drug_name": drug_name,
        "molecular_formula": record.get("MolecularFormula"),
        "molecular_weight": record.get("MolecularWeight"),
        "pubchem_cid": record.get("CID"),
        "source": "PubChem"
    }


# 6. LOAD DATA INTO POSTGRESQL

def load_into_postgres(records):

    query = text("""
        INSERT INTO drug_research (
            drug_name,
            molecular_formula,
            molecular_weight,
            pubchem_cid,
            source
        )
        VALUES (
            :drug_name,
            :molecular_formula,
            :molecular_weight,
            :pubchem_cid,
            :source
        )
        ON CONFLICT (pubchem_cid)
        DO UPDATE SET
            drug_name = EXCLUDED.drug_name,
            molecular_formula = EXCLUDED.molecular_formula,
            molecular_weight = EXCLUDED.molecular_weight,
            source = EXCLUDED.source
    """)

    valid_records = [
        record for record in records
        if record and record["pubchem_cid"] is not None
    ]

    if not valid_records:
        print("No valid drug records to load.")
        return

    with engine.begin() as connection:
        connection.execute(query, valid_records)

    print(
        f"Loaded/updated {len(valid_records)} drug records."
    )


# 7. MAIN EXECUTION

if __name__ == "__main__":

    raw_records = []
    cleaned_records = []

    try:

        for drug in DRUG_NAMES:

            print(f"Fetching: {drug}")

            try:
                api_data = fetch_drug_data(drug)

                if api_data:
                    raw_records.append({
                        "requested_drug": drug,
                        "response": api_data
                    })

                    cleaned = extract_drug_data(
                        drug,
                        api_data
                    )

                    if cleaned:
                        cleaned_records.append(cleaned)

            except requests.RequestException as error:
                print(f"API error for {drug}: {error}")

        save_raw_data(raw_records)

        load_into_postgres(cleaned_records)

        print("Drug research ingestion completed!")

    except Exception as error:
        print("Ingestion failed:", error)

    finally:
        engine.dispose()
