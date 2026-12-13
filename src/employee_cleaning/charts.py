"""Figures shared by the notebook and the dashboard: they take the clean df."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def department_pie(df: pd.DataFrame) -> go.Figure:
    """Pie: employees by department."""
    counts = df["department"].value_counts().reset_index()
    return px.pie(
        counts,
        names="department",
        values="count",
        title="Employees by department",
        labels={"department": "Department", "count": "Employees"},
    )


def status_pie(df: pd.DataFrame) -> go.Figure:
    """Pie: employees by status (Active / Inactive / Pending)."""
    counts = df["status"].value_counts().reset_index()
    return px.pie(
        counts,
        names="status",
        values="count",
        title="Employees by status",
        labels={"status": "Status", "count": "Employees"},
    )


def salary_by_department(df: pd.DataFrame) -> go.Figure:
    """Box plot of salary by department, sorted by median."""
    order = df.groupby("department", observed=True)["salary"].median().sort_values()
    return px.box(
        df,
        x="department",
        y="salary",
        category_orders={"department": list(order.index)},
        title="Salary by department",
        labels={"department": "Department", "salary": "Salary"},
    )


def headcount_by_region(df: pd.DataFrame) -> go.Figure:
    """Stacked bars: employees by region and status."""
    counts = df.groupby(["region", "status"], observed=True).size().reset_index(name="n")
    return px.bar(
        counts,
        x="region",
        y="n",
        color="status",
        title="Employees by region and status",
        labels={"region": "Region", "n": "Employees", "status": "Status"},
    )


def performance_distribution(df: pd.DataFrame) -> go.Figure:
    """Bars: employees by performance level (Poor → Excellent)."""
    # value_counts on the ordered category keeps Poor < ... < Excellent.
    counts = df["performance_score"].value_counts(sort=False).reset_index()
    return px.bar(
        counts,
        x="performance_score",
        y="count",
        title="Performance distribution",
        labels={"performance_score": "Performance", "count": "Employees"},
    )


def hires_over_time(df: pd.DataFrame) -> go.Figure:
    """Line: hires per quarter from ``join_date``."""
    hires = df.set_index("join_date").resample("QE").size().reset_index(name="n")
    return px.line(
        hires,
        x="join_date",
        y="n",
        markers=True,
        title="Hires per quarter",
        labels={"join_date": "Quarter", "n": "Hires"},
    )
