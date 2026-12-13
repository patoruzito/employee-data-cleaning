import asyncio

import pandas as pd
from nicegui import ui
from nicegui.testing.user_simulation import user_simulation

from employee_cleaning import app
from employee_cleaning.clean import clean


def test_filter_df_empty_selection_means_all(messy_df):
    df = clean(messy_df)
    assert len(app.filter_df(df, [], [])) == len(df)
    assert list(app.filter_df(df, ["DevOps"], []).index) == ["009"]
    assert app.filter_df(df, ["DevOps"], ["Texas"]).empty


def test_kpis(messy_df):
    df = clean(messy_df)  # salaries 50000 and 61000.5, remote True/False
    assert app.kpis(df) == {
        "Employees": "2",
        "Median salary": "$55,500",
        "Remote": "50%",
    }
    assert app.kpis(df.iloc[0:0])["Median salary"] == "—"


def test_dashboard_filters_and_rerun(messy_df, monkeypatch):
    df = clean(messy_df)
    bigger = pd.concat([df, df.rename(index=lambda i: f"X{i}")])
    monkeypatch.setattr(app.pipeline, "run", lambda *_: bigger)

    async def scenario():
        async with user_simulation(lambda: app.build_ui(df)) as user:
            await user.open("/")
            await user.should_see("Employee dataset — cleaned")
            assert len(user.find(kind=ui.plotly).elements) == 4

            # Real interaction: open the select and pick the option (fires on_change).
            user.find(kind=ui.select, content="Department").click()
            user.find("DevOps").click()
            # The refresh is async: wait for a value that only exists after filtering.
            await user.should_see("$61,000")  # DevOps median (009 only)
            await user.should_not_see("$55,500")  # unfiltered median

            user.find(kind=ui.select, content="Region").click()
            user.find("Texas").click()  # DevOps (009) is in Florida
            await user.should_see("No employees match this filter.")

            user.find("Rerun cleaning").click()
            await user.should_see("Cleaning rerun: 4 rows")

    asyncio.run(scenario())


def test_rerun_failure_is_reported_not_crashing(messy_df, monkeypatch):
    def boom(*_):
        raise ValueError("Validation failed")

    monkeypatch.setattr(app.pipeline, "run", boom)

    async def scenario():
        async with user_simulation(lambda: app.build_ui(clean(messy_df))) as user:
            await user.open("/")
            user.find("Rerun cleaning").click()
            await user.should_see("Cleaning failed: Validation failed")
            await user.should_see("$55,500")  # the dashboard keeps the previous data

    asyncio.run(scenario())
