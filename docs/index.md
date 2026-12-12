# Employee data cleaning

Pipeline reproducible que toma el CSV "messy" de empleados de Kaggle
([desolution01/messy-employee-dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset)),
lo limpia, lo valida y lo exporta listo para analizar, con un dashboard que lee el resultado.

- **Entrada:** `data/raw/Messy_Employee_dataset.csv`, con 1020 filas y todo como texto.
- **Salida:** `data/processed/`, con `employees_clean.csv` y `.parquet` (996 filas tipadas) y `audit_report.json`.

## Uso rápido

```bash
uv run clean-employees --input data/raw/Messy_Employee_dataset.csv --output data/processed
uv run employees-dashboard            # web en http://localhost:8080
uv run employees-dashboard --desktop  # ventana de escritorio
uv run pytest --cov=employee_cleaning --cov-report=term-missing
```

```{toctree}
:maxdepth: 2
:caption: Contenido

workflow
notebooks/01_cleaning_walkthrough
api
```
