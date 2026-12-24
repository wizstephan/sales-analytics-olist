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
    labels = [m.label for m in app.metric]
    assert "Sales (GMV)" in labels and "Orders" in labels
