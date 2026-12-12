"""Figuras compartidas por el notebook y el dashboard: reciben el df limpio."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def salary_by_department(df: pd.DataFrame) -> go.Figure:
    order = df.groupby("department", observed=True)["salary"].median().sort_values()
    return px.box(
        df,
        x="department",
        y="salary",
        category_orders={"department": list(order.index)},
        title="Salario por departamento",
        labels={"department": "Departamento", "salary": "Salario"},
    )


def headcount_by_region(df: pd.DataFrame) -> go.Figure:
    counts = (
        df.groupby(["region", "status"], observed=True).size().reset_index(name="n")
    )
    return px.bar(
        counts,
        x="region",
        y="n",
        color="status",
        title="Empleados por región y estado",
        labels={"region": "Región", "n": "Empleados", "status": "Estado"},
    )


def performance_distribution(df: pd.DataFrame) -> go.Figure:
    # value_counts sobre la categoría ordenada respeta Poor < ... < Excellent.
    counts = df["performance_score"].value_counts(sort=False).reset_index()
    return px.bar(
        counts,
        x="performance_score",
        y="count",
        title="Distribución de desempeño",
        labels={"performance_score": "Desempeño", "count": "Empleados"},
    )


def hires_over_time(df: pd.DataFrame) -> go.Figure:
    hires = df.set_index("join_date").resample("QE").size().reset_index(name="n")
    return px.line(
        hires,
        x="join_date",
        y="n",
        markers=True,
        title="Ingresos por trimestre",
        labels={"join_date": "Trimestre", "n": "Ingresos"},
    )
