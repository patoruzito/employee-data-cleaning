"""Hand-written fixtures: the tests don't depend on the Kaggle CSV."""

from pathlib import Path

import pandas as pd
import pytest


@pytest.fixture
def messy_df() -> pd.DataFrame:
    """Raw data as load_raw() leaves it (all string), with one problem per cell.

    - 007: leading zeros in the ID, phone with symbols and +1, lowercase department
      with double spaces.
    - 008: "ACTIVE " vs "  active", date "no-date", salary "N/A" (dropped).
    - 009: missing age (imputed), truncated phone (-> NA), mixed casing.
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
    """messy_df written to CSV, to test the real load (leading zeros, etc.)."""
    path = tmp_path / "messy.csv"
    messy_df.to_csv(path, index=False)
    return path
