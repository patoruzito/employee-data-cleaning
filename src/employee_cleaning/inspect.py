# Ojo: se importa como employee_cleaning.inspect; no correr este archivo directo
# (python inspect.py) porque taparía el módulo estándar `inspect`.
import pandas as pd


def profile(df: pd.DataFrame, n_examples: int = 3) -> pd.DataFrame:
    """Una fila por columna: dtype, nulos, % nulos, únicos, ejemplo de valores."""
    nulls = df.isna().sum()
    return pd.DataFrame(
        {
            "dtype": df.dtypes.astype(str),
            "nulls": nulls,
            "pct_nulls": (nulls / len(df) * 100).round(2) if len(df) else 0.0,
            "unique": df.nunique(),
            "examples": [
                list(df[c].dropna().unique()[:n_examples]) for c in df.columns
            ],
        }
    )
