
from src.ingestion.manufacturing import generate_batches
from src.ingestion.sales import generate_sales
from src.ingestion.supply_chain import generate_supply_chain


def test_manufacturing_data_generation():
    records = generate_batches(10)

    assert len(records) == 10

    for record in records:
        assert record["batch_quantity"] > 0
        assert record["defect_count"] >= 0
        assert 18 <= record["temperature"] <= 30
        assert 30 <= record["humidity"] <= 70


def test_sales_data_generation():
    records = generate_sales(10)

    assert len(records) == 10

    for record in records:
        assert record["quantity"] > 0
        assert record["unit_price"] > 0
        assert record["revenue"] == (
            record["quantity"] * record["unit_price"]
        )


def test_supply_chain_data_generation():
    records = generate_supply_chain(10)

    assert len(records) == 10

    valid_statuses = [
        "Delivered",
        "In Transit",
        "Delayed",
        "Pending"
    ]

    for record in records:
        assert record["inventory_quantity"] >= 0
        assert record["shipment_status"] in valid_statuses
