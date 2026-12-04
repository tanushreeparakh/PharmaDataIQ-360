
import os
import pytest
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT_DIR, ".env"))

DATABASE_URL = URL.create(
    "postgresql+psycopg2",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(DATABASE_URL)

EXPECTED_COUNTS = {
    "clinical_trials": 100,
    "drug_research": 10,
    "manufacturing_batches": 100,
    "sales_transactions": 1000,
    "supply_chain": 500,
    "fda_recalls": 100,
    "fda_shortages": 100
}


@pytest.fixture(scope="module")
def connection():
    with engine.connect() as conn:
        yield conn


def test_database_connection(connection):
    result = connection.execute(text("SELECT 1")).scalar()
    assert result == 1


@pytest.mark.parametrize(
    "table, expected_count",
    EXPECTED_COUNTS.items()
)
def test_table_record_count(connection, table, expected_count):
    query = text(f"SELECT COUNT(*) FROM {table}")
    count = connection.execute(query).scalar()

    assert count >= expected_count, (
        f"{table}: expected at least {expected_count}, "
        f"found {count}"
    )


@pytest.mark.parametrize(
    "table, column",
    [
        ("clinical_trials", "trial_id"),
        ("drug_research", "drug_name"),
        ("manufacturing_batches", "batch_id"),
        ("sales_transactions", "transaction_id"),
        ("supply_chain", "shipment_id"),
        ("fda_recalls", "recall_number"),
        ("fda_shortages", "generic_name")
    ]
)
def test_critical_field_not_entirely_null(connection, table, column):
    query = text(
        f"SELECT COUNT(*) FROM {table} WHERE {column} IS NOT NULL"
    )

    count = connection.execute(query).scalar()

    assert count > 0, (
        f"{table}.{column} contains no non-null values"
    )
