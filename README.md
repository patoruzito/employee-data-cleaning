# employee-data-cleaning

## Estructura

```
employee-data-cleaning/
├── pyproject.toml
├── uv.lock
├── README.md
├── .gitignore
├── .python-version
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
├── tests/
│   ├── conftest.py
│   ├── test_load.py
│   ├── test_clean.py
│   └── test_review.py
└── docs/
    ├── conf.py
    ├── index.md
    ├── workflow.md
    ├── api.md
    └── notebooks/           # symlink o copia del notebook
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
