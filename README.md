<div align="center">

# 🧹 Employee Data Cleaning

**From a messy CSV to validated, typed, analysis-ready data, with an audit trail, tests, docs and a dashboard.**

[![CI](https://github.com/patoruzito/employee-data-cleaning/actions/workflows/ci.yml/badge.svg)](https://github.com/patoruzito/employee-data-cleaning/actions/workflows/ci.yml)
![Coverage](https://img.shields.io/badge/coverage-96%25-brightgreen)
![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow)](LICENSE)

![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![Apache Arrow](https://img.shields.io/badge/Parquet%20%2F%20PyArrow-D22128?logo=apache&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-3F4F75?logo=plotly&logoColor=white)
![NiceGUI](https://img.shields.io/badge/NiceGUI-5898D4?logo=python&logoColor=white)
![Jupyter](https://img.shields.io/badge/Jupyter-F37626?logo=jupyter&logoColor=white)
![pytest](https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white)
![Ruff](https://img.shields.io/badge/Ruff-D7FF64?logo=ruff&logoColor=black)
![uv](https://img.shields.io/badge/uv-DE5FE9?logo=uv&logoColor=white)
![Sphinx](https://img.shields.io/badge/Sphinx-000000?logo=sphinx&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-2088FF?logo=githubactions&logoColor=white)

[📖 Documentation](https://patoruzito.github.io/employee-data-cleaning/) ·
[🔍 Cleaning walkthrough](notebooks/01_cleaning_walkthrough.ipynb) ·
[📊 Data analysis](notebooks/02_analysis.ipynb)

<img src="docs/img/dashboard.png" alt="NiceGUI dashboard with KPIs and Plotly charts" width="820">

</div>

---

## ✨ Highlights

| | |
|---|---|
| 🧱 **Modular pipeline** | Five stages (Load → Inspect → Clean → Review → Export), each in its own module, built from pure `DataFrame → DataFrame` functions chained with `.pipe()`. |
| 🛡️ **Validation gate** | Business rules (unique IDs, age range, salary > 0, allowed categories, phone format) are checked before writing: **if the data doesn't validate, nothing is exported**. |
| 🧾 **Audit trail** | Every run writes `audit_report.json`: rows before/after, dropped rows and why, imputed values, remaining nulls and final dtypes. |
| 🔁 **Type-safe round-trip** | Nullable `Int64` / `Float64` / `boolean`, ordered categories and dates survive both CSV (explicit dtypes on read-back) and Parquet. |
| ✅ **Tested** | 44 tests on hand-written synthetic fixtures (no external data needed), 96% coverage, including UI tests of the dashboard. |
| 📊 **Dashboard** | NiceGUI + Plotly app with filters, KPIs and a "rerun cleaning" button; runs in the browser or as a native desktop window. |
| 📚 **Documented** | Sphinx site with the workflow, API reference generated from docstrings and both notebooks rendered; built with warnings-as-errors in CI. |

## 📈 Results

| | Raw | Clean |
|---|---|---|
| Rows | 1,020 | **996** (24 dropped: no salary) |
| Column types | 12 × text | typed: `Int64`, `Float64`, `datetime`, `category`, `boolean` |
| Missing ages | 211 | 0 (209 imputed with the median and flagged in `age_imputed`) |
| Phones | all negative, variable length | 905 normalized to 10 digits, the rest `NA` |
| Validation errors | — | **0** |

The [analysis notebook](notebooks/02_analysis.ipynb) then explores the clean data with permutation
tests and multiple-comparison correction, and finds that the dataset is synthetic: salaries are
uniform and independent of department, performance or tenure.

## 🏗️ Architecture

```mermaid
flowchart TB
    raw[("Raw CSV · data/raw")] --> load
    inspect["Inspect<br/>column profiling"] -.->|findings drive the rules| clean

    subgraph pipeline["Cleaning pipeline · clean-employees CLI"]
        direction LR
        load["Load<br/>detect encoding + delimiter<br/>explicit string dtypes"]
        clean["Clean<br/>8 pure DataFrame steps<br/>chained with .pipe()"]
        review{"Review<br/>validation rules"}
        export["Export + audit"]
        stop(["Abort:<br/>nothing is written"])
        load --> clean --> review -->|valid| export
        review -.->|invalid| stop
    end

    subgraph outputs["data/processed"]
        direction LR
        csv[("employees_clean.csv")]
        parquet[("employees_clean.parquet")]
        audit[("audit_report.json")]
    end

    subgraph consumers["Consumers"]
        direction LR
        dash["NiceGUI dashboard<br/>web or desktop"]
        nb["Jupyter notebooks<br/>walkthrough + analysis"]
        docs["Sphinx docs<br/>GitHub Pages"]
        nb --> docs
    end

    charts["charts.py · shared Plotly figures"]

    export --> outputs
    csv --> dash & nb
    charts --> dash & nb
```

The dashboard can also rerun the whole pipeline from its "Rerun cleaning" button.

| Module | Role |
|---|---|
| [`config.py`](src/employee_cleaning/config.py) | Paths and the explicit dtypes of the raw CSV |
| [`load.py`](src/employee_cleaning/load.py) | Encoding/delimiter detection and a strict load (fails on unexpected columns) |
| [`inspect.py`](src/employee_cleaning/inspect.py) | `profile()`: dtype, nulls, uniques and examples per column |
| [`clean.py`](src/employee_cleaning/clean.py) | The eight cleaning steps and `clean()`, which chains them |
| [`review.py`](src/employee_cleaning/review.py) | Before/after comparison and validation rules |
| [`export.py`](src/employee_cleaning/export.py) | CSV + Parquet export, typed read-back and audit report |
| [`pipeline.py`](src/employee_cleaning/pipeline.py) | Orchestration and the `clean-employees` CLI |
| [`charts.py`](src/employee_cleaning/charts.py) | Plotly figures shared by the dashboard and the notebooks |
| [`app.py`](src/employee_cleaning/app.py) | NiceGUI dashboard and the `employees-dashboard` CLI |

## 🔧 How it's built

**Stack**

| Area | Tools |
|---|---|
| Data | pandas 3 (nullable dtypes, categoricals), PyArrow / Parquet |
| Visualization & UI | Plotly, NiceGUI (Vue/Quasar + Tailwind), pywebview + Qt for the desktop window |
| Exploration | JupyterLab notebooks, permutation tests with NumPy |
| Quality | pytest + pytest-cov, NiceGUI's user simulation for UI tests, Ruff (lint + format, pandas rules) |
| Docs | Sphinx, MyST-NB (Markdown + notebooks), Furo theme with custom CSS |
| Tooling | uv (dependencies, lockfile, scripts), GitHub Actions |

**Design decisions**

- **Load everything as text, convert on purpose.** pandas silently turns `"007"` into `7` and integer
  columns with nulls into floats; loading with explicit `string` dtypes makes every conversion a
  visible, tested step.
- **Fixed date format** instead of letting pandas guess, which could swap day and month per row.
- **Canonical category matching** instead of `.str.title()` (which would turn `DevOps` into `Devops`);
  unknown values are kept so validation flags them instead of hiding them.
- **Every missing-value decision is justified in writing**: drop (salary, ~2%), impute + flag (age,
  ~20%), drop the column (placeholder emails). See the [workflow docs](docs/workflow.md).
- **Tests don't depend on the real dataset**: fixtures have one deliberate problem per cell.

**Continuous integration**

```mermaid
flowchart LR
    push(["push / pull request"]) --> sync["uv sync"] --> lint["Ruff<br/>lint + format"] --> test["pytest<br/>+ coverage"] --> build["Sphinx build<br/>warnings = errors"]
    build -.->|main branch, DEPLOY_DOCS| pages(["GitHub Pages"])
```

## 🚀 Getting started

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/patoruzito/employee-data-cleaning.git
cd employee-data-cleaning
uv sync --all-groups
```

The raw CSV is not versioned. Download it from Kaggle
([desolution01/messy-employee-dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset)):

```bash
uv run --no-project --with kagglehub python -c \
  'import kagglehub; print(kagglehub.dataset_download("desolution01/messy-employee-dataset"))'
cp <printed-path>/Messy_Employee_dataset.csv data/raw/
```

| Action | Command |
|---|---|
| Run the cleaning | `uv run clean-employees --input data/raw/Messy_Employee_dataset.csv --output data/processed` |
| Web dashboard | `uv run employees-dashboard` → <http://localhost:8080> |
| Desktop dashboard | `uv run employees-dashboard --desktop` |
| Notebooks | `uv run jupyter lab` |
| Tests | `uv run pytest --cov=employee_cleaning` |
| Lint | `uv run ruff check . && uv run ruff format --check .` |
| Docs (live reload) | `uv run --group docs sphinx-autobuild docs docs/_build/html` |

<details>
<summary><b>📁 Project structure</b></summary>

```
employee-data-cleaning/
├── .github/workflows/ci.yml   # lint + tests + docs; publishes the docs to GitHub Pages
├── data/
│   ├── raw/                   # original CSV (not versioned, never modified)
│   └── processed/             # clean outputs (not versioned)
├── notebooks/
│   ├── 01_cleaning_walkthrough.ipynb  # how the data is cleaned
│   └── 02_analysis.ipynb              # what the clean data says
├── src/employee_cleaning/
│   ├── config.py              # paths, dtypes, constants
│   ├── load.py                # stage 1
│   ├── inspect.py             # stage 2 (not to be confused with the standard `inspect` module)
│   ├── clean.py               # stage 3
│   ├── review.py              # stage 4
│   ├── export.py              # stage 5 + audit
│   ├── pipeline.py            # orchestrates the stages + CLI
│   ├── charts.py              # reusable Plotly figures
│   └── app.py                 # NiceGUI dashboard
├── tests/                     # synthetic fixtures (conftest.py), no Kaggle CSV needed
├── docs/                      # Sphinx: workflow, API, notebooks (symlink), custom CSS
├── pyproject.toml
└── uv.lock
```

</details>

<details>
<summary><b>✅ Portfolio checklist</b></summary>

- [x] `data/raw` untouched; everything generated goes to `data/processed`.
- [x] Loading with detected encoding and delimiter (`sniff_file`) and explicit `dtype` (`RAW_DTYPES`).
- [x] Dates with `pd.to_datetime(errors="coerce")` and a fixed format; NaT and future dates are reported.
- [x] Normalized categoricals: `strip`, case-insensitive match against the canonical values and
  conversion to `category`.
- [x] Every decision about missing values is justified in writing.
- [x] Final audit (before/after) exported as `data/processed/audit_report.json`.
- [x] Both notebooks run end to end with Restart & Run All.
- [x] Tests with their own synthetic data, without depending on Kaggle.
- [x] Dashboard working in web and desktop mode.
- [x] Sphinx docs building without warnings (`-W` in CI).

</details>

## 💡 What I learned

- **Silent type casting is the real enemy.** Nothing fails when pandas infers `Phone` as an integer
  or `"007"` as `7`; the data just changes. Explicit dtypes turn those into deliberate decisions.
- **Inspect before deciding.** Profiling showed no typos or duplicates but negative phone numbers
  and a single date format, so the cleaning rules came from the data, not from a recipe.
- **CSV forgets types, Parquet doesn't.** A round-trip-safe CSV needs `dtype=` and `parse_dates=`
  on read-back; Parquet keeps the schema.
- **Validate before exporting, and test small pieces.** Pure functions made every step testable on
  its own, and the validation gate means a bad run can't overwrite good output.
- **Check the distribution before trusting averages.** Group medians looked different until
  permutation tests showed the gaps were noise.

## 🙏 Credits

- Brief: [roadmap.sh — *Clean a CSV with Pandas*](https://roadmap.sh/projects/clean-csv).
- Dataset: [Messy Employee Dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset) (desolution01, Kaggle).
- Reference: *I Cleaned a Messy CSV File Using Pandas* (Towards Data Science).
