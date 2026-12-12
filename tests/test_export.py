import json

import pandas as pd
from test_clean import raw

from employee_cleaning.clean import clean
from employee_cleaning.export import audit, export, read_clean_csv
from employee_cleaning.pipeline import run


def test_export_round_trip(tmp_path):
    df = clean(raw())
    paths = export(df, tmp_path / "out")
    pd.testing.assert_frame_equal(read_clean_csv(paths["csv"]), df)
    parquet = pd.read_parquet(paths["parquet"])
    # Parquet: mismos valores y tipos lógicos; solo cambia string -> str (ver export.py).
    pd.testing.assert_frame_equal(
        parquet, df, check_dtype=False, check_index_type=False, check_categorical=False
    )
    assert parquet.dtypes.astype(str).equals(df.dtypes.astype(str))
    assert parquet["performance_score"].cat.ordered


def test_audit_reports_dropped_rows_and_imputations():
    # EMP2 sin edad (se imputa), EMP3 sin salario (se descarta)
    r = pd.concat([raw(), raw(Employee_ID="EMP3", Salary=None).iloc[[1]]])
    report = audit(r, clean(r))
    assert report["rows_before"] == 3 and report["rows_after"] == 2
    assert report["rows_dropped"] == {"salary_missing": 1, "other": 0}
    assert report["imputed"] == {"age": 1}
    assert "email" in report["columns_dropped"]


def test_run_writes_csv_parquet_and_audit(tmp_path):
    src = tmp_path / "raw.csv"
    raw().to_csv(src, index=False)
    out = tmp_path / "processed"
    df = run(src, out)
    assert len(df) == 2
    assert json.loads((out / "audit_report.json").read_text())["rows_after"] == 2
    assert (out / "employees_clean.csv").exists()
    assert (out / "employees_clean.parquet").exists()
    assert src.read_text() == raw().to_csv(index=False)  # crudo intacto
