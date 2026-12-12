"""Fase 4 — CLEAN. Cada paso es DataFrame -> DataFrame nuevo, encadenable con .pipe()."""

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
JOIN_DATE_FORMAT = "%m/%d/%Y"  # verificado en INSPECT: todas M/D/YYYY, 0 NaT

PERFORMANCE = pd.CategoricalDtype(
    ["Poor", "Average", "Good", "Excellent"], ordered=True
)
BOOL_MAP = {"true": True, "yes": True, "false": False, "no": False}
# Valores canónicos: los observados en INSPECT (6 deptos, 6 regiones).
# Los usa standardize_categoricals (mayúsculas) y review.validate (permitidos).
ALLOWED = {
    "status": {"Active", "Inactive", "Pending"},
    "performance_score": set(PERFORMANCE.categories),
    "department": {"Admin", "Cloud Tech", "DevOps", "Finance", "HR", "Sales"},
    "region": {"California", "Florida", "Illinois", "Nevada", "New York", "Texas"},
}


def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Employee_ID -> employee_id: minúsculas, snake_case, sin espacios."""
    return df.rename(columns=lambda c: re.sub(r"\W+", "_", c.strip()).lower())


def set_index(df: pd.DataFrame, col: str = "employee_id") -> pd.DataFrame:
    """Usa ``employee_id`` como índice; ``ValueError`` si hay IDs repetidos."""
    out = df.set_index(col)
    # Falla si el ID se repite, en vez de indexar mal en silencio.
    if not out.index.is_unique:
        raise ValueError(f"{col} tiene valores duplicados")
    return out


def coerce_numeric(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """to_numeric(errors="coerce"); loguea cuántos no-nulos se perdieron.

    Con entrada string, pandas devuelve tipos nullable: Int64 (age), Float64 (salary).
    """
    out = df.copy()
    for c in cols:
        converted = pd.to_numeric(df[c], errors="coerce")
        lost = int((converted.isna() & df[c].notna()).sum())
        logger.info(
            "%s: %d valores no numéricos -> NA, dtype %s", c, lost, converted.dtype
        )
        out[c] = converted
    return out


def parse_dates(
    df: pd.DataFrame, cols: list[str], fmt: str = JOIN_DATE_FORMAT
) -> pd.DataFrame:
    """to_datetime con formato fijo; reporta NaT, fechas futuras y rango."""
    out = df.copy()
    today = pd.Timestamp.today().normalize()
    for c in cols:
        parsed = pd.to_datetime(df[c], errors="coerce", format=fmt)
        nat = int((parsed.isna() & df[c].notna()).sum())
        future = int((parsed > today).sum())
        logger.info(
            "%s: %d sin parsear (NaT), %d futuras, rango %s .. %s",
            c,
            nat,
            future,
            parsed.min(),
            parsed.max(),
        )
        out[c] = parsed
    return out


def split_department_region(df: pd.DataFrame) -> pd.DataFrame:
    """'Cloud Tech-Texas' -> department='Cloud Tech', region='Texas' (corta en el primer '-')."""
    parts = df["department_region"].str.partition("-")
    return df.drop(columns="department_region").assign(
        department=parts[0], region=parts[2]
    )


def standardize_categoricals(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    """strip + espacios internos colapsados, y a category / boolean.

    Mayúsculas: se mapea al valor canónico de ALLOWED sin importar el caso
    ("ACTIVE " -> "Active"). Sin .str.title(): rompería 'DevOps' y 'HR'.
    Lo que no está en ALLOWED queda tal cual y review.validate() lo marca.
    INSPECT no encontró typos, así que no hay diccionario de mapeo.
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
            # Desconocidos -> NA antes del astype: pandas 4 va a lanzar en vez de NA.
            s = s.where(s.isin(PERFORMANCE.categories)).astype(PERFORMANCE)
        else:
            s = s.astype("category")
        lost = int((s.isna() & df[c].notna()).sum())
        if lost:
            logger.warning("%s: %d valores fuera de lo esperado -> NA", c, lost)
        out[c] = s
    return out


def handle_missing(df: pd.DataFrame) -> pd.DataFrame:
    """Decisiones de faltantes (justificadas en cada línea)."""
    # salary: variable de análisis principal y solo ~2% NA -> descartar esas filas.
    out = df.dropna(subset=["salary"])
    logger.info("salary: %d filas descartadas por NA", len(df) - len(out))
    # Categorías que quedaron sin filas se sacan: el CSV no puede guardarlas y el
    # round-trip fallaría. Las ordenadas (escala fija Poor..Excellent) se mantienen.
    unordered = [
        c
        for c, t in out.dtypes.items()
        if isinstance(t, pd.CategoricalDtype) and not t.ordered
    ]
    out = out.assign(**{c: out[c].cat.remove_unused_categories() for c in unordered})

    # age: ~20% NA, descartar perdería un quinto del dataset -> mediana + flag trazable.
    median_age = round(out["age"].median())
    out = out.assign(age_imputed=out["age"].isna(), age=out["age"].fillna(median_age))
    logger.info(
        "age: %d imputadas con mediana %d", int(out["age_imputed"].sum()), median_age
    )

    # email: todos placeholders first.last@example.com -> no aporta, se excluye.
    # name: el CSV no trae columna Name (verificado en INSPECT), nada que eliminar.
    return out.drop(columns="email")


def clean_phone(df: pd.DataFrame) -> pd.DataFrame:
    """Quita todo lo que no sea dígito y conserva los últimos 10.

    En el crudo todos traen un '-' adelante (artefacto de export). Si tras limpiar
    quedan menos de 10 dígitos el número está truncado -> NA en vez de uno parcial.
    """
    digits = df["phone"].str.replace(r"\D", "", regex=True).str[-10:]
    phone = digits.where(digits.str.len() == 10, pd.NA)
    logger.info("phone: %d válidos, %d -> NA", phone.notna().sum(), phone.isna().sum())
    return df.assign(phone=phone)


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline completo (fases 4-5) sobre el crudo de load_raw()."""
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
