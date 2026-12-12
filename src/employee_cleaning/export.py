"""Fase 6 — EXPORT + auditoría final."""

import logging
from pathlib import Path

import pandas as pd

from employee_cleaning.clean import PERFORMANCE, standardize_column_names
from employee_cleaning.config import PROCESSED_CSV

logger = logging.getLogger(__name__)

CSV_NAME = PROCESSED_CSV.name
PARQUET_NAME = "employees_clean.parquet"
AUDIT_NAME = "audit_report.json"

# El CSV no guarda tipos: este dict es lo que los recupera al releer (round-trip).
# Parquet sí los guarda (Int64, boolean, datetime, category ordenada) sin dtype=;
# único matiz: el índice y los textos de las categorías vuelven como str en vez
# de string (mismos valores).
CLEAN_DTYPES: dict[str, object] = {
    "employee_id": "string",
    "first_name": "string",
    "last_name": "string",
    "age": "Int64",
    "status": "category",
    "salary": "Float64",
    "phone": "string",  # string: un número perdería ceros a la izquierda
    "performance_score": PERFORMANCE,  # categoría ordenada
    "remote_work": "boolean",
    "department": "category",
    "region": "category",
    "age_imputed": "bool",
}
DATE_COLS = ["join_date"]


def export(df: pd.DataFrame, out_dir: Path) -> dict[str, Path]:
    """Exporta CSV limpio y Parquet a out_dir; nunca escribe sobre el crudo."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {"csv": out_dir / CSV_NAME, "parquet": out_dir / PARQUET_NAME}
    df.to_csv(paths["csv"], index=True, encoding="utf-8")
    df.to_parquet(paths["parquet"])
    logger.info("Exportado %d filas a %s", len(df), ", ".join(map(str, paths.values())))
    return paths


def read_clean_csv(path: Path) -> pd.DataFrame:
    """Relee el CSV exportado recuperando los dtypes del dataset limpio."""
    # dtype="category" directo daría categorías tipo str; el limpio las tiene
    # tipo string (vienen de columnas string), así que string -> category.
    # isinstance: CategoricalDtype(...) == "category" también da True.
    cats = [
        c for c, t in CLEAN_DTYPES.items() if isinstance(t, str) and t == "category"
    ]
    df = pd.read_csv(
        path,
        dtype=CLEAN_DTYPES | dict.fromkeys(cats, "string"),
        parse_dates=DATE_COLS,
        encoding="utf-8",
    )
    return df.astype(dict.fromkeys(cats, "category")).set_index("employee_id")


def audit(raw: pd.DataFrame, clean: pd.DataFrame) -> dict:
    """Resumen final: filas antes/después, descartadas y motivo,
    nulos restantes, dtypes finales, valores imputados."""
    raw = standardize_column_names(raw)
    dropped = raw[~raw["employee_id"].isin(clean.index)]
    # En el crudo el salario es texto: "N/A" no es NA hasta convertirlo.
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
