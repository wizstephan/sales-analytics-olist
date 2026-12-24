"""Olist sales dashboard (Streamlit).

Run locally from the repository root:   streamlit run dashboard/app.py
Online: deploy this repo on Streamlit Community Cloud with main file dashboard/app.py.
It reads the small Parquet files in dashboard/data/, written by run_pipeline.py.
Light and dark themes are defined in .streamlit/config.toml (menu > Settings > Theme).
"""
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))
import charts  # noqa: E402
import ui  # noqa: E402

DATA = Path(__file__).parent / "data"

st.set_page_config(page_title="Olist sales dashboard", page_icon="📊", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)


@st.cache_data
def load():
    tables = {name: pd.read_parquet(DATA / f"{name}.parquet")
              for name in ["orders", "order_items", "monthly", "rfm", "cohorts", "forecast"]}
    for name in ["orders", "order_items"]:
        tables[name]["purchase_month"] = pd.to_datetime(tables[name]["purchase_month"])
    tables["forecast"]["month"] = pd.to_datetime(tables["forecast"]["month"])
    # True / False / empty (not delivered yet) -> 1 / 0 / NaN, so averages and colour scales work
    tables["orders"]["is_late"] = tables["orders"]["is_late"].astype("float")
    return tables


def chart(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


data = load()
orders, items = data["orders"], data["order_items"]

# ---------------- sidebar filters ----------------
with st.sidebar:
    st.markdown("### Filters")
    months = sorted(orders["purchase_month"].unique())
    start, end = st.select_slider(
        "Months", options=months, value=(months[0], months[-1]),
        format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"),
    )
    states = sorted(orders["customer_state"].dropna().unique())
    picked_states = st.multiselect("Customer states", states, placeholder="All states")
    st.divider()
    st.caption("🌗 Light or dark: open the menu at the top right, then **Settings > Theme**.")
    st.caption("Data: Olist Brazilian e-commerce, Jan 2017 to Aug 2018. Values in Brazilian reais (R$). "
               "Canceled and unavailable orders are excluded.")

mask = orders["purchase_month"].between(start, end)
if picked_states:
    mask &= orders["customer_state"].isin(picked_states)
o = orders[mask]
i = items[items["order_id"].isin(o["order_id"])]

period = f"{pd.Timestamp(start):%b %Y} to {pd.Timestamp(end):%b %Y}"
scope = ", ".join(picked_states) if picked_states else "All states"
st.markdown(ui.hero("Olist sales dashboard",
                    "Sales, customers and delivery for a Brazilian e-commerce marketplace.",
                    [period, scope, f"{len(o):,} orders"]), unsafe_allow_html=True)

if o.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------------- KPI cards ----------------
m = o.groupby("purchase_month").agg(gmv=("order_value", "sum"), orders=("order_id", "count"),
                                     customers=("customer_unique_id", "nunique"), aov=("order_value", "mean"),
                                     review=("review_score", "mean"), late=("is_late", "mean"))
st.markdown(ui.kpi_cards([
    {"label": "Sales (GMV)", "value": f"R$ {o['order_value'].sum() / 1e6:,.2f} M", "sub": "products + freight",
     "icon": "$", "color": "indigo", "trend": m["gmv"].tolist()},
    {"label": "Orders", "value": f"{len(o):,}", "sub": "valid orders", "icon": "#", "color": "violet",
     "trend": m["orders"].tolist()},
    {"label": "Customers", "value": f"{o['customer_unique_id'].nunique():,}", "sub": "unique buyers",
     "icon": "◉", "color": "teal", "trend": m["customers"].tolist()},
    {"label": "Average order", "value": f"R$ {o['order_value'].mean():,.0f}", "sub": "per order",
     "icon": "Ø", "color": "pink", "trend": m["aov"].tolist()},
    {"label": "Average review", "value": f"{o['review_score'].mean():.2f} / 5", "sub": "customer stars",
     "icon": "★", "color": "yellow", "trend": m["review"].tolist()},
    {"label": "Late deliveries", "value": f"{o['is_late'].mean() * 100:.1f}%", "sub": "of delivered orders",
     "icon": "⏱", "color": "orange", "trend": m["late"].tolist()},
]), unsafe_allow_html=True)

overview, products, customers, delivery = st.tabs(["📈 Sales trend", "🛍️ Products", "👥 Customers",
                                                   "🚚 Delivery & reviews"])

with overview:
    monthly = m.reset_index()[["purchase_month", "gmv"]]
    show_forecast = not picked_states and end == months[-1]
    with st.container(border=True):
        chart(charts.sales_trend(monthly, data["forecast"] if show_forecast else None))
        if show_forecast:
            st.caption(f"Forecast model: {data['forecast']['model'].iat[0]}, chosen because it had the lowest "
                       "error when tested on past months. The shaded band is the 80% interval.")
    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        chart(charts.top_states(o))
    with right, st.container(border=True):
        chart(charts.payment_mix(o))

with products:
    top_n = st.slider("Number of categories", 5, 30, 15)
    with st.container(border=True):
        chart(charts.category_sales(i, top_n))
    with st.container(border=True):
        chart(charts.seller_states(i))

with customers:
    st.markdown(ui.insight("<b>RFM segments</b> score every customer on Recency (days since last order), "
                           "Frequency (orders) and Monetary (money spent), measured on 1 Sep 2018 for all "
                           "customers. The filters above do not apply to this tab."), unsafe_allow_html=True)
    rfm = data["rfm"]
    seg = (rfm.groupby("segment").agg(customers=("customer_unique_id", "count"), avg_spend=("monetary", "mean"),
                                      avg_recency_days=("recency_days", "mean"), revenue=("monetary", "sum"))
           .sort_values("revenue", ascending=False).reset_index())
    seg["pct_revenue"] = seg["revenue"] / seg["revenue"].sum() * 100
    left, right = st.columns([3, 2])
    with left, st.container(border=True):
        chart(charts.rfm_treemap(seg))
    with right, st.container(border=True):
        st.markdown("**Segments at a glance**")
        st.dataframe(
            seg[["segment", "customers", "avg_spend", "avg_recency_days", "pct_revenue"]],
            hide_index=True, width="stretch", height=390,
            column_config={
                "segment": "Segment",
                "customers": st.column_config.NumberColumn("Customers", format="%d"),
                "avg_spend": st.column_config.NumberColumn("Avg spend", format="R$ %.0f"),
                "avg_recency_days": st.column_config.NumberColumn("Days since last order", format="%.0f"),
                "pct_revenue": st.column_config.ProgressColumn("% of revenue", format="%.1f%%",
                                                               min_value=0, max_value=100),
            },
        )
    repeat_rate = (rfm["frequency"] > 1).mean() * 100
    st.markdown(ui.insight(f"Only <b>{repeat_rate:.1f}%</b> of customers bought more than once. "
                           "Winning second orders is the biggest growth lever.", warn=True), unsafe_allow_html=True)
    with st.container(border=True):
        chart(charts.cohort_heatmap(data["cohorts"]))

with delivery:
    left, right = st.columns(2)
    with left, st.container(border=True):
        chart(charts.delivery_reviews(o))
    with right, st.container(border=True):
        chart(charts.delivery_by_state(o))
