"""Stage 3 — CLEAN. Each step is DataFrame -> new DataFrame, chainable with .pipe()."""

import logging
import re

import pandas as pd

logger = logging.getLogger(__name__)

NUMERIC_COLS = ["age", "salary"]
DATE_COLS = ["join_date"]
CATEGORICAL_COLS = [
    "status",
    "performance_score",
    "remote_work",
    "department",
    "region",
]
JOIN_DATE_FORMAT = "%m/%d/%Y"  # checked in INSPECT: all M/D/YYYY, 0 NaT

PERFORMANCE = pd.CategoricalDtype(["Poor", "Average", "Good", "Excellent"], ordered=True)
BOOL_MAP = {"true": True, "yes": True, "false": False, "no": False}
# Canonical values: the ones observed in INSPECT (6 departments, 6 regions).
# Used by standardize_categoricals (casing) and review.validate (allowed values).
ALLOWED = {
    "status": {"Active", "Inactive", "Pending"},
    "performance_score": set(PERFORMANCE.categories),
    "department": {"Admin", "Cloud Tech", "DevOps", "Finance", "HR", "Sales"},
    "region": {"California", "Florida", "Illinois", "Nevada", "New York", "Texas"},
}


def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Employee_ID -> employee_id: lowercase, snake_case, no spaces."""
    return df.rename(columns=lambda c: re.sub(r"\W+", "_", c.strip()).lower())


def set_index(df: pd.DataFrame, col: str = "employee_id") -> pd.DataFrame:
    """Use ``employee_id`` as the index; ``ValueError`` on repeated IDs."""
    out = df.set_index(col)
    # Fail if the ID repeats, instead of silently indexing wrong.
    if not out.index.is_unique:
        raise ValueError(f"{col} has duplicate values")
    return out


def coerce_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """to_numeric(errors="coerce"); log how many non-null values were lost.

    With string input, pandas returns nullable types: Int64 (age), Float64 (salary).
    """
    out = df.copy()
    for c in cols:
        converted = pd.to_numeric(df[c], errors="coerce")
        lost = int((converted.isna() & df[c].notna()).sum())
        logger.info("%s: %d non-numeric values -> NA, dtype %s", c, lost, converted.dtype)
        out[c] = converted
    return out


def parse_dates(df: pd.DataFrame, cols: list[str], fmt: str = JOIN_DATE_FORMAT) -> pd.DataFrame:
    """to_datetime with a fixed format; report NaT, future dates and range."""
    out = df.copy()
    today = pd.Timestamp.today().normalize()
    for c in cols:
        parsed = pd.to_datetime(df[c], errors="coerce", format=fmt)
        nat = int((parsed.isna() & df[c].notna()).sum())
        future = int((parsed > today).sum())
        logger.info(
            "%s: %d unparsed (NaT), %d future, range %s .. %s",
            c,
            nat,
            future,
            parsed.min(),
            parsed.max(),
        )
        out[c] = parsed
    return out


def split_department_region(df: pd.DataFrame) -> pd.DataFrame:
    """'Cloud Tech-Texas' -> department='Cloud Tech', region='Texas' (splits on the first '-')."""
    parts = df["department_region"].str.partition("-")
    return df.drop(columns="department_region").assign(department=parts[0], region=parts[2])


def standardize_categoricals(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """strip + collapsed inner whitespace, then to category / boolean.

    Casing: mapped to the canonical value in ALLOWED regardless of case
    ("ACTIVE " -> "Active"). No .str.title(): it would break 'DevOps' and 'HR'.
    Anything not in ALLOWED is kept as is and review.validate() flags it.
    INSPECT found no typos, so there is no mapping dictionary.
    """
    out = df.copy()
    for c in cols:
        s = df[c].str.strip().str.replace(r"\s+", " ", regex=True)
        if c in ALLOWED:
            canonical = {v.lower(): v for v in ALLOWED[c]}
            s = s.str.lower().map(canonical).fillna(s).astype("string")
        if c == "remote_work":
            s = s.str.lower().map(BOOL_MAP).astype("boolean")
        elif c == "performance_score":
            # Unknown -> NA before astype: pandas 4 will raise instead of returning NA.
            s = s.where(s.isin(PERFORMANCE.categories)).astype(PERFORMANCE)
        else:
            s = s.astype("category")
        lost = int((s.isna() & df[c].notna()).sum())
        if lost:
            logger.warning("%s: %d unexpected values -> NA", c, lost)
        out[c] = s
    return out


def handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Missing-value decisions (justified on each line)."""
    # salary: main analysis variable and only ~2% NA -> drop those rows.
    out = df.dropna(subset=["salary"])
    logger.info("salary: %d rows dropped for NA", len(df) - len(out))
    # Categories left without rows are removed: the CSV can't store them and the
    # round-trip would fail. Ordered ones (fixed Poor..Excellent scale) are kept.
    unordered = [
        c for c, t in out.dtypes.items() if isinstance(t, pd.CategoricalDtype) and not t.ordered
    ]
    out = out.assign(**{c: out[c].cat.remove_unused_categories() for c in unordered})

    # age: ~20% NA, dropping would lose a fifth of the dataset -> median + traceable flag.
    median_age = round(out["age"].median())
    out = out.assign(age_imputed=out["age"].isna(), age=out["age"].fillna(median_age))
    logger.info("age: %d imputed with median %d", int(out["age_imputed"].sum()), median_age)

    # email: all placeholders first.last@example.com -> no value, excluded.
    # name: the CSV has no Name column (checked in INSPECT), nothing to drop.
    return out.drop(columns="email")


def clean_phone(df: pd.DataFrame) -> pd.DataFrame:
    """Remove every non-digit and keep the last 10.

    In the raw data they all have a leading '-' (export artifact). If fewer than
    10 digits remain after cleaning the number is truncated -> NA instead of a partial one.
    """
    digits = df["phone"].str.replace(r"\D", "", regex=True).str[-10:]
    phone = digits.where(digits.str.len() == 10, pd.NA)
    logger.info("phone: %d valid, %d -> NA", phone.notna().sum(), phone.isna().sum())
    return df.assign(phone=phone)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Full CLEAN pipeline over the raw output of load_raw()."""
    return (
        df.pipe(standardize_column_names)
        .pipe(set_index)
        .pipe(coerce_numeric, NUMERIC_COLS)
        .pipe(parse_dates, DATE_COLS)
        .pipe(split_department_region)
        .pipe(standardize_categoricals, CATEGORICAL_COLS)
        .pipe(handle_missing)
        .pipe(clean_phone)
    )
