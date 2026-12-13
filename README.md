# employee-data-cleaning

[![CI](https://github.com/patoruzito/employee-data-cleaning/actions/workflows/ci.yml/badge.svg)](https://github.com/patoruzito/employee-data-cleaning/actions/workflows/ci.yml)

Reproducible pandas pipeline: it takes a "messy" employee CSV, cleans it, validates it and exports it,
with an audit of the process, a notebook that explains it and a dashboard that shows the result.

**Documentation:** <https://patoruzito.github.io/employee-data-cleaning/>

![Dashboard](docs/img/dashboard.png)

## Structure

```
employee-data-cleaning/
├── pyproject.toml
├── uv.lock
├── README.md
├── .gitignore
├── .python-version
├── .github/workflows/ci.yml # lint + tests + docs; publishes the docs to GitHub Pages
├── data/
│   ├── raw/                 # original CSV (NOT versioned, NOT modified)
│   └── processed/           # clean outputs (NOT versioned)
├── notebooks/
│   ├── 01_cleaning_walkthrough.ipynb  # how the data is cleaned
│   └── 02_analysis.ipynb              # what the clean data says
├── src/
│   └── employee_cleaning/
│       ├── __init__.py
│       ├── config.py        # paths, dtypes, constants
│       ├── load.py          # stage 1
│       ├── inspect.py       # stage 2  (careful: not to be confused with the standard `inspect` module)
│       ├── clean.py         # stage 3
│       ├── review.py        # stage 4
│       ├── export.py        # stage 5 + audit
│       ├── pipeline.py      # orchestrates the 5 stages + CLI
│       ├── charts.py        # reusable Plotly figures
│       └── app.py           # NiceGUI dashboard
├── tests/                   # synthetic data (conftest.py), they don't use the Kaggle CSV
│   ├── conftest.py
│   ├── test_load.py
│   ├── test_clean.py
│   ├── test_review.py
│   ├── test_export.py
│   ├── test_charts.py
│   └── test_app.py
└── docs/
    ├── conf.py
    ├── index.md
    ├── workflow.md
    ├── api.md
    ├── _static/             # custom CSS (justified text, notebook cells)
    ├── img/                 # screenshots for this README
    └── notebooks/           # symlink to ../notebooks
```

## Data

To reproduce the project this file must exist:

```
data/raw/Messy_Employee_dataset.csv
```

The CSV is not versioned (`data/raw/*` is in `.gitignore`), so it has to be downloaded. It is the Kaggle dataset [desolution01/messy-employee-dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset):

```bash
uv run --no-project --with kagglehub python -c \
  'import kagglehub; print(kagglehub.dataset_download("desolution01/messy-employee-dataset"))'
cp <printed-path>/Messy_Employee_dataset.csv data/raw/
```

## Quick commands

| Action | Command |
|---|---|
| Install everything | `uv sync --all-groups` |
| Run the cleaning | `uv run clean-employees --input data/raw/Messy_Employee_dataset.csv --output data/processed` |
| Notebook | `uv run jupyter lab` |
| Tests | `uv run pytest --cov=employee_cleaning` |
| Web dashboard | `uv run employees-dashboard` (opens http://localhost:8080) |
| Desktop dashboard | `uv run employees-dashboard --desktop` |
| Docs | `uv run --group docs sphinx-autobuild docs docs/_build/html` |
| Lint | `uv run ruff check . && uv run ruff format --check .` |

## Portfolio checklist

- [x] `data/raw` untouched; everything generated goes to `data/processed`.
- [x] Loading with detected encoding and delimiter (`sniff_file`) and explicit `dtype` (`RAW_DTYPES`).
- [x] Dates with `pd.to_datetime(errors="coerce")` and a fixed format; NaT and future dates are reported.
- [x] Normalized categoricals: `strip`, case-insensitive match against the canonical values and
  conversion to `category`. No typo mapping is needed: INSPECT found none, and `validate()` flags an
  unknown value.
- [x] Every decision about missing values is justified in writing
  ([docs → Workflow](https://patoruzito.github.io/employee-data-cleaning/workflow.html)).
- [x] Final audit (before/after) exported as `data/processed/audit_report.json`.
- [x] The notebook runs end to end with Restart & Run All.
- [x] Tests with their own synthetic data, without depending on Kaggle.
- [ ] Dashboard working in web mode ✅ and desktop mode (`--desktop` still needs a manual test).
- [x] Sphinx docs building without warnings (`-W` in CI).
- [x] Dashboard screenshot and link to the docs in this README.
- [x] "What I learned" section.

## What I learned

- **Silent type casting.** If pandas infers the types, it converts without warning: `Phone` becomes
  an integer, an ID `"007"` becomes `7` and an integer column with nulls (`Age`) becomes `float64`.
  Nothing fails, but the data changes. That is why everything is loaded as `string` and each
  conversion is done on purpose.
- **Inspect before loading.** Detecting encoding and delimiter from the first bytes, and profiling
  each column (nulls, uniques, examples), avoids assumptions. This dataset was cleaner than expected:
  it had no typos or duplicates, but it did have negative phone numbers and a single date format.
  The cleaning decisions came from that data, not from a recipe.
- **Parquet keeps types; CSV doesn't.** A CSV is text: when reading it back you have to declare
  `dtype=` and `parse_dates=` again (`read_clean_csv`) to recover `Int64`, `boolean`, dates and the
  ordered performance category. Parquet stores the schema, so those types come back on their own.
- **Validate before exporting.** `pipeline.run()` writes nothing if `validate()` finds errors,
  and the pure `DataFrame -> DataFrame` functions made each step testable on its own.

## Credits

- Brief: roadmap.sh — *Clean a CSV with Pandas*.
- Dataset: [Messy Employee Dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset)
  (desolution01, Kaggle).
- Reference: *I Cleaned a Messy CSV File Using Pandas* (Towards Data Science).
