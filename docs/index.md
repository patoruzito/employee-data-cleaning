# Employee data cleaning

Reproducible pipeline that takes the "messy" employee CSV from Kaggle
([desolution01/messy-employee-dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset)),
cleans it, validates it and exports it ready for analysis, with a dashboard that reads the result.

- **Input:** `data/raw/Messy_Employee_dataset.csv`, with 1020 rows, all as text.
- **Output:** `data/processed/`, with `employees_clean.csv` and `.parquet` (996 typed rows) and `audit_report.json`.

## Quick start

```bash
uv run clean-employees --input data/raw/Messy_Employee_dataset.csv --output data/processed
uv run employees-dashboard            # web at http://localhost:8080
uv run employees-dashboard --desktop  # desktop window
uv run pytest --cov=employee_cleaning --cov-report=term-missing
```

```{toctree}
:maxdepth: 2
:caption: Contents

workflow
notebooks/01_cleaning_walkthrough
notebooks/02_analysis
api
```
