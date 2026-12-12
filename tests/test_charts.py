import pytest

from employee_cleaning import charts
from employee_cleaning.clean import clean


@pytest.mark.parametrize(
    "make",
    [
        charts.department_pie,
        charts.status_pie,
        charts.salary_by_department,
        charts.headcount_by_region,
        charts.performance_distribution,
        charts.hires_over_time,
    ],
)
def test_chart_builds_with_data(make, messy_df):
    fig = make(clean(messy_df))
    assert fig.data and fig.layout.title.text
