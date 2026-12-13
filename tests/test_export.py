import json

import pandas as pd

from employee_cleaning.clean import clean
from employee_cleaning.export import audit, export, read_clean_csv
from employee_cleaning.pipeline import main, run


def test_export_round_trip(tmp_path, messy_df):
    df = clean(messy_df)
    paths = export(df, tmp_path / "out")
    pd.testing.assert_frame_equal(read_clean_csv(paths["csv"]), df)
    parquet = pd.read_parquet(paths["parquet"])
    # Parquet: same values and logical types; only string -> str changes (see export.py).
    pd.testing.assert_frame_equal(
        parquet, df, check_dtype=False, check_index_type=False, check_categorical=False
    )
    assert parquet.dtypes.astype(str).equals(df.dtypes.astype(str))
    assert parquet["performance_score"].cat.ordered


def test_audit_reports_dropped_rows_and_imputations(messy_df):
    report = audit(messy_df, clean(messy_df))
    assert report["rows_before"] == 3 and report["rows_after"] == 2
    assert report["rows_dropped"] == {"salary_missing": 1, "other": 0}  # 008: "N/A"
    assert report["imputed"] == {"age": 1}  # 009
    assert report["nulls_remaining"] == {"phone": 1}  # 009: truncated
    assert "email" in report["columns_dropped"]


def test_run_writes_csv_parquet_and_audit(tmp_path, messy_csv):
    raw_text = messy_csv.read_text()
    out = tmp_path / "processed"
    df = run(messy_csv, out)
    assert list(df.index) == ["007", "009"]
    assert json.loads((out / "audit_report.json").read_text())["rows_after"] == 2
    assert (out / "employees_clean.csv").exists()
    assert (out / "employees_clean.parquet").exists()
    assert messy_csv.read_text() == raw_text  # raw data untouched


def test_cli_main(tmp_path, messy_csv, monkeypatch):
    out = tmp_path / "cli"
    argv = ["clean-employees", "--input", str(messy_csv), "--output", str(out)]
    monkeypatch.setattr("sys.argv", argv)
    main()
    assert (out / "audit_report.json").exists()
