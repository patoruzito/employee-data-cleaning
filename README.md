# employee-data-cleaning

[![CI](https://github.com/patoruzito/employee-data-cleaning/actions/workflows/ci.yml/badge.svg)](https://github.com/patoruzito/employee-data-cleaning/actions/workflows/ci.yml)

Pipeline reproducible con pandas: toma un CSV de empleados "messy", lo limpia, lo valida y lo exporta,
con una auditoría del proceso, un notebook que lo explica y un dashboard que muestra el resultado.

**Documentación:** <https://patoruzito.github.io/employee-data-cleaning/>

![Dashboard](docs/img/dashboard.png)

## Estructura

```
employee-data-cleaning/
├── pyproject.toml
├── uv.lock
├── README.md
├── .gitignore
├── .python-version
├── .github/workflows/ci.yml # lint + tests + docs; publica la doc en GitHub Pages
├── data/
│   ├── raw/                 # CSV original (NO se versiona, NO se modifica)
│   └── processed/           # salidas limpias (NO se versiona)
├── notebooks/
│   └── 01_cleaning_walkthrough.ipynb
├── src/
│   └── employee_cleaning/
│       ├── __init__.py
│       ├── config.py        # rutas, dtypes, constantes
│       ├── load.py          # etapa 1
│       ├── inspect.py       # etapa 2  (ojo: no confundir con el módulo estándar `inspect`, ver nota)
│       ├── clean.py         # etapa 3
│       ├── review.py        # etapa 4
│       ├── export.py        # etapa 5 + auditoría
│       ├── pipeline.py      # orquesta las 5 etapas + CLI
│       ├── charts.py        # figuras Plotly reutilizables
│       └── app.py           # dashboard NiceGUI
├── tests/                   # datos sintéticos (conftest.py), no usan el CSV de Kaggle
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
    ├── img/                 # capturas para este README
    └── notebooks/           # symlink a ../notebooks
```

## Datos

Para reproducir el proyecto tiene que existir el archivo:

```
data/raw/Messy_Employee_dataset.csv
```

El CSV no se versiona (`data/raw/*` está en `.gitignore`), así que hay que descargarlo. Es el dataset de Kaggle [desolution01/messy-employee-dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset):

```bash
uv run --no-project --with kagglehub python -c \
  'import kagglehub; print(kagglehub.dataset_download("desolution01/messy-employee-dataset"))'
cp <ruta-impresa>/Messy_Employee_dataset.csv data/raw/
```

## Comandos rápidos

| Acción | Comando |
|---|---|
| Instalar todo | `uv sync --all-groups` |
| Correr la limpieza | `uv run clean-employees --input data/raw/Messy_Employee_dataset.csv --output data/processed` |
| Notebook | `uv run jupyter lab` |
| Tests | `uv run pytest --cov=employee_cleaning` |
| Dashboard web | `uv run employees-dashboard` (abre http://localhost:8080) |
| Dashboard escritorio | `uv run employees-dashboard --desktop` |
| Docs | `uv run --group docs sphinx-autobuild docs docs/_build/html` |
| Lint | `uv run ruff check . && uv run ruff format --check .` |

## Checklist del portfolio

- [x] `data/raw` intacto; todo lo generado va a `data/processed`.
- [x] Carga con encoding y delimitador detectados (`sniff_file`) y `dtype` explícito (`RAW_DTYPES`).
- [x] Fechas con `pd.to_datetime(errors="coerce")` y formato fijo; se reportan los NaT y las fechas futuras.
- [x] Categóricas normalizadas: `strip`, mayúsculas contra los valores canónicos y conversión a
  `category`. No hace falta un mapeo de typos: INSPECT no encontró ninguno, y un valor desconocido lo
  marca `validate()`.
- [x] Cada decisión sobre faltantes está justificada por escrito
  ([docs → Flujo de trabajo](https://patoruzito.github.io/employee-data-cleaning/workflow.html)).
- [x] Auditoría final (antes/después) exportada como `data/processed/audit_report.json`.
- [x] El notebook corre completo con Restart & Run All.
- [x] Tests con datos sintéticos propios, sin depender de Kaggle.
- [ ] Dashboard funcionando en modo web ✅ y escritorio (falta probar `--desktop` a mano).
- [x] Docs de Sphinx compilando sin warnings (`-W` en CI).
- [x] Captura del dashboard y link a la doc en este README.
- [x] Sección "Qué aprendí".

## Qué aprendí

- **Silent type casting.** Si pandas infiere los tipos, convierte sin avisar: `Phone` pasa a entero,
  un ID `"007"` pasa a `7` y una columna de enteros con nulos (`Age`) pasa a `float64`. Nada falla,
  pero el dato cambia. Por eso se carga todo como `string` y cada conversión se hace a propósito.
- **Inspeccionar antes de cargar.** Detectar encoding y delimitador en los primeros bytes, y
  perfilar cada columna (nulos, únicos, ejemplos), evita suposiciones. Este dataset era más limpio de
  lo esperado: no tenía typos ni duplicados, pero sí teléfonos negativos y un formato de fecha único.
  Las decisiones de limpieza salieron de esos datos y no de una receta.
- **Parquet conserva tipos; CSV no.** Un CSV es texto: al releerlo hay que volver a declarar `dtype=`
  y `parse_dates=` (`read_clean_csv`) para recuperar `Int64`, `boolean`, fechas y la categoría
  ordenada de desempeño. Parquet guarda el esquema, así que esos tipos vuelven solos.
- **Validar antes de exportar.** `pipeline.run()` no escribe nada si `validate()` encuentra errores,
  y las funciones puras `DataFrame -> DataFrame` hicieron que cada paso se pudiera testear por separado.

## Créditos

- Enunciado: roadmap.sh — *Clean a CSV with Pandas*.
- Dataset: [Messy Employee Dataset](https://www.kaggle.com/datasets/desolution01/messy-employee-dataset)
  (desolution01, Kaggle).
- Referencia: *I Cleaned a Messy CSV File Using Pandas* (Towards Data Science).
