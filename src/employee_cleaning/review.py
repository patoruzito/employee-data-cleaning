"""Stage 4 — REVIEW: compare before/after and validate the clean dataset."""

import pandas as pd

from employee_cleaning.clean import ALLOWED, standardize_column_names
from employee_cleaning.inspect import profile

AGE_RANGE = (18, 70)


def compare_profiles(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """profile() of the raw vs. the clean data, column by column (dtype, nulls, uniques).

    NaN on one side = the column doesn't exist there (e.g. email was excluded,
    department_region was split into department/region).
    """
    cols = ["dtype", "nulls", "unique"]
    b = profile(standardize_column_names(before))[cols]
    a = profile(after.reset_index())[cols]
    out = b.add_suffix("_before").join(a.add_suffix("_after"), how="outer")
    return out.convert_dtypes()  # the outer join leaves the counts as float


def validate(df: pd.DataFrame) -> list[str]:
    """Return the list of errors; empty = valid dataset."""
    errors = []
    if not df.index.is_unique:
        errors.append(f"employee_id: {df.index.duplicated().sum()} duplicates")

    lo, hi = AGE_RANGE
    bad_age = ~df["age"].between(lo, hi)  # NA counts as invalid
    if bad_age.any():
        errors.append(f"age: {bad_age.sum()} outside [{lo}, {hi}] or NA")

    bad_salary = ~(df["salary"] > 0).fillna(False)
    if bad_salary.any():
        errors.append(f"salary: {bad_salary.sum()} <= 0 or NA")

    future = df["join_date"] > pd.Timestamp.today()
    if future.any():
        errors.append(f"join_date: {future.sum()} future dates")

    for col, allowed in ALLOWED.items():
        extra = set(df[col].dropna().unique()) - allowed
        if extra:
            errors.append(f"{col}: disallowed values {sorted(extra)}")

    if df["remote_work"].dtype != "boolean":
        errors.append(f"remote_work: dtype {df['remote_work'].dtype}, expected boolean")

    bad_phone = df["phone"].notna() & ~df["phone"].str.fullmatch(r"\d{10}").fillna(False)
    if bad_phone.any():
        errors.append(f"phone: {bad_phone.sum()} not in 10-digit format")
    return errors


def assert_valid(df: pd.DataFrame) -> pd.DataFrame:
    """Raise ValueError with every error; if there are none, return df (for .pipe())."""
    if errors := validate(df):
        raise ValueError("Validation failed:\n- " + "\n- ".join(errors))
    return df
