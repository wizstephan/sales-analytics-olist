"""Plotly figures for the dashboard.

Kept apart from app.py so they can be tested and exported without running Streamlit.
Backgrounds are transparent: Streamlit paints them in the light or dark theme.
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.colors import sample_colorscale

INDIGO, ORANGE, TEAL, VIOLET, PINK = "#4F6BFF", "#FF8A4C", "#22C3A6", "#B061FF", "#FF5C8A"
GRADIENT = ["#4F6BFF", "#7A5CFF", "#B061FF"]

BASE_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    margin=dict(l=10, r=10, t=50, b=10),
    hoverlabel=dict(font_size=13),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    title=dict(font=dict(size=16), x=0, xanchor="left"),
    transition=dict(duration=600, easing="cubic-in-out"),  # smooth change when a filter moves
)


def _style(fig: go.Figure, title: str, height: int = 380) -> go.Figure:
    fig.update_layout(**BASE_LAYOUT, height=height, title_text=title)
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,160,0.18)", zeroline=False)
    return fig


def sales_trend(monthly: pd.DataFrame, forecast: pd.DataFrame | None = None) -> go.Figure:
    """Monthly sales as a filled area, with the forecast and its 80% band."""
    fig = go.Figure()
    fig.add_scatter(
        x=monthly["purchase_month"], y=monthly["gmv"], name="Sales", mode="lines+markers",
        line=dict(color=INDIGO, width=3, shape="spline", smoothing=0.6),
        marker=dict(size=7, color=INDIGO, line=dict(width=2, color="white")),
        fill="tozeroy", fillcolor="rgba(79,107,255,0.14)",
        hovertemplate="%{x|%b %Y}<br><b>R$ %{y:,.0f}</b><extra></extra>",
    )
    if forecast is not None and not forecast.empty:
        # band edges are plain lines (no markers), so no stray dots on the band
        fig.add_scatter(x=forecast["month"], y=forecast["upper_80"], mode="lines", line=dict(width=0),
                        showlegend=False, hoverinfo="skip")
        fig.add_scatter(x=forecast["month"], y=forecast["lower_80"], mode="lines", line=dict(width=0),
                        fill="tonexty", fillcolor="rgba(255,138,76,0.18)", name="80% interval", hoverinfo="skip")
        fig.add_scatter(
            x=forecast["month"], y=forecast["forecast"], name="Forecast", mode="lines+markers",
            line=dict(color=ORANGE, width=3, dash="dot"), marker=dict(size=8, color=ORANGE),
            hovertemplate="%{x|%b %Y} forecast<br><b>R$ %{y:,.0f}</b><extra></extra>",
        )
    fig.update_yaxes(tickprefix="R$ ", tickformat="~s")
    return _style(fig, "Monthly sales", height=400)


def top_states(orders: pd.DataFrame, n: int = 10) -> go.Figure:
    by_state = orders.groupby("customer_state")["order_value"].sum().nlargest(n).reset_index()
    fig = px.bar(by_state, x="customer_state", y="order_value", color="order_value",
                 color_continuous_scale=GRADIENT, labels={"customer_state": "State", "order_value": "Sales (BRL)"})
    fig.update_traces(marker_cornerradius=8, hovertemplate="%{x}<br><b>R$ %{y:,.0f}</b><extra></extra>")
    fig.update_coloraxes(showscale=False)
    fig.update_yaxes(tickprefix="R$ ", tickformat="~s")
    return _style(fig, f"Top {n} states by sales", height=360)


def payment_mix(orders: pd.DataFrame) -> go.Figure:
    pay = orders["main_payment_type"].value_counts().reset_index()
    pay["main_payment_type"] = pay["main_payment_type"].str.replace("_", " ").str.capitalize()
    fig = go.Figure(go.Pie(labels=pay["main_payment_type"], values=pay["count"], hole=0.62, sort=False,
                           marker=dict(colors=[INDIGO, ORANGE, TEAL, VIOLET]),
                           textinfo="percent", hovertemplate="%{label}<br>%{value:,} orders<extra></extra>"))
    top = pay.iloc[0]
    fig.add_annotation(text=f"<b>{top['count'] / pay['count'].sum():.1%}</b><br>{top['main_payment_type']}",
                       showarrow=False, font=dict(size=15))
    fig = _style(fig, "How customers pay", height=360)
    fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.02, xanchor="center", x=0.5))
    return fig


def category_sales(items: pd.DataFrame, n: int = 15) -> go.Figure:
    cats = (items.groupby("category").agg(revenue=("price", "sum"), orders=("order_id", "nunique"),
                                          avg_review=("review_score", "mean"))
            .nlargest(n, "revenue").iloc[::-1].reset_index())
    cats["category"] = cats["category"].str.replace("_", " ")
    fig = px.bar(cats, x="revenue", y="category", orientation="h", color="avg_review",
                 color_continuous_scale=["#FF5C8A", "#FFC145", "#22C3A6"], range_color=(3.5, 4.5),
                 labels={"revenue": "Product revenue (BRL)", "category": "", "avg_review": "Avg review"},
                 custom_data=["orders", "avg_review"])
    fig.update_traces(marker_cornerradius=6,
                      hovertemplate="%{y}<br><b>R$ %{x:,.0f}</b><br>%{customdata[0]:,} orders · "
                                    "%{customdata[1]:.2f} stars<extra></extra>")
    fig.update_xaxes(tickprefix="R$ ", tickformat="~s", gridcolor="rgba(128,128,160,0.18)", showgrid=True)
    fig.update_yaxes(showgrid=False)
    return _style(fig, "Categories by revenue (colour = average review)", height=max(420, 28 * n))


def seller_states(items: pd.DataFrame, n: int = 10) -> go.Figure:
    sellers = items.groupby("seller_state")["price"].sum().nlargest(n).reset_index()
    fig = px.bar(sellers, x="seller_state", y="price", color_discrete_sequence=[TEAL],
                 labels={"seller_state": "Seller state", "price": "Product revenue (BRL)"})
    fig.update_traces(marker_cornerradius=8, hovertemplate="%{x}<br><b>R$ %{y:,.0f}</b><extra></extra>")
    fig.update_yaxes(tickprefix="R$ ", tickformat="~s")
    return _style(fig, "Where the sellers are", height=340)


def rfm_treemap(segments: pd.DataFrame) -> go.Figure:
    # colours are computed here (light = low spend, deep indigo = high spend) instead of a colour scale,
    # which would also paint an empty "root" box around the tiles
    spend = segments["avg_spend"]
    scaled = ((spend - spend.min()) / ((spend.max() - spend.min()) or 1)).tolist()
    colors = sample_colorscale(["#8FA2FF", INDIGO, "#2B2E83"], scaled)
    fig = go.Figure(go.Treemap(
        labels=segments["segment"], parents=[""] * len(segments), values=segments["customers"],
        customdata=segments[["avg_spend", "pct_revenue"]].to_numpy(),
        marker=dict(colors=colors, cornerradius=6, line=dict(width=2, color="rgba(128,128,160,0.25)")),
        texttemplate="<b>%{label}</b><br>%{value:,} customers<br>avg R$ %{customdata[0]:,.0f}",
        textfont=dict(color="white", size=14),
        hovertemplate="<b>%{label}</b><br>%{value:,} customers<br>avg spend R$ %{customdata[0]:,.0f}"
                      "<br>%{customdata[1]:.1f}% of revenue<extra></extra>",
        tiling=dict(pad=4), pathbar=dict(visible=False),
    ))
    return _style(fig, "Customers per segment (darker = higher average spend)", height=420)


def cohort_heatmap(cohorts: pd.DataFrame, max_month: int = 6) -> go.Figure:
    coh = cohorts[cohorts["month_number"].between(1, max_month)]
    matrix = coh.pivot(index="cohort_month", columns="month_number", values="retention_rate") * 100
    matrix.index = pd.to_datetime(matrix.index).strftime("%Y-%m")
    fig = px.imshow(matrix, text_auto=".1f", aspect="auto", color_continuous_scale=["#EEF1FF", INDIGO, "#2B2E83"],
                    labels={"x": "Months after first purchase", "y": "First purchase month", "color": "% buying again"})
    fig.update_xaxes(tickvals=list(matrix.columns), ticktext=[f"M+{m}" for m in matrix.columns], side="top", title=None)
    return _style(fig, "Repeat purchases by first-purchase month", height=560)


def delivery_reviews(orders: pd.DataFrame) -> go.Figure:
    o = orders.dropna(subset=["review_score", "is_late"]).copy()
    o["delivery"] = o["is_late"].astype(bool).map({True: "Late", False: "On time"})
    comp = o.groupby("delivery").agg(avg_review=("review_score", "mean"),
                                     bad=("review_score", lambda s: (s <= 2).mean() * 100)).reindex(["On time", "Late"])
    fig = go.Figure()
    fig.add_bar(x=comp.index, y=comp["avg_review"], name="Average review (stars)", marker_color=[INDIGO, ORANGE],
                marker_cornerradius=10, text=comp["avg_review"].map("{:.2f} ★".format), textposition="outside",
                hovertemplate="%{x}: %{y:.2f} stars<extra></extra>")
    fig.update_yaxes(range=[0, 5.4], title="Average review")
    fig.update_layout(showlegend=False)
    for x, bad in comp["bad"].items():
        fig.add_annotation(x=x, y=0.35, text=f"{bad:.0f}% bad reviews", showarrow=False,
                           font=dict(color="white", size=13))
    return _style(fig, "Late deliveries get far worse reviews", height=380)


def delivery_by_state(orders: pd.DataFrame) -> go.Figure:
    late_num = orders["is_late"].astype("float")  # True/False/empty -> 1/0/NaN, so the colour scale is continuous
    days = (orders.assign(late_num=late_num).groupby("customer_state")
            .agg(avg_days=("delivery_days", "mean"), late=("late_num", "mean"))
            .sort_values("avg_days").reset_index())
    days["late"] *= 100
    fig = px.bar(days, x="customer_state", y="avg_days", color="late",
                 color_continuous_scale=["#22C3A6", "#FFC145", "#FF5C8A"],
                 labels={"customer_state": "State", "avg_days": "Average delivery days", "late": "% late"})
    fig.update_traces(marker_cornerradius=5)
    return _style(fig, "Delivery time by customer state (colour = % late)", height=380)
