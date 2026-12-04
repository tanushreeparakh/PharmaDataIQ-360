
# PharmaDataIQ 360

### Pharmaceutical Data Quality, Analytics & AI-Readiness Platform

PharmaDataIQ 360 is an end-to-end pharmaceutical data engineering and analytics platform designed to integrate data from multiple pharmaceutical sources, evaluate data quality, identify potential manufacturing anomalies, and generate business insights.

The project combines Python-based data ingestion, REST APIs, PostgreSQL, automated data quality assessment, machine learning experiments, SQL analytics, and an interactive Streamlit dashboard.

## Project Objectives

- Integrate pharmaceutical data from multiple external APIs.
- Generate and manage synthetic manufacturing, sales, and supply chain datasets.
- Store structured data in a centralized PostgreSQL database.
- Evaluate data quality across five dimensions.
- Monitor data quality issues using configurable thresholds.
- Detect potentially anomalous manufacturing batches using machine learning.
- Study the impact of missing data on prediction performance.
- Generate business insights through SQL analytics.
- Visualize analytical results using Streamlit.

 
## Key Features

### 1. Multi-Source Data Ingestion
- Clinical trial data from ClinicalTrials.gov.
- Drug information from PubChem.
- FDA recall information through openFDA.
- FDA drug shortage information through openFDA.
- Synthetic manufacturing, sales, and supply chain datasets.

### 2. Centralized Database
- PostgreSQL database for structured pharmaceutical data.
- SQLAlchemy for database connectivity.
- Separate tables for individual data domains.

### 3. Automated Data Quality Assessment
Evaluates five data quality dimensions:
- Completeness
- Uniqueness
- Validity
- Consistency
- Timeliness

### 4. Data Quality Monitoring
- Calculates quality scores.
- Identifies quality issues using configurable thresholds.
- Exports quality reports to CSV.

### 5. Machine Learning
- Isolation Forest for manufacturing anomaly detection.
- Random Forest Regression for the missing-data experiment.

### 6. Business Analytics
- SQL-based analysis of pharmaceutical operations.
- Revenue, inventory, manufacturing, and clinical trial insights.

### 7. Interactive Dashboard
- Streamlit-based dashboard.
- Domain-wise analytical views.
- Data quality and machine learning results.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python 3.11 |
| Data Processing | Pandas, NumPy |
| Database | PostgreSQL |
| Database Connectivity | SQLAlchemy, psycopg2 |
| API Integration | Python Requests, REST APIs |
| Machine Learning | Scikit-learn |
| Analytics | SQL |
| Dashboard | Streamlit |
| Visualization | Matplotlib, Seaborn |
| Testing | Pytest |
| Development Tools | VS Code, Git, GitHub |

 
## Data Sources and Domains

PharmaDataIQ 360 works with five major pharmaceutical data domains.

| Domain | Data Source | Records in Validated Run |
|---|---|---:|
| Clinical Trials | ClinicalTrials.gov API | 100 |
| Drug Research | PubChem API | 10 |
| Manufacturing | Synthetic batch generator | 100 |
| Sales | Synthetic transaction generator | 1,000 |
| Supply Chain | Synthetic shipment generator | 500 |
| FDA Recalls | openFDA API | 100 |
| FDA Drug Shortages | openFDA API | 192 |

### External Data Sources

- **ClinicalTrials.gov:** Clinical study information through its public API.
- **PubChem:** Drug-related chemical information, including molecular properties.
- **openFDA:** Drug recall and drug shortage information.

### Synthetic Datasets

The following datasets are generated programmatically for experimentation and analysis:

- Manufacturing batch records.
- Pharmaceutical sales transactions.
- Supply chain shipment and inventory records.

**Data transparency:** External API records are real retrieved data. Manufacturing, sales, and shipment records are synthetic and should not be interpreted as actual pharmaceutical company operational data.

## System Architecture

The architecture diagram is maintained separately in:

`docs/architecture.md`

It describes the flow from external APIs and synthetic data generation through Python ingestion, raw storage, PostgreSQL, data quality evaluation, machine learning, SQL analytics, and Streamlit visualization.

 
## Machine Learning Experiments

### 1. Manufacturing Anomaly Detection

**Algorithm:** Isolation Forest

The model identifies potentially unusual manufacturing batches using the following features:

- Batch quantity
- Defect count
- Temperature
- Humidity

**Model configuration:**
- Number of estimators: 100
- Contamination: 0.05
- Random state: 42

**Results from the validated run:**

| Classification | Number of Batches |
|---|---:|
| Normal | 95 |
| Potential Anomalies | 5 |
| Total | 100 |

The model flags unusual records for further investigation. These predictions do not establish that a batch is actually defective.

### 2. Sales Missing Data Experiment

**Algorithm:** Random Forest Regressor

This experiment studies how missing input features affect revenue prediction performance.

The training features are subjected to controlled missingness levels of 0%, 5%, 10%, and 20%. The test set remains untouched.

**Features:**
- Quantity
- Unit price
- Product name
- Region
- Month

**Target:** Revenue

**Experimental Results:**

| Missing Data Level | Actual Missingness | MAE | RMSE |
|---:|---:|---:|---:|
| 0% | 0.00% | 6.7219 | 10.5313 |
| 5% | 4.88% | 13.3384 | 28.6979 |
| 10% | 10.15% | 19.0815 | 38.1880 |
| 20% | 20.62% | 46.0297 | 100.9006 |

**Observation:**

Prediction errors increase as missingness increases. At 20% missingness, both MAE and RMSE are substantially higher than the baseline.

**Experiment limitation:** Revenue is calculated as quantity multiplied by unit price. This is a missing-feature sensitivity experiment on synthetic transaction data, not a genuine future sales forecasting model. Results are based on one train-test split and should be tested across multiple random seeds for stronger conclusions.


 
## Installation and Setup

### Prerequisites

Install the following before running the project:

- Python 3.11
- PostgreSQL
- Git

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd PharmaDataIQ-360
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

Use `.env.example` as the template:

```env
DB_HOST=127.0.0.1
DB_PORT=5432
DB_NAME=pharmadataiq
DB_USER=postgres
DB_PASSWORD=your_postgresql_password
```

Replace the placeholder with your own local PostgreSQL password.

**Security:** Never commit your actual `.env` file or database credentials to GitHub.


### 5. Create and Configure the PostgreSQL Database

Create a PostgreSQL database named `pharmadataiq`:

```sql
CREATE DATABASE pharmadataiq;
```

Connect to the database and execute the schema scripts in numerical order:

```powershell
psql -U postgres -h 127.0.0.1 -p 5432 -d pharmadataiq -f sql/schema/01_create_tables.sql

psql -U postgres -h 127.0.0.1 -p 5432 -d pharmadataiq -f sql/schema/02_create_fda_recalls.sql

psql -U postgres -h 127.0.0.1 -p 5432 -d pharmadataiq -f sql/schema/03_create_quality_results.sql

psql -U postgres -h 127.0.0.1 -p 5432 -d pharmadataiq -f sql/schema/04_create_quality_issues.sql

psql -U postgres -h 127.0.0.1 -p 5432 -d pharmadataiq -f sql/schema/05_create_fda_shortages.sql
```

Enter your PostgreSQL password when prompted.

The manufacturing anomaly detection script creates the `manufacturing_anomalies` table if it does not already exist.


### 6. Run the Data Pipeline

From the project root, execute:

```bash
python src/run_pipeline.py
```

The master pipeline runs the ingestion scripts, data quality evaluation, quality monitoring, manufacturing anomaly detection, and missing-data experiment.

External API access is required for the API-based ingestion steps.

### 7. Launch the Streamlit Dashboard

```bash
streamlit run app/dashboard.py
```

Streamlit will provide a local URL to open the dashboard in your browser.

### 8. Run Automated Tests

```bash
python -m pytest tests/ -v
```

The validated test run completed with 27 passing tests.

 
## Project Structure

```text
PharmaDataIQ-360/
│
├── app/
│   └── dashboard.py
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── external/
│
├── docs/
│   └── architecture.md
│
├── reports/
│   ├── anomalies/
│   ├── experiments/
│   └── quality/
│
├── sql/
│   ├── schema/
│   └── queries/
│
├── src/
│   ├── ingestion/
│   ├── preprocessing/
│   ├── database/
│   ├── quality/
│   ├── analytics/
│   ├── ml/
│   └── run_pipeline.py
│
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Testing and Validation

Automated tests are implemented using Pytest.

The validated test run completed with:

- **27 tests passed**
- Database connectivity checked.
- Ingestion-related tests executed.
- Data quality calculation tests executed.
- Quality scoring and validation logic tested.

Additional project validation includes:

- 100 clinical trial records retrieved.
- 10 drug research records retrieved.
- 100 synthetic manufacturing batches generated.
- 1,000 synthetic sales transactions generated.
- 500 synthetic supply chain shipments generated.
- FDA recall and shortage data retrieved.
- 25 quality result records generated across five domains and five dimensions.
- Manufacturing anomaly detection executed on 100 batches.
- Missing-data experiment executed at four missingness levels.

These results describe the validated development run, not a guarantee that every future pipeline execution will produce identical external API records.

## Limitations

- ClinicalTrials.gov ingestion currently retrieves only the first 100 records.
- Manufacturing, sales, and supply chain datasets are synthetic.
- FDA Drugs@FDA approval data has not yet been integrated.
- Current quality rules are foundational and require deeper pharmaceutical domain validation.
- Isolation Forest flags potential anomalies, not confirmed defective batches.
- The missing-data experiment uses synthetic transactions and one train-test split.
- The project is a portfolio prototype, not a production-regulated pharmaceutical system.

## Future Improvements

- Implement API pagination and incremental ingestion.
- Integrate FDA Drugs@FDA approval information.
- Strengthen data quality rules and exception handling.
- Introduce pipeline orchestration and scheduled execution.
- Evaluate anomaly detection against verified manufacturing incidents.
- Extend the sales experiment into genuine time-series forecasting.
- Add Power BI reporting.
- Deploy the dashboard with a secure, hosted database.
- Improve logging, monitoring, and reproducibility.

## Project Goal

PharmaDataIQ 360 demonstrates how data engineering, data quality management, SQL analytics, and machine learning can work together to turn pharmaceutical datasets into useful operational insights.
