"""NiceGUI dashboard (web or desktop) over the clean CSV."""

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
    """Empty selection = no filter."""
    mask = pd.Series(True, index=df.index)
    if departments:
        mask &= df["department"].isin(departments)
    if regions:
        mask &= df["region"].isin(regions)
    return df[mask]


def kpis(df: pd.DataFrame) -> dict[str, str]:
    """Formatted dashboard KPIs: employees, median salary and % remote."""
    if df.empty:
        return {"Employees": "0", "Median salary": "—", "Remote": "—"}
    return {
        "Employees": f"{len(df):,}",
        "Median salary": f"${df['salary'].median():,.0f}",
        "Remote": f"{df['remote_work'].mean():.0%}",
    }


KPI_ICONS = {"Employees": "groups", "Median salary": "payments", "Remote": "home_work"}
INTRO = (
    "Dashboard of the cleaned employee dataset. Filter by department and region: the "
    "indicators and charts are recalculated instantly. “Rerun cleaning” processes the raw "
    "CSV again and updates the dashboard with the result."
)


def build_ui(df: pd.DataFrame) -> None:
    """Build the page: filters, KPIs, charts and a button to rerun the cleaning."""
    data = {"df": df}  # replaced when the cleaning is rerun

    ui.colors(primary="#2563eb")
    ui.query("body").classes("bg-slate-100")
    ui.add_css(".text-justify { hyphens: auto; }")  # breaks words per <html lang>

    async def rerun() -> None:
        button.disable()
        try:
            data["df"] = await ng_run.io_bound(pipeline.run, RAW_CSV, PROCESSED_DIR)
        except Exception as e:  # failed validation, unreadable CSV, etc.
            logger.exception("Cleaning failed")
            ui.notify(f"Cleaning failed: {e}", type="negative", multi_line=True)
        else:
            ui.notify(f"Cleaning rerun: {len(data['df'])} rows", type="positive")
            dashboard.refresh()
        finally:
            button.enable()

    with ui.header().classes("bg-white text-slate-800 shadow-sm items-center px-6 py-3"):
        ui.icon("badge", size="md").classes("text-primary")
        ui.label("Employee dataset — cleaned").classes("text-xl font-bold")
        ui.space()
        button = ui.button("Rerun cleaning", icon="refresh", on_click=rerun)
        button.props("unelevated rounded no-caps")

    with ui.column().classes("w-full max-w-6xl mx-auto p-6 gap-6"):
        with ui.card().props("flat bordered").classes("w-full rounded-xl p-6 gap-4"):
            ui.label(INTRO).classes("text-justify text-slate-600 leading-relaxed")
            with ui.row().classes("w-full gap-4"):
                departments = (
                    ui.select(
                        sorted(df["department"].cat.categories),
                        label="Department",
                        multiple=True,
                        clearable=True,
                        on_change=lambda: dashboard.refresh(),
                    )
                    .props("outlined dense use-chips")
                    .classes("min-w-64 grow")
                )
                regions = (
                    ui.select(
                        sorted(df["region"].cat.categories),
                        label="Region",
                        multiple=True,
                        clearable=True,
                        on_change=lambda: dashboard.refresh(),
                    )
                    .props("outlined dense use-chips")
                    .classes("min-w-64 grow")
                )

        @ui.refreshable
        def dashboard() -> None:
            view = filter_df(data["df"], departments.value or [], regions.value or [])
            with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-3 gap-4"):
                for name, value in kpis(view).items():
                    with ui.card().props("flat bordered").classes("rounded-xl"):
                        with ui.row().classes("items-center gap-4 no-wrap"):
                            ui.icon(KPI_ICONS[name], size="lg").classes(
                                "text-primary bg-blue-50 rounded-full p-2"
                            )
                            with ui.column().classes("gap-0"):
                                ui.label(name).classes("text-sm text-slate-500")
                                ui.label(value).classes("text-2xl font-bold text-slate-800")
            if view.empty:
                with ui.card().props("flat bordered").classes("w-full rounded-xl items-center p-8"):
                    ui.icon("search_off", size="xl").classes("text-slate-400")
                    ui.label("No employees match this filter.").classes("text-slate-500")
                return
            with ui.element("div").classes("w-full grid grid-cols-1 md:grid-cols-2 gap-4"):
                for fig in (charts.department_pie(view), charts.status_pie(view)):
                    with (
                        ui.card()
                        .props("flat bordered")
                        .classes("rounded-xl min-w-0 overflow-hidden")
                    ):
                        ui.plotly(fig).classes("w-full")
            for fig in (charts.hires_over_time(view), charts.salary_by_department(view)):
                with ui.card().props("flat bordered").classes("w-full rounded-xl overflow-hidden"):
                    ui.plotly(fig).classes("w-full")

        dashboard()


def main() -> None:
    """CLI ``employees-dashboard``: ``--desktop`` (native window) and ``--port``."""
    parser = argparse.ArgumentParser(description="Dashboard of the clean dataset.")
    parser.add_argument("--desktop", action="store_true", help="Open as a desktop app")
    parser.add_argument("--port", type=int, default=8080)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

    if not PROCESSED_CSV.exists():
        logger.info("%s does not exist: running the cleaning first", PROCESSED_CSV)
        pipeline.run(RAW_CSV, PROCESSED_DIR)

    if sys.platform.startswith("linux"):
        # pywebview tries GTK before Qt; we install pywebview[qt], so skip the attempt.
        app.native.start_args["gui"] = "qt"
        # Without this, Qt warns on close that it couldn't free the OpenGL context.
        os.environ.setdefault("QT_QUICK_BACKEND", "software")

    ui.run(
        # Re-read per page: a new tab sees the result of the latest cleaning.
        # read_clean_csv recovers the dtypes (category, boolean, dates).
        lambda: build_ui(read_clean_csv(PROCESSED_CSV)),
        title="Employee Dashboard",
        native=args.desktop,  # True -> native window via pywebview
        port=args.port,
        language="en-US",  # <html lang>: Quasar texts and word breaking
        reload=False,
    )
