import pandas as pd
import pytest

from employee_cleaning.load import load_raw, preview, sniff_file


def test_load_raw_keeps_leading_zeros(messy_csv):
    assert pd.read_csv(messy_csv)["Employee_ID"].iloc[0] == 7  # silent cast without dtype
    df = load_raw(messy_csv)
    assert df["Employee_ID"].iloc[0] == "007"
    assert (df.dtypes == "string").all()


def test_sniff_detects_delimiter_and_bom(tmp_path):
    path = tmp_path / "semicolon.csv"
    path.write_bytes(b"\xef\xbb\xbfa;b\n1;2\n")
    assert sniff_file(path) == {"encoding": "utf-8-sig", "delimiter": ";"}


def test_sniff_falls_back_to_latin1(tmp_path):
    path = tmp_path / "latin.csv"
    path.write_bytes("a,b\nJosé,Peña\n".encode("latin-1"))
    assert sniff_file(path)["encoding"] == "latin-1"


def test_preview_reads_only_nrows(messy_csv):
    assert len(preview(messy_csv, nrows=2)) == 2


def test_load_raw_fails_on_unexpected_columns(tmp_path):
    path = tmp_path / "other.csv"
    path.write_text("x,y\n1,2\n")
    with pytest.raises(ValueError, match="Unexpected columns"):
        load_raw(path)


def test_load_raw_retries_latin1_when_bad_bytes_are_past_the_sniff(tmp_path, messy_df):
    # sniff_file reads 4096 bytes: if the latin-1 character comes later, it says utf-8
    # and the full load has to fall back to the retry.
    filler = pd.concat([messy_df] * 60, ignore_index=True)
    late = messy_df.head(1).assign(First_Name="José")
    path = tmp_path / "late_latin1.csv"
    pd.concat([filler, late]).to_csv(path, index=False, encoding="latin-1")
    assert sniff_file(path)["encoding"] == "utf-8"
    df = load_raw(path)
    assert df["First_Name"].iloc[-1] == "José"
