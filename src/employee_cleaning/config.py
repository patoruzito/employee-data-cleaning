"""Project paths and explicit dtypes of the raw CSV."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
#: Original Kaggle CSV (neither versioned nor modified).
RAW_CSV = RAW_DIR / "Messy_Employee_dataset.csv"
#: Clean CSV: written by ``export``, read by the dashboard.
PROCESSED_CSV = PROCESSED_DIR / "employees_clean.csv"

#: Everything as ``string``: conversions are done on purpose in CLEAN.
#: Checked with ``preview()``: the CSV has no ``Name`` column.
RAW_DTYPES: dict[str, str] = {
    "Employee_ID": "string",
    "First_Name": "string",
    "Last_Name": "string",
    "Age": "string",  # clean numbers, but converted in CLEAN
    "Department_Region": "string",
    "Status": "string",
    "Join_Date": "string",  # parsed later with to_datetime
    "Salary": "string",  # may contain junk -> to_numeric in CLEAN
    "Email": "string",
    "Phone": "string",  # never numeric!
    "Performance_Score": "string",
    "Remote_Work": "string",
}
