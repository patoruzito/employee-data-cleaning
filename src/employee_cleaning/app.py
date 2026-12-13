"""Fase 9 — Dashboard NiceGUI (web o escritorio) sobre el CSV limpio."""

import argparse
import logging
import os
import sys

import pandas as pd
from nicegui import app, ui
from nicegui import run as ng_run

from employee_cleaning import charts, pipeline
from employee_cleaning.config import PROCESSED_CSV, PROCESSED_DIR, RAW_CSV
from employee_cleaning.export import read_clean_csv

logger = logging.getLogger(__name__)


def filter_df(df: pd.DataFrame, departments: list[str], regions: list[str]) -> pd.DataFrame:
    """Selección vacía = sin filtro."""
    mask = pd.Series(True, index=df.index)
    if departments:
        mask &= df["department"].isin(departments)
    if regions:
        mask &= df["region"].isin(regions)
    return df[mask]


def kpis(df: pd.DataFrame) -> dict[str, str]:
    """KPIs del dashboard ya formateados: empleados, salario mediano y % remoto."""
    if df.empty:
        return {"Empleados": "0", "Salario mediano": "—", "Remoto": "—"}
    return {
        "Empleados": f"{len(df):,}",
        "Salario mediano": f"${df['salary'].median():,.0f}",
        "Remoto": f"{df['remote_work'].mean():.0%}",
    }


def build_ui(df: pd.DataFrame) -> None:
    """Arma la página: filtros, KPIs, gráficos y botón para re-ejecutar la limpieza."""
    data = {"df": df}  # se reemplaza al re-ejecutar la limpieza

    ui.label("Employee dataset — cleaned").classes("text-2xl font-bold")

    with ui.row().classes("items-center gap-4"):
        departments = ui.select(
            sorted(df["department"].cat.categories),
            label="Departamento",
            multiple=True,
            clearable=True,
            on_change=lambda: dashboard.refresh(),
        ).classes("min-w-64")
        regions = ui.select(
            sorted(df["region"].cat.categories),
            label="Región",
            multiple=True,
            clearable=True,
            on_change=lambda: dashboard.refresh(),
        ).classes("min-w-64")

        async def rerun() -> None:
            button.disable()
            try:
                data["df"] = await ng_run.io_bound(pipeline.run, RAW_CSV, PROCESSED_DIR)
            except Exception as e:  # validación fallida, CSV ilegible, etc.
                logger.exception("Falló la limpieza")
                ui.notify(f"Falló la limpieza: {e}", type="negative", multi_line=True)
            else:
                ui.notify(f"Limpieza re-ejecutada: {len(data['df'])} filas", type="positive")
                dashboard.refresh()
            finally:
                button.enable()

        button = ui.button("Re-ejecutar limpieza", icon="refresh", on_click=rerun)

    @ui.refreshable
    def dashboard() -> None:
        view = filter_df(data["df"], departments.value or [], regions.value or [])
        with ui.row().classes("gap-4"):
            for name, value in kpis(view).items():
                with ui.card().classes("min-w-48"):
                    ui.label(name).classes("text-sm text-gray-500")
                    ui.label(value).classes("text-2xl font-bold")
        if view.empty:
            ui.label("Sin empleados para este filtro.").classes("text-gray-500")
            return
        with ui.row().classes("w-full no-wrap"):
            ui.plotly(charts.department_pie(view)).classes("w-1/2")
            ui.plotly(charts.status_pie(view)).classes("w-1/2")
        ui.plotly(charts.hires_over_time(view)).classes("w-full")
        ui.plotly(charts.salary_by_department(view)).classes("w-full")

    dashboard()


def main() -> None:
    """CLI ``employees-dashboard``: ``--desktop`` (ventana nativa) y ``--port``."""
    parser = argparse.ArgumentParser(description="Dashboard del dataset limpio.")
    parser.add_argument("--desktop", action="store_true", help="Abrir como app de escritorio")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if not PROCESSED_CSV.exists():
        logger.info("No existe %s: corriendo la limpieza primero", PROCESSED_CSV)
        pipeline.run(RAW_CSV, PROCESSED_DIR)

    if sys.platform.startswith("linux"):
        # pywebview prueba GTK antes que Qt; instalamos pywebview[qt], así que evitamos el intento.
        app.native.start_args["gui"] = "qt"
        # Sin esto, Qt avisa al cerrar que no pudo liberar el contexto OpenGL.
        os.environ.setdefault("QT_QUICK_BACKEND", "software")

    ui.run(
        # Se relee por página: una pestaña nueva ve el resultado de la última limpieza.
        # read_clean_csv recupera los dtypes (category, boolean, fechas).
        lambda: build_ui(read_clean_csv(PROCESSED_CSV)),
        title="Employee Dashboard",
        native=args.desktop,  # True -> ventana nativa vía pywebview
        port=args.port,
        reload=False,
    )
