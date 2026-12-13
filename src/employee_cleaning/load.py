import codecs
import csv
import logging
from pathlib import Path

import pandas as pd

from employee_cleaning.config import RAW_DTYPES

logger = logging.getLogger(__name__)

UTF8_BOM = b"\xef\xbb\xbf"


def sniff_file(path: Path, n_bytes: int = 4096) -> dict:
    """Detect the likely encoding and delimiter by reading only the start of the file.

    Returns:
        dict with keys ``encoding`` and ``delimiter``.
    """
    with open(path, "rb") as f:
        head = f.read(n_bytes)

    if head.startswith(UTF8_BOM):
        encoding = "utf-8-sig"
    else:
        try:
            # final=False: doesn't fail if n_bytes cut a multibyte character at the end
            codecs.getincrementaldecoder("utf-8")().decode(head, final=False)
            encoding = "utf-8"
        except UnicodeDecodeError:
            encoding = "latin-1"

    text = head.decode(encoding, errors="ignore")
    delimiter = csv.Sniffer().sniff(text, delimiters=",;\t|").delimiter
    return {"encoding": encoding, "delimiter": delimiter}


def preview(path: Path, nrows: int = 50) -> pd.DataFrame:
    """Load a small sample to check encoding/delimiter/columns."""
    info = sniff_file(path)
    return pd.read_csv(
        path,
        sep=info["delimiter"],
        encoding=info["encoding"],
        nrows=nrows,
        dtype="string",
    )


def load_raw(path: Path) -> pd.DataFrame:
    """Full load with EXPLICIT encoding, separator and dtypes."""
    info = sniff_file(path)
    encoding = info["encoding"]
    try:
        df = pd.read_csv(path, sep=info["delimiter"], encoding=encoding, dtype=RAW_DTYPES)
    except UnicodeDecodeError:
        logger.warning("Failed to decode %s with %s, retrying with latin-1", path, encoding)
        encoding = "latin-1"
        df = pd.read_csv(path, sep=info["delimiter"], encoding=encoding, dtype=RAW_DTYPES)
    logger.info("Loaded %s with encoding=%s, delimiter=%r", path, encoding, info["delimiter"])

    # pandas ignores dtype keys that don't exist: better to fail loudly.
    if set(df.columns) != set(RAW_DTYPES):
        raise ValueError(
            f"Unexpected columns. Missing: {sorted(set(RAW_DTYPES) - set(df.columns))}, "
            f"extra: {sorted(set(df.columns) - set(RAW_DTYPES))}"
        )
    return df
