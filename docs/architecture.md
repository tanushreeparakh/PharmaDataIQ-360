
# PharmaDataIQ 360 - System Architecture

```mermaid
flowchart TD
    A["External APIs<br/>ClinicalTrials.gov<br/>PubChem<br/>openFDA"]
    B["Synthetic Data Generators<br/>Manufacturing<br/>Sales<br/>Supply Chain"]

    A --> C["Python Ingestion Scripts"]
    B --> C

    C --> D["Raw JSON and Data Files"]
    C --> E[("PostgreSQL Database")]

    E --> F["Data Quality Engine"]
    F --> G["Quality Monitoring"]
    G --> H["Quality Reports and Issues"]

    E --> I["SQL Business Analytics"]
    E --> J["Manufacturing Anomaly Detection<br/>Isolation Forest"]
    E --> K["Sales Missing Data Experiment<br/>Random Forest"]

    E --> L["Streamlit Dashboard"]
    H --> L
    I --> L
    J --> L
    K --> L
```

## Architecture Components

1. **Data Sources:** ClinicalTrials.gov, PubChem, openFDA, and synthetic operational datasets.
2. **Ingestion Layer:** Python scripts fetch external API data and generate synthetic datasets.
3. **Raw Storage:** Retrieved and generated source data is saved in local files.
4. **Database Layer:** Structured records are loaded into PostgreSQL.
5. **Data Quality:** Five quality dimensions are evaluated, followed by monitoring and issue reporting.
6. **Analytics and Machine Learning:** SQL business analytics, Isolation Forest anomaly detection, and the Random Forest missing-data experiment.
7. **Visualization:** Streamlit displays database analytics, quality results, and ML experiment outputs.
