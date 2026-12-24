"""Olist sales dashboard (Streamlit).

Run locally:   streamlit run dashboard/app.py
Online:        deploy this repo on Streamlit Community Cloud with main file dashboard/app.py.
It reads the small Parquet files in dashboard/data/, written by run_pipeline.py.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).parent / "data"
BLUE, ORANGE = "#2F6DB5", "#E07B39"

st.set_page_config(page_title="Olist sales dashboard", page_icon="📊", layout="wide")


@st.cache_data
def load():
    tables = {name: pd.read_parquet(DATA / f"{name}.parquet")
              for name in ["orders", "order_items", "monthly", "rfm", "cohorts", "forecast"]}
    for name in ["orders", "order_items"]:
        tables[name]["purchase_month"] = pd.to_datetime(tables[name]["purchase_month"])
    return tables


data = load()
orders, items = data["orders"], data["order_items"]

# ---------------- sidebar filters ----------------
st.sidebar.header("Filters")
months = sorted(orders["purchase_month"].unique())
start, end = st.sidebar.select_slider(
    "Months", options=months, value=(months[0], months[-1]),
    format_func=lambda m: pd.Timestamp(m).strftime("%b %Y"),
)
states = sorted(orders["customer_state"].dropna().unique())
picked_states = st.sidebar.multiselect("Customer states (empty = all)", states)
st.sidebar.caption("Data: Olist Brazilian e-commerce, Jan 2017 to Aug 2018. Values in Brazilian reais (BRL). "
                   "Canceled and unavailable orders are excluded.")

mask = orders["purchase_month"].between(start, end)
if picked_states:
    mask &= orders["customer_state"].isin(picked_states)
o = orders[mask]
i = items[items["order_id"].isin(o["order_id"])]

st.title("Olist sales dashboard")
st.caption("Sales, customers and delivery for a Brazilian e-commerce marketplace. "
           "Built with Python, DuckDB, dbt and Streamlit.")

if o.empty:
    st.warning("No orders match these filters.")
    st.stop()

# ---------------- KPI cards ----------------
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Sales (GMV)", f"R$ {o['order_value'].sum() / 1e6:,.2f} M")
c2.metric("Orders", f"{len(o):,}")
c3.metric("Customers", f"{o['customer_unique_id'].nunique():,}")
c4.metric("Average order", f"R$ {o['order_value'].mean():,.0f}")
c5.metric("Average review", f"{o['review_score'].mean():.2f} / 5")
c6.metric("Late deliveries", f"{o['is_late'].mean() * 100:.1f}%")

overview, products, customers, delivery = st.tabs(["Sales trend", "Products", "Customers", "Delivery & reviews"])

with overview:
    monthly = o.groupby("purchase_month").agg(gmv=("order_value", "sum"), orders=("order_id", "count")).reset_index()
    fig = go.Figure()
    fig.add_scatter(x=monthly["purchase_month"], y=monthly["gmv"], mode="lines+markers", name="Sales", line_color=BLUE)
    if not picked_states and end == months[-1]:
        f = data["forecast"].copy()
        f["month"] = pd.to_datetime(f["month"])
        fig.add_scatter(x=f["month"], y=f["upper_80"], line_width=0, showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=f["month"], y=f["lower_80"], fill="tonexty", line_width=0, name="80% interval",
                        fillcolor="rgba(224,123,57,0.2)")
        fig.add_scatter(x=f["month"], y=f["forecast"], mode="lines+markers", name="Forecast",
                        line=dict(color=ORANGE, dash="dash"))
        st.caption(f"Forecast model: {f['model'].iat[0]}, chosen because it had the lowest error when tested on past months.")
    fig.update_layout(height=380, yaxis_title="Sales (BRL)", margin=dict(t=20), legend=dict(orientation="h"))
    st.plotly_chart(fig, width="stretch")

    left, right = st.columns(2)
    by_state = o.groupby("customer_state")["order_value"].sum().sort_values(ascending=False).head(10).reset_index()
    left.plotly_chart(px.bar(by_state, x="customer_state", y="order_value", title="Top 10 states by sales",
                             labels={"customer_state": "State", "order_value": "Sales (BRL)"},
                             color_discrete_sequence=[BLUE]), width="stretch")
    pay = o["main_payment_type"].value_counts().reset_index()
    right.plotly_chart(px.pie(pay, names="main_payment_type", values="count", title="How customers pay", hole=0.5),
                       width="stretch")

with products:
    cats = (i.groupby("category").agg(revenue=("price", "sum"), orders=("order_id", "nunique"),
                                      avg_review=("review_score", "mean"))
             .sort_values("revenue", ascending=False).reset_index())
    top_n = st.slider("Number of categories", 5, 30, 15)
    st.plotly_chart(px.bar(cats.head(top_n).iloc[::-1], x="revenue", y="category", orientation="h",
                           color="avg_review", color_continuous_scale="RdYlGn", range_color=(3.5, 4.5),
                           labels={"revenue": "Product revenue (BRL)", "category": "", "avg_review": "Avg review"},
                           title="Categories by revenue, coloured by average review", height=520),
                    width="stretch")
    sellers = i.groupby("seller_state")["price"].sum().sort_values(ascending=False).head(10).reset_index()
    st.plotly_chart(px.bar(sellers, x="seller_state", y="price", title="Where the sellers are (revenue by seller state)",
                           labels={"seller_state": "Seller state", "price": "Product revenue (BRL)"},
                           color_discrete_sequence=[BLUE]), width="stretch")

with customers:
    st.subheader("RFM segments")
    st.caption("Recency (days since last order), Frequency (orders) and Monetary (money spent), measured on 1 Sep 2018 "
               "for all customers. Filters above do not apply here.")
    rfm = data["rfm"]
    seg = (rfm.groupby("segment").agg(customers=("customer_unique_id", "count"), avg_spend=("monetary", "mean"),
                                       avg_recency_days=("recency_days", "mean"), revenue=("monetary", "sum"))
              .sort_values("revenue", ascending=False).reset_index())
    seg["% of revenue"] = (seg["revenue"] / seg["revenue"].sum() * 100).round(1)
    left, right = st.columns([3, 2])
    left.plotly_chart(px.treemap(seg, path=["segment"], values="customers", color="avg_spend",
                                 color_continuous_scale="Blues", title="Customers per segment (colour = average spend)"),
                      width="stretch")
    right.dataframe(seg.round(0), hide_index=True, width="stretch")
    repeat_rate = (rfm["frequency"] > 1).mean() * 100
    st.info(f"Only {repeat_rate:.1f}% of customers bought more than once. Winning second orders is the biggest growth lever.")

    st.subheader("Cohort retention")
    coh = data["cohorts"]
    coh = coh[coh["month_number"].between(1, 6)]
    matrix = coh.pivot(index="cohort_month", columns="month_number", values="retention_rate") * 100
    matrix.index = pd.to_datetime(matrix.index).strftime("%Y-%m")
    st.plotly_chart(px.imshow(matrix, text_auto=".1f", color_continuous_scale="Blues", aspect="auto",
                              labels={"x": "Months after first purchase", "y": "First purchase month",
                                      "color": "% buying again"}, height=560),
                    width="stretch")

with delivery:
    o_rev = o.dropna(subset=["review_score", "is_late"]).copy()
    o_rev["delivery"] = o_rev["is_late"].map({True: "Late", False: "On time"})
    comp = o_rev.groupby("delivery").agg(avg_review=("review_score", "mean"),
                                         bad_reviews=("review_score", lambda s: (s <= 2).mean() * 100)).reset_index()
    left, right = st.columns(2)
    left.plotly_chart(px.bar(comp, x="delivery", y="avg_review", text_auto=".2f", title="Average review",
                             color="delivery", color_discrete_map={"Late": ORANGE, "On time": BLUE},
                             range_y=(0, 5)), width="stretch")
    right.plotly_chart(px.bar(comp, x="delivery", y="bad_reviews", text_auto=".1f", title="% of 1-2 star reviews",
                              color="delivery", color_discrete_map={"Late": ORANGE, "On time": BLUE}),
                       width="stretch")
    days = (o.groupby("customer_state").agg(avg_days=("delivery_days", "mean"), late=("is_late", "mean"))
             .sort_values("avg_days").reset_index())
    days["late"] *= 100
    st.plotly_chart(px.bar(days, x="customer_state", y="avg_days", color="late", color_continuous_scale="OrRd",
                           labels={"customer_state": "State", "avg_days": "Average delivery days", "late": "% late"},
                           title="Delivery time by customer state"), width="stretch")
