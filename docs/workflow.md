# Flujo de trabajo

El pipeline tiene 5 etapas, cada una en su propio módulo. `pipeline.run()` las encadena
y es lo que ejecuta el comando `clean-employees`.

```text
LOAD ──▶ INSPECT ──▶ CLEAN ──▶ REVIEW ──▶ EXPORT
load.py  inspect.py  clean.py  review.py  export.py
```

Las transformaciones son funciones puras `DataFrame -> DataFrame`: no modifican la entrada y
devuelven un DataFrame nuevo. Por eso se pueden encadenar con `.pipe()` y testear por separado.

## 1. Load

`sniff_file()` detecta el encoding (UTF-8, UTF-8 con BOM o latin-1) y el delimitador leyendo solo
los primeros bytes. `load_raw()` carga **todas las columnas como `string`**, usando el dict
explícito `RAW_DTYPES`.

¿Por qué todo como texto? Si pandas infiere los tipos, convierte en silencio: `Phone` pasa a entero
(se pierden el formato y los ceros a la izquierda), un ID `"007"` pasa a `7` y `Age` pasa a float
porque tiene nulos. Cargando todo como texto, cada conversión se hace a propósito en CLEAN.

Si el archivo no trae exactamente las columnas esperadas, `load_raw()` falla. Así no se pierde
una columna en silencio.

## 2. Inspect

`profile()` arma una fila por columna con dtype, nulos, % de nulos, valores únicos y ejemplos.
Los hallazgos sobre el dataset real fueron estos:

- No hay IDs duplicados, ni espacios sobrantes, ni columna `Name`.
- `Age`: ~20.7% nulos, con solo 4 valores distintos (25/30/35/40).
- `Salary`: 24 nulos.
- `Join_Date`: siempre en formato `M/D/YYYY`.
- `Department_Region`: combina 6 departamentos y 6 regiones en una sola columna.
- `Phone`: todos los valores son negativos, por un artefacto del export.
- `Email`: son placeholders del tipo `first.last@example.com`.

## 3. Clean

| Paso | Qué hace |
|---|---|
| `standardize_column_names` | `Employee_ID` → `employee_id` (snake_case) |
| `set_index` | `employee_id` pasa a ser el índice; falla si hay duplicados |
| `coerce_numeric` | `age` → `Int64`, `salary` → `Float64` (tipos nullable); loguea cuántos valores se perdieron |
| `parse_dates` | `join_date` con formato fijo `%m/%d/%Y`; loguea NaT y fechas futuras |
| `split_department_region` | `"Cloud Tech-Texas"` → `department` + `region` |
| `standardize_categoricals` | quita espacios, normaliza mayúsculas contra los valores canónicos y convierte a `category`; `performance_score` queda **ordenada**; `remote_work` → `boolean` |
| `handle_missing` | decisiones sobre faltantes (ver abajo) |
| `clean_phone` | deja solo dígitos y conserva los últimos 10; si quedan menos, NA |

Algunas decisiones de diseño:

- **Formato de fecha fijo**, en lugar de dejar que pandas lo adivine: si lo adivina, podría leer
  día y mes al revés en algunas filas.
- **Sin `.str.title()`**: convertiría `DevOps` en `Devops` y `HR` en `Hr`. En su lugar, cada valor se
  compara sin distinguir mayúsculas contra la lista de valores canónicos (`ALLOWED`). Un valor
  desconocido se conserva tal cual, para que la validación lo marque en vez de esconderlo.

### Faltantes: decisiones

| Columna | Decisión | Justificación |
|---|---|---|
| `salary` | descartar las filas sin salario | son 24 filas (~2%) y es la variable principal de análisis |
| `age` | imputar con la mediana + columna `age_imputed` | ~20% nulos: descartarlas perdería un quinto del dataset; el flag deja claro qué edad es real |
| `email` | excluir la columna | son placeholders y no aportan información |
| `phone` | NA si no quedan 10 dígitos | mejor un NA que un número parcial |
| `name` | — | el CSV no trae esa columna |

## 4. Review

- `compare_profiles()` compara `profile()` antes y después (dtypes, nulos y únicos).
- `validate()` devuelve la lista de errores y `assert_valid()` lanza una excepción con todos juntos.

Las reglas que se validan son:

- `employee_id` único;
- `age` entre 18 y 70;
- `salary > 0`;
- `join_date` no futura;
- categóricas solo con valores permitidos;
- `remote_work` booleano;
- teléfono NA o de 10 dígitos.

`pipeline.run()` llama a `assert_valid()` antes de exportar: **si algo no valida, no se exporta**.

## 5. Export + auditoría

`export()` escribe `employees_clean.csv` (con `employee_id` como índice, en UTF-8) y
`employees_clean.parquet`. `audit()` resume el proceso en `audit_report.json`:

- filas: 1020 → 996, con 24 descartadas por falta de salario;
- columnas eliminadas: `department_region` (partida en dos) y `email`;
- nulos que quedan: 91 en `phone`;
- 209 edades imputadas;
- los dtypes finales.

### CSV vs. Parquet

El CSV **no guarda tipos**: al releerlo, todo vuelve como texto o número inferido. Para que el export
sea *round-trip safe*, `read_clean_csv()` lo relee con `dtype=` y `parse_dates=` explícitos, y el
resultado es idéntico al DataFrame limpio. Esto incluye la categoría ordenada de desempeño.

Parquet **sí guarda los tipos** (`Int64`, `boolean`, `datetime`, categorías ordenadas) sin necesidad
de ayuda. El único matiz es que el índice y los textos de las categorías vuelven como `str` en lugar
de `string`, con los mismos valores.

## Dashboard

`app.py` (NiceGUI) lee el CSV limpio con `read_clean_csv()` y usa las mismas figuras que el
notebook (`charts.py`). Tiene filtros por departamento y región, KPIs (empleados, salario mediano y
% remoto) y un botón para re-ejecutar la limpieza.
