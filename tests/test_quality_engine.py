
import pandas as pd
import pytest

from src.quality.quality_engine import (
    completeness_check,
    uniqueness_check,
    validity_check,
    consistency_check,
    timeliness_check,
    calculate_score
)


# 1. COMPLETENESS
def test_completeness_check():
    df = pd.DataFrame({
        "drug_name": ["Aspirin", "Ibuprofen", None],
        "molecular_weight": [180.0, 206.0, 100.0]
    })

    result = completeness_check(
        df, ["drug_name", "molecular_weight"]
    )

    assert result.tolist() == [True, True, False]


# 2. UNIQUENESS
def test_uniqueness_check():
    df = pd.DataFrame({
        "batch_id": ["B1", "B2", "B2", "B3"]
    })

    result = uniqueness_check(df, "batch_id")

    assert result.tolist() == [True, False, False, True]


# 3. VALIDITY
def test_manufacturing_validity():
    df = pd.DataFrame({
        "batch_quantity": [100, 100, -10],
        "defect_count": [5, -1, 2],
        "temperature": [25, 25, 25],
        "humidity": [50, 50, 50]
    })

    result = validity_check("manufacturing_batches", df)

    assert result.tolist() == [True, False, False]


def test_sales_validity():
    df = pd.DataFrame({
        "quantity": [10, 0, 20],
        "unit_price": [5.0, 5.0, -2.0],
        "revenue": [50.0, 0.0, 0.0]
    })

    result = validity_check("sales_transactions", df)

    assert result.tolist() == [True, False, False]


# 4. CONSISTENCY
def test_sales_consistency():
    df = pd.DataFrame({
        "quantity": [10, 20, 30],
        "unit_price": [5.0, 3.0, 2.0],
        "revenue": [50.0, 60.0, 100.0]
    })

    result = consistency_check("sales_transactions", df)

    assert result.tolist() == [True, True, False]


def test_manufacturing_consistency():
    df = pd.DataFrame({
        "batch_quantity": [100, 100, 50],
        "defect_count": [5, 120, -1]
    })

    result = consistency_check("manufacturing_batches", df)

    assert result.tolist() == [True, False, False]


# 5. TIMELINESS
def test_timeliness_check():
    now = pd.Timestamp.now()

    df = pd.DataFrame({
        "ingested_at": [
            now,
            now - pd.Timedelta(days=10),
            now - pd.Timedelta(days=40),
            pd.NaT
        ]
    })

    result = timeliness_check(df)

    assert result.tolist() == [True, True, False, False]


# 6. QUALITY SCORE CALCULATION
def test_calculate_score():
    results = pd.Series([True, True, False, True])

    score = calculate_score(
        "sales_transactions",
        "Validity",
        results
    )

    assert score["total_records"] == 4
    assert score["passed_records"] == 3
    assert score["failed_records"] == 1
    assert score["quality_score"] == 75.0


def test_empty_dataset_score():
    results = pd.Series([], dtype=bool)

    score = calculate_score(
        "clinical_trials",
        "Completeness",
        results
    )

    assert score["total_records"] == 0
    assert score["quality_score"] == 0
