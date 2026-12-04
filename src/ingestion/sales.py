
import json
import random
import os
from pathlib import Path
from datetime import date, timedelta

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# 1. PROJECT CONFIGURATION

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


# 2. SYNTHETIC SALES PARAMETERS

PRODUCTS = {
    "Paracetamol 500mg": 2.5,
    "Ibuprofen 200mg": 4.0,
    "Amoxicillin 250mg": 6.5,
    "Metformin 500mg": 3.0,
    "Cetirizine 10mg": 2.0
}

REGIONS = [
    "North",
    "South",
    "East",
    "West",
    "Central"
]


# 3. GENERATE SALES TRANSACTIONS

def generate_sales(number_of_records=1000):

    random.seed(42)

    records = []

    for i in range(1, number_of_records + 1):

        product = random.choice(list(PRODUCTS.keys()))

        unit_price = PRODUCTS[product]

        quantity = random.randint(10, 500)

        transaction_date = (
            date.today()
            - timedelta(days=random.randint(0, 365))
        )

        records.append({
            "transaction_id": f"SALE-{i:05d}",
            "product_name": product,
            "region": random.choice(REGIONS),
            "quantity": quantity,
            "unit_price": unit_price,
            "revenue": round(quantity * unit_price, 2),
            "transaction_date": transaction_date
        })

    return records


# 4. SAVE RAW SALES DATA

def save_raw_data(records):

    raw_folder = (
        PROJECT_ROOT / "data" / "raw" / "sales"
    )

    raw_folder.mkdir(parents=True, exist_ok=True)

    raw_file = raw_folder / "sales_transactions.json"

    serializable_records = []

    for record in records:

        item = record.copy()

        item["transaction_date"] = (
            item["transaction_date"].isoformat()
        )

        serializable_records.append(item)

    with open(raw_file, "w", encoding="utf-8") as file:

        json.dump(
            serializable_records,
            file,
            indent=4
        )

    print(f"Raw sales data saved: {raw_file}")


# 5. LOAD SALES DATA INTO POSTGRESQL

def load_sales(records):

    query = text("""
        INSERT INTO sales_transactions (
            transaction_id,
            product_name,
            region,
            quantity,
            unit_price,
            revenue,
            transaction_date
        )
        VALUES (
            :transaction_id,
            :product_name,
            :region,
            :quantity,
            :unit_price,
            :revenue,
            :transaction_date
        )
        ON CONFLICT (transaction_id)
        DO UPDATE SET
            product_name = EXCLUDED.product_name,
            region = EXCLUDED.region,
            quantity = EXCLUDED.quantity,
            unit_price = EXCLUDED.unit_price,
            revenue = EXCLUDED.revenue,
            transaction_date = EXCLUDED.transaction_date
    """)

    with engine.begin() as connection:

        connection.execute(query, records)

    print(f"Loaded/updated {len(records)} sales transactions.")


# 6. MAIN EXECUTION

if __name__ == "__main__":

    try:

        print("Generating synthetic pharmaceutical sales data...")

        sales_records = generate_sales(1000)

        save_raw_data(sales_records)

        load_sales(sales_records)

        print("Sales ingestion completed successfully!")

    except Exception as error:

        print("Sales ingestion failed:", error)

    finally:

        engine.dispose()
