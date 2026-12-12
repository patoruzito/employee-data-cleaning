"""Rutas del proyecto y dtypes explícitos del CSV crudo."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
#: CSV original de Kaggle (no se versiona ni se modifica).
RAW_CSV = RAW_DIR / "Messy_Employee_dataset.csv"
#: CSV limpio: lo escribe ``export``, lo lee el dashboard.
PROCESSED_CSV = PROCESSED_DIR / "employees_clean.csv"

#: Todo como ``string``: las conversiones se hacen a propósito en CLEAN.
#: Verificado con ``preview()``: el CSV no trae columna ``Name``.
RAW_DTYPES: dict[str, str] = {
    "Employee_ID": "string",
    "First_Name": "string",
    "Last_Name": "string",
    "Age": "string",  # numérica limpia, pero se convierte en CLEAN
    "Department_Region": "string",
    "Status": "string",
    "Join_Date": "string",  # se parsea después con to_datetime
    "Salary": "string",  # puede traer basura -> to_numeric en CLEAN
    "Email": "string",
    "Phone": "string",  # ¡nunca numérico!
    "Performance_Score": "string",
    "Remote_Work": "string",
}
