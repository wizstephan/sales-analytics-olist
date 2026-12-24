"""Checks on the real outputs. They are skipped until `python run_pipeline.py` has been run."""
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "olist.duckdb"
DASHBOARD_DATA = ROOT / "dashboard" / "data"


@pytest.mark.skipif(not DB.exists(), reason="run the pipeline first")
def test_warehouse_has_expected_scale():
    with duckdb.connect(str(DB), read_only=True) as con:
        orders = con.execute("select count(*) from marts.fct_orders").fetchone()[0]
        customers = con.execute("select count(*) from marts.dim_customers").fetchone()[0]
    assert 99_000 < orders < 100_000
    assert 95_000 < customers < 97_000


@pytest.mark.skipif(not (DASHBOARD_DATA / "orders.parquet").exists(), reason="run the pipeline first")
def test_dashboard_runs_without_errors():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "dashboard" / "app.py"), default_timeout=120).run()
    assert not app.exception
    assert len(app.tabs) == 4
    page = " ".join(m.value for m in app.markdown)
    # KPI cards show the same totals as the analysis (docs/results.json)
    for expected in ["Sales (GMV)", "R$ 15.69 M", "97,910", "94,707", "4.12 / 5", "6.8%"]:
        assert expected in page
    # a filter must not break any tab
    app.sidebar.multiselect[0].set_value(["SP", "RJ"]).run()
    assert not app.exception
    assert "SP, RJ" in " ".join(m.value for m in app.markdown)


@pytest.mark.skipif(not (DASHBOARD_DATA / "orders.parquet").exists(), reason="run the pipeline first")
def test_every_chart_builds_for_a_filtered_selection():
    import sys

    import pandas as pd

    sys.path.insert(0, str(ROOT / "dashboard"))
    import charts

    orders = pd.read_parquet(DASHBOARD_DATA / "orders.parquet")
    orders["is_late"] = orders["is_late"].astype("float")
    orders = orders[orders["customer_state"] == "RJ"]
    items = pd.read_parquet(DASHBOARD_DATA / "order_items.parquet")
    items = items[items["order_id"].isin(orders["order_id"])]
    monthly = orders.groupby("purchase_month", as_index=False)["order_value"].sum().rename(columns={"order_value": "gmv"})
    forecast = pd.read_parquet(DASHBOARD_DATA / "forecast.parquet")
    cohorts = pd.read_parquet(DASHBOARD_DATA / "cohorts.parquet")
    segments = pd.DataFrame({"segment": ["A", "B"], "customers": [10, 5], "avg_spend": [70.0, 300.0],
                             "pct_revenue": [30.0, 70.0]})
    figures = [charts.sales_trend(monthly, forecast), charts.top_states(orders), charts.payment_mix(orders),
               charts.category_sales(items), charts.seller_states(items), charts.rfm_treemap(segments),
               charts.cohort_heatmap(cohorts), charts.delivery_reviews(orders), charts.delivery_by_state(orders)]
    assert all(len(f.data) > 0 for f in figures)
    # the forecast band edges are plain lines, so no stray dots appear on the band
    band = [t for t in figures[0].data if t.hoverinfo == "skip"]
    assert band and all(t.mode == "lines" for t in band)
