import codecs
import csv
import logging
from pathlib import Path

import pandas as pd

from employee_cleaning.config import RAW_DTYPES

logger = logging.getLogger(__name__)

UTF8_BOM = b"\xef\xbb\xbf"


def sniff_file(path: Path, n_bytes: int = 4096) -> dict:
    """Detecta encoding probable y delimitador leyendo solo el inicio del archivo.

    Returns:
        dict con claves ``encoding`` y ``delimiter``.
    """
    with open(path, "rb") as f:
        head = f.read(n_bytes)

    if head.startswith(UTF8_BOM):
        encoding = "utf-8-sig"
    else:
        try:
            # final=False: no falla si n_bytes cortó un carácter multibyte al final
            codecs.getincrementaldecoder("utf-8")().decode(head, final=False)
            encoding = "utf-8"
        except UnicodeDecodeError:
            encoding = "latin-1"

    text = head.decode(encoding, errors="ignore")
    delimiter = csv.Sniffer().sniff(text, delimiters=",;\t|").delimiter
    return {"encoding": encoding, "delimiter": delimiter}


def preview(path: Path, nrows: int = 50) -> pd.DataFrame:
    """Carga una muestra chica para validar encoding/delimitador/columnas."""
    info = sniff_file(path)
    return pd.read_csv(
        path,
        sep=info["delimiter"],
        encoding=info["encoding"],
        nrows=nrows,
        dtype="string",
    )


def load_raw(path: Path) -> pd.DataFrame:
    """Carga completa con encoding, separador y dtypes EXPLÍCITOS."""
    info = sniff_file(path)
    encoding = info["encoding"]
    try:
        df = pd.read_csv(
            path, sep=info["delimiter"], encoding=encoding, dtype=RAW_DTYPES
        )
    except UnicodeDecodeError:
        logger.warning(
            "Fallo decodificando %s con %s, reintento con latin-1", path, encoding
        )
        encoding = "latin-1"
        df = pd.read_csv(
            path, sep=info["delimiter"], encoding=encoding, dtype=RAW_DTYPES
        )
    logger.info(
        "Cargado %s con encoding=%s, delimitador=%r", path, encoding, info["delimiter"]
    )

    # pandas ignora claves de dtype que no existen: mejor fallar fuerte.
    if set(df.columns) != set(RAW_DTYPES):
        raise ValueError(
            f"Columnas inesperadas. Faltan: {sorted(set(RAW_DTYPES) - set(df.columns))}, "
            f"sobran: {sorted(set(df.columns) - set(RAW_DTYPES))}"
        )
    return df
