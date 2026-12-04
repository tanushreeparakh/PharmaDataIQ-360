
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

PIPELINE_STEPS = [
    ("Clinical Trials Ingestion", "src/ingestion/clinical_trials.py"),
    ("Drug Research Ingestion", "src/ingestion/drug_research.py"),
    ("Manufacturing and FDA Recalls", "src/ingestion/manufacturing.py"),
    ("Sales Ingestion", "src/ingestion/sales.py"),
    ("Supply Chain and FDA Shortages", "src/ingestion/supply_chain.py"),
    ("Data Quality Evaluation", "src/quality/quality_engine.py"),
    ("Data Quality Monitoring", "src/quality/quality_monitor.py"),
    ("Manufacturing Anomaly Detection", "src/ml/manufacturing_anomaly.py"),
    ("Sales Missing Data Experiment", "src/ml/sales_missing_data_experiment.py"),
]


def run_step(step_name, script_path):
    print("\n" + "=" * 60)
    print(f"RUNNING: {step_name}")
    print("=" * 60)

    result = subprocess.run(
        [sys.executable, str(ROOT_DIR / script_path)],
        cwd=ROOT_DIR
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Pipeline stopped. Failed step: {step_name}"
        )

    print(f"COMPLETED: {step_name}")


def main():
    print("Starting PharmaDataIQ 360 master pipeline...")

    for step_name, script_path in PIPELINE_STEPS:
        run_step(step_name, script_path)

    print("\n" + "=" * 60)
    print("PHARMADATAIQ 360 PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 60)


if __name__ == "__main__":
    main()
