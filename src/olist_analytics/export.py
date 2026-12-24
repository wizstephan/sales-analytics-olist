"""Step 6 - export data for the two dashboards.

* data/exports/*.csv : the star schema for Power BI (facts + dimensions + date table).
* dashboard/data/*.parquet : small files committed to Git so the online Streamlit
  dashboard works without running the pipeline.
"""
import duckdb

from .config import DASHBOARD_DATA_DIR, DATA_DIR, DUCKDB_PATH, EXPORT_DIR

POWER_BI_TABLES = [
    "fct_orders", "fct_order_items", "dim_customers", "dim_products",
    "dim_sellers", "dim_date", "mart_customer_rfm", "mart_cohort_retention",
]

DASHBOARD_QUERIES = {
    "orders": """
        select order_id, customer_unique_id, customer_state, order_status, purchase_date, purchase_month,
               items_count, product_revenue, freight_revenue, order_value, main_payment_type,
               max_installments, delivery_days, is_late, review_score, customer_order_number
        from marts.fct_orders
        where is_valid_sale and purchase_date between date '2017-01-01' and date '2018-08-31'
        order by order_id
    """,
    "order_items": """
        select i.order_id, i.purchase_month, i.price, i.freight_value, p.category,
               s.state as seller_state, i.review_score
        from marts.fct_order_items i
        join marts.dim_products p using (product_id)
        join marts.dim_sellers s using (seller_id)
        where i.is_valid_sale and i.purchase_date between date '2017-01-01' and date '2018-08-31'
        order by i.order_id, i.order_item_id
    """,
    "monthly": "select * from marts.mart_monthly_sales order by month",
    "rfm": "select customer_unique_id, recency_days, frequency, monetary, r_score, f_score, m_score, segment from marts.mart_customer_rfm order by customer_unique_id",
    "cohorts": "select * from marts.mart_cohort_retention order by cohort_month, month_number",
}


def export_all() -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    DASHBOARD_DATA_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        for table in POWER_BI_TABLES:
            path = (EXPORT_DIR / f"{table}.csv").as_posix()
            con.execute(f"copy marts.{table} to '{path}' (header, delimiter ',')")
        forecast_csv = (DATA_DIR / "forecast.csv").as_posix()
        con.execute(f"copy (select * from read_csv_auto('{forecast_csv}')) to '{(EXPORT_DIR / 'forecast.csv').as_posix()}' (header)")
        print(f"  {len(POWER_BI_TABLES) + 1} CSV files for Power BI in data/exports/")
        for name, query in DASHBOARD_QUERIES.items():
            path = (DASHBOARD_DATA_DIR / f"{name}.parquet").as_posix()
            con.execute(f"copy ({query}) to '{path}' (format parquet, compression zstd)")
        forecast = (DATA_DIR / "forecast.csv").as_posix()
        target = (DASHBOARD_DATA_DIR / "forecast.parquet").as_posix()
        con.execute(f"copy (select * from read_csv_auto('{forecast}')) to '{target}' (format parquet)")
        print(f"  {len(DASHBOARD_QUERIES) + 1} Parquet files for Streamlit in dashboard/data/")


if __name__ == "__main__":
    export_all()
