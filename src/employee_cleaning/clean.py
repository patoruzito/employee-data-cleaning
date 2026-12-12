import pandas as pd


def clean_age(s: pd.Series) -> pd.Series:
    """String -> Int64. Los NA (~20.7%) se dejan: imputar inventaría edades."""
    return pd.to_numeric(s, errors="coerce").astype("Int64")


def clean_phone(s: pd.Series) -> pd.Series:
    """Sigue string; lo que no son 10 dígitos pasa a NA.

    En el CSV crudo todos son negativos y de 8-11 caracteres (basura de export),
    así que hoy la columna queda entera en NA.
    """
    return s.where(s.str.fullmatch(r"\d{10}"), pd.NA)
