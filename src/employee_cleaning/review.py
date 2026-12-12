"""Fase 5 — REVIEW: comparar antes/después y validar el dataset limpio."""

import pandas as pd

from employee_cleaning.clean import standardize_column_names
from employee_cleaning.inspect import profile

AGE_RANGE = (18, 70)
# Conjuntos permitidos: los valores observados en INSPECT (6 deptos, 6 regiones).
ALLOWED = {
    "status": {"Active", "Inactive", "Pending"},
    "performance_score": {"Poor", "Average", "Good", "Excellent"},
    "department": {"Admin", "Cloud Tech", "DevOps", "Finance", "HR", "Sales"},
    "region": {"California", "Florida", "Illinois", "Nevada", "New York", "Texas"},
}


def compare_profiles(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """profile() del crudo vs. del limpio, columna a columna (dtype, nulos, únicos).

    NaN en un lado = la columna no existe ahí (p. ej. email se excluyó,
    department_region se partió en department/region).
    """
    cols = ["dtype", "nulls", "unique"]
    b = profile(standardize_column_names(before))[cols]
    a = profile(after.reset_index())[cols]
    out = b.add_suffix("_before").join(a.add_suffix("_after"), how="outer")
    return out.convert_dtypes()  # el outer join deja los conteos como float


def validate(df: pd.DataFrame) -> list[str]:
    """Devuelve la lista de errores; vacía = dataset válido."""
    errors = []
    if not df.index.is_unique:
        errors.append(f"employee_id: {df.index.duplicated().sum()} duplicados")

    lo, hi = AGE_RANGE
    bad_age = ~df["age"].between(lo, hi)  # NA cuenta como inválido
    if bad_age.any():
        errors.append(f"age: {bad_age.sum()} fuera de [{lo}, {hi}] o NA")

    bad_salary = ~(df["salary"] > 0).fillna(False)
    if bad_salary.any():
        errors.append(f"salary: {bad_salary.sum()} <= 0 o NA")

    future = df["join_date"] > pd.Timestamp.today()
    if future.any():
        errors.append(f"join_date: {future.sum()} fechas futuras")

    for col, allowed in ALLOWED.items():
        extra = set(df[col].dropna().unique()) - allowed
        if extra:
            errors.append(f"{col}: valores no permitidos {sorted(extra)}")

    if df["remote_work"].dtype != "boolean":
        errors.append(
            f"remote_work: dtype {df['remote_work'].dtype}, se esperaba boolean"
        )

    bad_phone = df["phone"].notna() & ~df["phone"].str.fullmatch(r"\d{10}").fillna(
        False
    )
    if bad_phone.any():
        errors.append(f"phone: {bad_phone.sum()} sin formato de 10 dígitos")
    return errors


def assert_valid(df: pd.DataFrame) -> pd.DataFrame:
    """Lanza ValueError con todos los errores; si no hay, devuelve df (para .pipe())."""
    if errors := validate(df):
        raise ValueError("Validación fallida:\n- " + "\n- ".join(errors))
    return df
