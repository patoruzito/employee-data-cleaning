# Workflow

The pipeline has 5 stages, each in its own module. `pipeline.run()` chains them
and is what the `clean-employees` command runs.

```text
LOAD ──▶ INSPECT ──▶ CLEAN ──▶ REVIEW ──▶ EXPORT
load.py  inspect.py  clean.py  review.py  export.py
```

The transformations are pure `DataFrame -> DataFrame` functions: they don't modify their input and
return a new DataFrame. That is why they can be chained with `.pipe()` and tested separately.

## 1. Load

`sniff_file()` detects the encoding (UTF-8, UTF-8 with BOM or latin-1) and the delimiter by reading
only the first bytes. `load_raw()` loads **every column as `string`**, using the explicit
`RAW_DTYPES` dict.

Why everything as text? If pandas infers the types, it converts silently: `Phone` becomes an integer
(losing the format and leading zeros), an ID `"007"` becomes `7` and `Age` becomes float because it
has nulls. Loading everything as text, each conversion is done on purpose in CLEAN.

If the file doesn't have exactly the expected columns, `load_raw()` fails. That way no column is
lost silently.

## 2. Inspect

`profile()` builds one row per column with dtype, nulls, % nulls, unique values and examples.
These were the findings on the real dataset:

- No duplicate IDs, no extra whitespace, no `Name` column.
- `Age`: ~20.7% nulls, with only 4 distinct values (25/30/35/40).
- `Salary`: 24 nulls.
- `Join_Date`: always in `M/D/YYYY` format.
- `Department_Region`: combines 6 departments and 6 regions in a single column.
- `Phone`: every value is negative, an artifact of the export.
- `Email`: placeholders like `first.last@example.com`.

## 3. Clean

| Step | What it does |
|---|---|
| `standardize_column_names` | `Employee_ID` → `employee_id` (snake_case) |
| `set_index` | `employee_id` becomes the index; fails on duplicates |
| `coerce_numeric` | `age` → `Int64`, `salary` → `Float64` (nullable types); logs how many values were lost |
| `parse_dates` | `join_date` with the fixed format `%m/%d/%Y`; logs NaT and future dates |
| `split_department_region` | `"Cloud Tech-Texas"` → `department` + `region` |
| `standardize_categoricals` | strips whitespace, normalizes case against the canonical values and converts to `category`; `performance_score` is **ordered**; `remote_work` → `boolean` |
| `handle_missing` | decisions about missing values (see below) |
| `clean_phone` | keeps only digits and the last 10; if fewer remain, NA |

Some design decisions:

- **Fixed date format**, instead of letting pandas guess it: if it guesses, it could read day and
  month swapped in some rows.
- **No `.str.title()`**: it would turn `DevOps` into `Devops` and `HR` into `Hr`. Instead, each value
  is compared case-insensitively against the list of canonical values (`ALLOWED`). An unknown value
  is kept as is, so validation flags it instead of hiding it.

### Missing values: decisions

| Column | Decision | Rationale |
|---|---|---|
| `salary` | drop rows without a salary | 24 rows (~2%) and it is the main analysis variable |
| `age` | impute with the median + `age_imputed` column | ~20% nulls: dropping them would lose a fifth of the dataset; the flag makes clear which ages are real |
| `email` | drop the column | placeholders that carry no information |
| `phone` | NA if 10 digits don't remain | an NA is better than a partial number |
| `name` | — | the CSV has no such column |

## 4. Review

- `compare_profiles()` compares `profile()` before and after (dtypes, nulls and uniques).
- `validate()` returns the list of errors and `assert_valid()` raises an exception with all of them.

The validated rules are:

- unique `employee_id`;
- `age` between 18 and 70;
- `salary > 0`;
- `join_date` not in the future;
- categoricals with allowed values only;
- boolean `remote_work`;
- phone NA or 10 digits.

`pipeline.run()` calls `assert_valid()` before exporting: **if something doesn't validate, nothing
is exported**.

## 5. Export + audit

`export()` writes `employees_clean.csv` (with `employee_id` as the index, in UTF-8) and
`employees_clean.parquet`. `audit()` summarizes the process in `audit_report.json`:

- rows: 1020 → 996, with 24 dropped for missing salary;
- dropped columns: `department_region` (split in two) and `email`;
- remaining nulls: 91 in `phone`;
- 209 imputed ages;
- the final dtypes.

### CSV vs. Parquet

CSV **doesn't store types**: when read back, everything returns as text or an inferred number. To
make the export *round-trip safe*, `read_clean_csv()` reads it back with explicit `dtype=` and
`parse_dates=`, and the result is identical to the clean DataFrame. This includes the ordered
performance category.

Parquet **does store the types** (`Int64`, `boolean`, `datetime`, ordered categories) without help.
The only nuance is that the index and the category labels come back as `str` instead of `string`,
with the same values.

## Dashboard

`app.py` (NiceGUI) reads the clean CSV with `read_clean_csv()` and uses the same figures as the
notebook (`charts.py`). It has filters by department and region, KPIs (employees, median salary and
% remote) and a button to rerun the cleaning.
