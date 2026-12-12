import pytest
from test_clean import raw

from employee_cleaning import charts
from employee_cleaning.clean import clean


@pytest.mark.parametrize(
    "make",
    [
        charts.salary_by_department,
        charts.headcount_by_region,
        charts.performance_distribution,
        charts.hires_over_time,
    ],
)
def test_chart_builds_with_data(make):
    fig = make(clean(raw()))
    assert fig.data and fig.layout.title.text
