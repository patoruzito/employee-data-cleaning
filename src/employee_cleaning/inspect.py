# Careful: import it as employee_cleaning.inspect; don't run this file directly
# (python inspect.py) because it would shadow the standard `inspect` module.
import pandas as pd


def profile(df: pd.DataFrame, n_examples: int = 3) -> pd.DataFrame:
    """One row per column: dtype, nulls, % nulls, uniques, example values."""
    nulls = df.isna().sum()
    return pd.DataFrame(
        {
            "dtype": df.dtypes.astype(str),
            "nulls": nulls,
            "pct_nulls": (nulls / len(df) * 100).round(2) if len(df) else 0.0,
            "unique": df.nunique(),
            "examples": [list(df[c].dropna().unique()[:n_examples]) for c in df.columns],
        }
    )
