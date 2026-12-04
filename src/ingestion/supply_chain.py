
import json
import random
from datetime import date, datetime, timedelta
from pathlib import Path

import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
import hashlib
from sqlalchemy.engine import URL


ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")

DB_HOST = __import__("os").getenv("DB_HOST")
DB_PORT = __import__("os").getenv("DB_PORT")
DB_NAME = __import__("os").getenv("DB_NAME")
DB_USER = __import__("os").getenv("DB_USER")
DB_PASSWORD = __import__("os").getenv("DB_PASSWORD")

if not all([DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD]):
    raise ValueError("Database settings are missing from .env")

DATABASE_URL = URL.create(
    "postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME
)

engine = create_engine(DATABASE_URL)

PRODUCTS = [
    "Paracetamol 500mg",
    "Ibuprofen 200mg",
    "Amoxicillin 250mg",
    "Metformin 500mg",
    "Cetirizine 10mg"
]

SUPPLIERS = [
    "ABC Pharmaceuticals",
    "MediSupply Ltd",
    "HealthCare Distributors",
    "Global Pharma Suppliers"
]

STATUSES = ["Delivered", "In Transit", "Delayed", "Pending"]


def generate_supply_chain(count=500):
    random.seed(42)
    records = []

    for i in range(1, count + 1):
        records.append({
            "shipment_id": f"SHIP-{i:05d}",
            "product_name": random.choice(PRODUCTS),
            "supplier": random.choice(SUPPLIERS),
            "inventory_quantity": random.randint(0, 10000),
            "shipment_status": random.choice(STATUSES),
            "shipment_date": (
                date.today() - timedelta(days=random.randint(0, 180))
            ).isoformat()
        })

    return records


def fetch_fda_shortages():
    print("Fetching real FDA drug shortage data...")

    url = "https://api.fda.gov/drug/shortages.json"

    try:
        response = requests.get(url, params={"limit": 100}, timeout=30)
        response.raise_for_status()
        data = response.json()

        (ROOT_DIR / "data/raw/supply_chain").mkdir(
            parents=True, exist_ok=True
        )

        with open(
            ROOT_DIR / "data/raw/supply_chain/fda_shortages.json",
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(data, file, indent=4)

        results = data.get("results", [])
        print(f"Fetched {len(results)} FDA shortage records.")
        return results

    except requests.RequestException as error:
        print(f"FDA shortage API request failed: {error}")
        return []


def save_raw_data(records):
    output_dir = ROOT_DIR / "data/raw/supply_chain"
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(
        output_dir / "supply_chain.json",
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(records, file, indent=4)

    print(f"Raw supply chain data saved: {output_dir}")


def load_supply_chain(records):
    query = text("""
        INSERT INTO supply_chain (
            shipment_id, product_name, supplier,
            inventory_quantity, shipment_status, shipment_date
        )
        VALUES (
            :shipment_id, :product_name, :supplier,
            :inventory_quantity, :shipment_status, :shipment_date
        )
        ON CONFLICT (shipment_id)
        DO UPDATE SET
            product_name = EXCLUDED.product_name,
            supplier = EXCLUDED.supplier,
            inventory_quantity = EXCLUDED.inventory_quantity,
            shipment_status = EXCLUDED.shipment_status,
            shipment_date = EXCLUDED.shipment_date
    """)

    with engine.begin() as connection:
        connection.execute(query, records)

    print(f"Loaded/updated {len(records)} supply chain records.")



def load_fda_shortages(records):
    if not records:
        print("No FDA shortage records available to load.")
        return

    def parse_fda_date(value):
        if not value:
            return None

        try:
            return datetime.strptime(value, "%m/%d/%Y").date()
        except ValueError:
            print(f"Invalid FDA date skipped: {value}")
            return None

    query = text("""
        INSERT INTO fda_shortages (
            shortage_key,
            generic_name,
            company_name,
            status,
            availability,
            dosage_form,
            presentation,
            update_date,
            initial_posting_date,
            notes,
            source_record
        )
        VALUES (
            :shortage_key,
            :generic_name,
            :company_name,
            :status,
            :availability,
            :dosage_form,
            :presentation,
            :update_date,
            :initial_posting_date,
            :notes,
            CAST(:source_record AS JSONB)
        )
        ON CONFLICT (shortage_key)
        DO UPDATE SET
            generic_name = EXCLUDED.generic_name,
            company_name = EXCLUDED.company_name,
            status = EXCLUDED.status,
            availability = EXCLUDED.availability,
            dosage_form = EXCLUDED.dosage_form,
            presentation = EXCLUDED.presentation,
            update_date = EXCLUDED.update_date,
            initial_posting_date = EXCLUDED.initial_posting_date,
            notes = EXCLUDED.notes,
            source_record = EXCLUDED.source_record
    """)

    prepared_records = []

    for record in records:
        # Use stable product details to identify a shortage record.
        identity = "|".join(
            str(record.get(field) or "").strip().lower()
            for field in (
                "package_ndc",
                "generic_name",
                "company_name",
                "presentation"
            )
        )

        if not identity.replace("|", ""):
            identity = json.dumps(record, sort_keys=True)

        shortage_key = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()

        prepared_records.append({
            "shortage_key": shortage_key,
            "generic_name": record.get("generic_name"),
            "company_name": record.get("company_name"),
            "status": record.get("status"),
            "availability": record.get("availability"),
            "dosage_form": record.get("dosage_form"),
            "presentation": record.get("presentation"),
            "update_date": parse_fda_date(record.get("update_date")),
            "initial_posting_date": parse_fda_date(
                record.get("initial_posting_date")
            ),
            "notes": record.get("related_info"),
            "source_record": json.dumps(record)
        })

    with engine.begin() as connection:
        connection.execute(query, prepared_records)

    print(
        f"Loaded/updated {len(prepared_records)} FDA shortage records."
    )


def main():
    print("Generating synthetic supply chain data...")

    records = generate_supply_chain(500)
    save_raw_data(records)
    load_supply_chain(records)

    shortage_records = fetch_fda_shortages()
    load_fda_shortages(shortage_records)

    print(
        "Supply chain ingestion completed. "
        f"FDA shortage records fetched: {len(shortage_records)}"
    )


if __name__ == "__main__":
    main()
