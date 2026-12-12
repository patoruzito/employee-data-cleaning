"""Fixtures escritos a mano: los tests no dependen del CSV de Kaggle."""

from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def messy_df() -> pd.DataFrame:
    """Crudo como lo deja load_raw() (todo string), con un problema por celda.

    - 007: ceros a la izquierda en el ID, teléfono con símbolos y +1, depto en minúsculas
      con espacios dobles.
    - 008: "ACTIVE " vs "  active", fecha "no-date", salario "N/A" (se descarta).
    - 009: edad faltante (se imputa), teléfono truncado (-> NA), mayúsculas mezcladas.
    """
    return pd.DataFrame(
        {
            "Employee_ID": ["007", "008", "009"],
            "First_Name": ["Bob", "Alice", "Eva"],
            "Last_Name": ["Davis", "Jones", "Smith"],
            "Age": ["30", "25", None],
            "Department_Region": [
                "  cloud   tech-Texas",
                "HR-New York",
                "DEVOPS-florida",
            ],
            "Status": ["  active", "ACTIVE ", "Pending"],
            "Join_Date": ["1/15/2020", "no-date", "12/31/2021"],
            "Salary": ["50000", "N/A", "61000.5"],
            "Email": [
                "bob.davis@example.com",
                "alice.jones@example.com",
                "eva.smith@example.com",
            ],
            "Phone": ["+1 (555) 123-4567", "555.987.6543", "-123"],
            "Performance_Score": ["good", "Excellent", " POOR "],
            "Remote_Work": ["Yes", "FALSE", "no"],
        },
        dtype="string",
    )


@pytest.fixture
def messy_csv(tmp_path, messy_df) -> Path:
    """messy_df escrito a CSV, para probar la carga real (ceros a la izquierda, etc.)."""
    path = tmp_path / "messy.csv"
    messy_df.to_csv(path, index=False)
    return path
