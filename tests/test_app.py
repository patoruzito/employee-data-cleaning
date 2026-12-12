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
    df = clean(messy_df)  # salarios 50000 y 61000.5, remoto True/False
    assert app.kpis(df) == {
        "Empleados": "2",
        "Salario mediano": "$55,500",
        "Remoto": "50%",
    }
    assert app.kpis(df.iloc[0:0])["Salario mediano"] == "—"


def test_dashboard_filters_and_rerun(messy_df, monkeypatch):
    df = clean(messy_df)
    bigger = pd.concat([df, df.rename(index=lambda i: f"X{i}")])
    monkeypatch.setattr(app.pipeline, "run", lambda *_: bigger)

    async def scenario():
        async with user_simulation(lambda: app.build_ui(df)) as user:
            await user.open("/")
            await user.should_see("Employee dataset — cleaned")
            assert len(user.find(kind=ui.plotly).elements) == 4

            # Interacción real: abrir el select y elegir la opción (dispara on_change).
            user.find(kind=ui.select, content="Departamento").click()
            user.find("DevOps").click()
            # El refresh es asíncrono: esperar un valor que solo existe tras filtrar.
            await user.should_see("$61,000")  # mediana de DevOps (solo 009)
            await user.should_not_see("$55,500")  # mediana sin filtro

            user.find(kind=ui.select, content="Región").click()
            user.find("Texas").click()  # DevOps (009) está en Florida
            await user.should_see("Sin empleados para este filtro.")

            user.find("Re-ejecutar limpieza").click()
            await user.should_see("Limpieza re-ejecutada: 4 filas")

    asyncio.run(scenario())


def test_rerun_failure_is_reported_not_crashing(messy_df, monkeypatch):
    def boom(*_):
        raise ValueError("Validación fallida")

    monkeypatch.setattr(app.pipeline, "run", boom)

    async def scenario():
        async with user_simulation(lambda: app.build_ui(clean(messy_df))) as user:
            await user.open("/")
            user.find("Re-ejecutar limpieza").click()
            await user.should_see("Falló la limpieza: Validación fallida")
            await user.should_see("$55,500")  # el dashboard sigue con los datos previos

    asyncio.run(scenario())
