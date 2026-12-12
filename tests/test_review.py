import pandas as pd

from employee_cleaning.review import assert_valid, compare_profiles, validate


def valid_df(**overrides) -> pd.DataFrame:
    df = pd.DataFrame(
        {
            "employee_id": ["EMP1", "EMP2"],
            "age": pd.array([30, 40], dtype="Int64"),
            "salary": pd.array([1000.0, 2000.0], dtype="Float64"),
            "join_date": pd.to_datetime(["2021-01-01", "2022-01-01"]),
            "status": ["Active", "Pending"],
            "performance_score": ["Good", "Poor"],
            "department": ["HR", "Cloud Tech"],
            "region": ["Texas", "New York"],
            "remote_work": pd.array([True, False], dtype="boolean"),
            "phone": pd.array(["5551234567", None], dtype="string"),
        }
    ).set_index("employee_id")
    for col, values in overrides.items():
        df[col] = values
    return df


def test_valid_df_has_no_errors():
    assert validate(valid_df()) == []
    assert_valid(valid_df())


def test_each_rule_reports_an_error():
    cases = {
        "age": pd.array([17, None], dtype="Int64"),
        "salary": pd.array([0.0, 1.0], dtype="Float64"),
        "join_date": pd.to_datetime(["2999-01-01", "2020-01-01"]),
        "department": ["Fianance", "HR"],
        "phone": pd.array(["123", None], dtype="string"),
        "remote_work": ["yes", "no"],
    }
    for col, values in cases.items():
        errors = validate(valid_df(**{col: values}))
        assert len(errors) == 1 and errors[0].startswith(col), (col, errors)


def test_duplicate_ids_fail():
    df = valid_df()
    df.index = ["EMP1", "EMP1"]
    errors = validate(df)
    assert errors and errors[0].startswith("employee_id")


def test_assert_valid_raises_with_all_errors():
    df = valid_df(
        salary=pd.array([-1.0, 1.0], dtype="Float64"), region=["Mars", "Texas"]
    )
    try:
        assert_valid(df)
    except ValueError as e:
        assert "salary" in str(e) and "region" in str(e)
    else:
        raise AssertionError("debería haber fallado")


def test_compare_profiles_aligns_renamed_columns():
    before = pd.DataFrame(
        {"Employee_ID": ["a", "b"], "Age": ["1", None]}, dtype="string"
    )
    after = pd.DataFrame(
        {"employee_id": ["a", "b"], "age": pd.array([1, 1], dtype="Int64")}
    ).set_index("employee_id")
    out = compare_profiles(before, after)
    assert out.loc["age", "nulls_before"] == 1 and out.loc["age", "nulls_after"] == 0
    assert out.loc["age", "dtype_after"] == "Int64"
