"""Stage 5 — EXPORT + final audit."""

import logging
from pathlib import Path

import pandas as pd

from employee_cleaning.clean import PERFORMANCE, standardize_column_names
from employee_cleaning.config import PROCESSED_CSV

logger = logging.getLogger(__name__)

CSV_NAME = PROCESSED_CSV.name
PARQUET_NAME = "employees_clean.parquet"
AUDIT_NAME = "audit_report.json"

# CSV doesn't store types: this dict is what recovers them on read-back (round-trip).
# Parquet does store them (Int64, boolean, datetime, ordered category) without dtype=;
# the only nuance: the index and the category labels come back as str instead
# of string (same values).
CLEAN_DTYPES: dict[str, object] = {
    "employee_id": "string",
    "first_name": "string",
    "last_name": "string",
    "age": "Int64",
    "status": "category",
    "salary": "Float64",
    "phone": "string",  # string: a number would lose leading zeros
    "performance_score": PERFORMANCE,  # ordered category
    "remote_work": "boolean",
    "department": "category",
    "region": "category",
    "age_imputed": "bool",
}
DATE_COLS = ["join_date"]


def export(df: pd.DataFrame, out_dir: Path) -> dict[str, Path]:
    """Export the clean CSV and Parquet to out_dir; never writes over the raw data."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {"csv": out_dir / CSV_NAME, "parquet": out_dir / PARQUET_NAME}
    df.to_csv(paths["csv"], index=True, encoding="utf-8")
    df.to_parquet(paths["parquet"])
    logger.info("Exported %d rows to %s", len(df), ", ".join(map(str, paths.values())))
    return paths


def read_clean_csv(path: Path) -> pd.DataFrame:
    """Read the exported CSV back, recovering the dtypes of the clean dataset."""
    # dtype="category" directly would give str categories; the clean data has them
    # as string (they come from string columns), so string -> category.
    # isinstance: CategoricalDtype(...) == "category" is also True.
    cats = [c for c, t in CLEAN_DTYPES.items() if isinstance(t, str) and t == "category"]
    df = pd.read_csv(
        path,
        dtype=CLEAN_DTYPES | dict.fromkeys(cats, "string"),
        parse_dates=DATE_COLS,
        encoding="utf-8",
    )
    return df.astype(dict.fromkeys(cats, "category")).set_index("employee_id")


def audit(raw: pd.DataFrame, clean: pd.DataFrame) -> dict:
    """Final summary: rows before/after, dropped rows and why,
    remaining nulls, final dtypes, imputed values."""
    raw = standardize_column_names(raw)
    dropped = raw[~raw["employee_id"].isin(clean.index)]
    # In the raw data salary is text: "N/A" isn't NA until converted.
    salary_missing = int(pd.to_numeric(dropped["salary"], errors="coerce").isna().sum())
    return {
        "rows_before": len(raw),
        "rows_after": len(clean),
        "rows_dropped": {
            "salary_missing": salary_missing,
            "other": len(dropped) - salary_missing,
        },
        "columns_dropped": sorted(set(raw.columns) - set(clean.reset_index().columns)),
        "nulls_remaining": {c: int(n) for c, n in clean.isna().sum().items() if n},
        "dtypes": {c: str(t) for c, t in clean.dtypes.items()},
        "imputed": {"age": int(clean["age_imputed"].sum())},
    }
