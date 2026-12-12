import argparse
import json
import logging
from pathlib import Path

import pandas as pd

from employee_cleaning.clean import clean as clean_df
from employee_cleaning.config import PROCESSED_DIR, RAW_CSV
from employee_cleaning.export import AUDIT_NAME, audit, export
from employee_cleaning.load import load_raw
from employee_cleaning.review import assert_valid


def run(raw_path: Path, out_dir: Path) -> pd.DataFrame:
    """LOAD -> CLEAN -> REVIEW -> EXPORT, y guarda el reporte de auditoría."""
    raw = load_raw(raw_path)
    # assert_valid corta antes de exportar si algo no cumple las reglas de REVIEW.
    clean = raw.pipe(clean_df).pipe(assert_valid)
    export(clean, out_dir)
    (out_dir / AUDIT_NAME).write_text(
        json.dumps(audit(raw, clean), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return clean


def main() -> None:
    """CLI ``clean-employees``: ``--input`` CSV crudo, ``--output`` carpeta de salida."""
    parser = argparse.ArgumentParser(description="Limpia el dataset de empleados.")
    parser.add_argument("--input", type=Path, default=RAW_CSV, help="CSV crudo")
    parser.add_argument(
        "--output", type=Path, default=PROCESSED_DIR, help="carpeta de salida"
    )
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(levelname)s %(name)s: %(message)s"
    )
    run(args.input, args.output)
