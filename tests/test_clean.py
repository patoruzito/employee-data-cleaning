import pandas as pd
import pytest

from employee_cleaning.clean import (
    CATEGORICAL_COLS,
    DATE_COLS,
    NUMERIC_COLS,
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
from employee_cleaning.review import validate

# Orden del pipeline: cada paso recibe la salida del anterior.
STEPS = [
    (standardize_column_names, ()),
    (set_index, ()),
    (coerce_numeric, (NUMERIC_COLS,)),
    (parse_dates, (DATE_COLS,)),
    (split_department_region, ()),
    (standardize_categoricals, (CATEGORICAL_COLS,)),
    (handle_missing, ()),
    (clean_phone, ()),
]


def run_until(df: pd.DataFrame, step) -> pd.DataFrame:
    """Aplica los pasos anteriores a `step` para tener su entrada real."""
    for fn, args in STEPS:
        if fn is step:
            return df
        df = fn(df, *args)
    raise ValueError(step)


@pytest.mark.parametrize("fn,args", STEPS, ids=[fn.__name__ for fn, _ in STEPS])
def test_steps_do_not_mutate_input(messy_df, fn, args):
    df = run_until(messy_df, fn)
    before = df.copy(deep=True)
    fn(df, *args)
    pd.testing.assert_frame_equal(df, before)


def test_clean_end_to_end_is_valid(messy_df):
    out = clean(messy_df)
    assert list(out.index) == ["007", "009"]  # 008 sin salario -> descartada
    assert validate(out) == []
    assert out.loc["007", "department"] == "Cloud Tech"
    assert out.loc["009", "department"] == "DevOps"  # "DEVOPS" sin romper el caso
    assert out.loc["009", "region"] == "Florida"
    assert out["performance_score"].tolist() == ["Good", "Poor"]
    assert out["remote_work"].tolist() == [True, False]
    assert "email" not in out.columns


def test_column_names():
    df = pd.DataFrame(columns=["Employee_ID", " Join Date "])
    assert list(standardize_column_names(df).columns) == ["employee_id", "join_date"]


def test_set_index_rejects_duplicate_ids():
    with pytest.raises(ValueError):
        set_index(pd.DataFrame({"employee_id": ["a", "a"]}))


def test_salary_na_text_becomes_na(messy_df):
    df = run_until(messy_df, coerce_numeric)
    out = coerce_numeric(df, NUMERIC_COLS)
    assert out["salary"].dtype == "Float64"
    assert out.loc["007", "salary"] == 50000
    assert pd.isna(out.loc["008", "salary"])  # "N/A"


def test_invalid_date_is_nat_not_exception(messy_df):
    df = run_until(messy_df, parse_dates)
    out = parse_dates(df, DATE_COLS)
    assert out.loc["007", "join_date"] == pd.Timestamp("2020-01-15")
    assert pd.isna(out.loc["008", "join_date"])  # "no-date"


def test_other_date_format_is_nat():
    # Formato fijo a propósito: otro formato no se adivina (podría invertir día/mes).
    df = pd.DataFrame({"join_date": ["2020/01/15"]}, dtype="string")
    assert parse_dates(df, ["join_date"])["join_date"].isna().all()


def test_status_spaces_and_case_give_same_value(messy_df):
    df = run_until(messy_df, standardize_categoricals)
    out = standardize_categoricals(df, CATEGORICAL_COLS)
    assert out.loc["007", "status"] == out.loc["008", "status"] == "Active"


def test_unknown_category_is_kept_for_validate_to_flag():
    df = pd.DataFrame({"department": ["Fianance"]}, dtype="string")
    out = standardize_categoricals(df, ["department"])
    assert out["department"].tolist() == ["Fianance"]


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


def test_clean_phone_returns_10_digits(messy_df):
    df = standardize_column_names(messy_df)
    out = clean_phone(df)["phone"]
    assert out.tolist()[:2] == [
        "5551234567",
        "5559876543",
    ]  # "+1 (555)..." y "555.987..."
    assert pd.isna(out.iloc[2])  # "-123": truncado -> NA, no un número parcial


def test_unexpected_score_and_bool_become_na_with_warning(caplog):
    df = pd.DataFrame(
        {"performance_score": ["Great"], "remote_work": ["maybe"]}, dtype="string"
    )
    out = standardize_categoricals(df, ["performance_score", "remote_work"])
    assert out.isna().all().all()
    assert "performance_score: 1 valores fuera de lo esperado" in caplog.text
    assert "remote_work: 1 valores fuera de lo esperado" in caplog.text
