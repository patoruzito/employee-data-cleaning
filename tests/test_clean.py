import pandas as pd
import pytest

from employee_cleaning.clean import (
    CATEGORICAL_COLS,
    clean,
    clean_phone,
    coerce_numeric,
    handle_missing,
    parse_dates,
    set_index,
    split_department_region,
    standardize_categoricals,
    standardize_column_names,
)


def raw(**overrides) -> pd.DataFrame:
    row = {
        "Employee_ID": "EMP1",
        "First_Name": "Bob",
        "Last_Name": "Davis",
        "Age": "30",
        "Department_Region": "Cloud Tech-Texas",
        "Status": " Active ",
        "Join_Date": "4/2/2021",
        "Salary": "100.5",
        "Email": "bob.davis@example.com",
        "Phone": "-123",
        "Performance_Score": "Good",
        "Remote_Work": "TRUE",
    }
    rows = [row | {"Employee_ID": "EMP2", "Age": None}, row | overrides]
    return pd.DataFrame(rows, dtype="string")


def test_clean_end_to_end_does_not_mutate_input():
    df = raw()
    out = clean(df)
    assert df.columns[0] == "Employee_ID"  # original intacto
    assert out.loc["EMP1", "department"] == "Cloud Tech"
    assert out.loc["EMP1", "region"] == "Texas"
    assert out.loc["EMP1", "status"] == "Active"
    assert out["remote_work"].dtype == "boolean"
    assert out["performance_score"].cat.ordered
    assert "email" not in out.columns
    assert out["phone"].isna().all()  # "-123": truncado -> NA
    assert out.loc["EMP2", "age_imputed"] and not out.loc["EMP1", "age_imputed"]


def test_column_names():
    df = pd.DataFrame(columns=["Employee_ID", "Join Date"])
    assert list(standardize_column_names(df).columns) == ["employee_id", "join_date"]


def test_set_index_rejects_duplicate_ids():
    with pytest.raises(ValueError):
        set_index(pd.DataFrame({"employee_id": ["a", "a"]}))


def test_coerce_numeric_garbage_becomes_na():
    df = pd.DataFrame({"salary": ["1.5", "abc", None]}, dtype="string")
    out = coerce_numeric(df, ["salary"])
    assert out["salary"].dtype == "Float64"
    assert out["salary"].isna().tolist() == [False, True, True]


def test_parse_dates_bad_value_is_nat():
    df = pd.DataFrame({"join_date": ["12/7/2023", "2023-13-01"]}, dtype="string")
    out = parse_dates(df, ["join_date"])
    assert out["join_date"].iloc[0] == pd.Timestamp("2023-12-07")
    assert pd.isna(out["join_date"].iloc[1])


def test_categoricals_collapse_spaces_and_map_bools():
    df = split_department_region(
        pd.DataFrame(
            {
                "status": ["  Active  "],
                "performance_score": ["Poor"],
                "remote_work": ["no"],
                "department_region": ["Cloud   Tech-Texas"],
            },
            dtype="string",
        )
    )
    out = standardize_categoricals(df, CATEGORICAL_COLS)
    assert out.loc[0, "department"] == "Cloud Tech"
    assert out["remote_work"].tolist() == [False]


def test_handle_missing_drops_salary_na_imputes_age():
    df = pd.DataFrame(
        {
            "salary": [1.0, None, 2.0],
            "age": pd.array([20, 30, None], dtype="Int64"),
            "email": ["x", "y", "z"],
        }
    )
    out = handle_missing(df)
    assert len(out) == 2
    assert out["age"].tolist() == [20, 20]  # mediana de lo que queda tras descartar
    assert out["age_imputed"].tolist() == [False, True]
    assert "email" not in out.columns


def test_clean_phone_keeps_last_10_digits_or_na():
    df = pd.DataFrame(
        {
            "phone": pd.array(
                ["-5551234567", "(1) 555-123-4567", "-123", None], dtype="string"
            )
        }
    )
    out = clean_phone(df)["phone"]
    assert out.tolist()[:2] == ["5551234567", "5551234567"]
    assert out.iloc[2:].isna().all()
