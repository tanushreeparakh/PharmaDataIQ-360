
import os
from pathlib import Path

import numpy as np
import pandas as pd

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error


# --------------------------------------------------
# 1. DATABASE CONNECTION
# --------------------------------------------------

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


# --------------------------------------------------
# 2. LOAD SALES DATA
# --------------------------------------------------

def load_sales_data():

    query = text("""
        SELECT
            product_name,
            region,
            quantity,
            unit_price,
            transaction_date,
            revenue
        FROM sales_transactions
        WHERE quantity IS NOT NULL
          AND unit_price IS NOT NULL
          AND revenue IS NOT NULL
    """)

    with engine.connect() as connection:
        df = pd.read_sql(query, connection)

    if len(df) < 50:
        raise ValueError("Insufficient sales data for the experiment.")

    df["transaction_date"] = pd.to_datetime(
        df["transaction_date"], errors="coerce"
    )

    df["month"] = df["transaction_date"].dt.month

    df = df.dropna(
        subset=["product_name", "region", "month", "revenue"]
    )

    return df


# --------------------------------------------------
# 3. PREPARE FEATURES AND TARGET
# --------------------------------------------------

def prepare_data(df):

    features = [
        "quantity",
        "unit_price",
        "product_name",
        "region",
        "month"
    ]

    X = df[features].copy()
    y = df["revenue"].copy()

    return X, y


# --------------------------------------------------
# 4. BUILD MACHINE LEARNING PIPELINE
# --------------------------------------------------

def build_model():

    numerical_features = [
        "quantity",
        "unit_price",
        "month"
    ]

    categorical_features = [
        "product_name",
        "region"
    ]

    numerical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median"))
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    preprocessing = ColumnTransformer([
        ("numeric", numerical_pipeline, numerical_features),
        ("categorical", categorical_pipeline, categorical_features)
    ])

    model = Pipeline([
        ("preprocessing", preprocessing),
        ("regressor", RandomForestRegressor(
            n_estimators=300,
            random_state=42,
            n_jobs=-1
        ))
    ])

    return model


# --------------------------------------------------
# 5. INTRODUCE CONTROLLED MISSINGNESS
# --------------------------------------------------

def introduce_missing_data(X, missing_rate, seed=42):

    X_missing = X.copy()

    rng = np.random.default_rng(seed)

    missing_mask = rng.random(X_missing.shape) < missing_rate

    X_missing = X_missing.mask(missing_mask)

    return X_missing


# --------------------------------------------------
# 6. RUN EXPERIMENTS
# --------------------------------------------------

def run_experiment():

    print("Loading sales transaction data...")

    df = load_sales_data()

    X, y = prepare_data(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42
    )

    print(f"Total records: {len(df)}")
    print(f"Training records: {len(X_train)}")
    print(f"Testing records: {len(X_test)}")

    missing_rates = [0.00, 0.05, 0.10, 0.20]

    results = []

    for missing_rate in missing_rates:

        print(
            f"\nRunning experiment with "
            f"{missing_rate * 100:.0f}% missing data..."
        )

        if missing_rate == 0:
            X_train_experiment = X_train.copy()
        else:
            X_train_experiment = introduce_missing_data(
                X_train,
                missing_rate,
                seed=42
            )

        actual_missing_rate = (
            X_train_experiment.isna().sum().sum()
            / X_train_experiment.size
        )

        model = build_model()

        model.fit(X_train_experiment, y_train)

        predictions = model.predict(X_test)

        mae = mean_absolute_error(y_test, predictions)

        rmse = np.sqrt(
            mean_squared_error(y_test, predictions)
        )

        results.append({
            "missing_data_percentage": missing_rate * 100,
            "actual_missing_percentage": round(
                actual_missing_rate * 100, 2
            ),
            "MAE": round(mae, 4),
            "RMSE": round(rmse, 4)
        })

        print(f"Actual missingness: {actual_missing_rate * 100:.2f}%")
        print(f"MAE: {mae:.4f}")
        print(f"RMSE: {rmse:.4f}")

    # --------------------------------------------------
    # 7. SAVE RESULTS
    # --------------------------------------------------

    results_df = pd.DataFrame(results)

    output_dir = ROOT_DIR / "reports/experiments"
    output_dir.mkdir(parents=True, exist_ok=True)

    output_file = output_dir / "sales_missing_data_results.csv"

    results_df.to_csv(output_file, index=False)

    print("\n========== EXPERIMENT SUMMARY ==========")
    print(results_df.to_string(index=False))

    print(f"\nResults saved to: {output_file}")


if __name__ == "__main__":
    run_experiment()
