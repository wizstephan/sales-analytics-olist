"""Step 5 - business analysis on top of the dbt marts.

Produces:
* docs/results.json  - every number quoted in the README and the PDF (nothing typed by hand);
* docs/figures/*.png - the charts used in the README and the PDF;
* data/forecast.csv  - the 3-month forecast.
"""
from __future__ import annotations

import json

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from . import forecast as fc  # noqa: E402
from .config import DATA_DIR, DUCKDB_PATH, FIGURES_DIR, ROOT  # noqa: E402

BLUE, ORANGE, GREY = "#2F6DB5", "#E07B39", "#9AA5B1"
WINDOW = "purchase_date between date '2017-01-01' and date '2018-08-31' and is_valid_sale"


def _style(ax, title: str):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def headline_kpis(con) -> dict:
    row = con.execute(f"""
        select count(*) as orders,
               count(distinct customer_unique_id) as customers,
               sum(order_value) as gmv,
               sum(product_revenue) as product_revenue,
               avg(order_value) as avg_order_value,
               avg(review_score) as avg_review,
               avg(case when is_late then 1.0 when is_late = false then 0.0 end) as late_rate,
               avg(delivery_days) as avg_delivery_days
        from marts.fct_orders where {WINDOW}
    """).fetchone()
    keys = ["orders", "customers", "gmv", "product_revenue", "avg_order_value", "avg_review", "late_rate", "avg_delivery_days"]
    kpis = dict(zip(keys, row))
    repeat = con.execute(f"""
        select avg(case when n > 1 then 1.0 else 0 end), sum(case when n > 1 then v end) / sum(v)
        from (select customer_unique_id, count(*) n, sum(order_value) v from marts.fct_orders where {WINDOW} group by 1)
    """).fetchone()
    kpis["repeat_customer_rate"], kpis["repeat_revenue_share"] = repeat
    growth = con.execute("""
        select sum(case when month between '2018-01-01' and '2018-08-01' then gmv end)
             / sum(case when month between '2017-01-01' and '2017-08-01' then gmv end) - 1
        from marts.mart_monthly_sales
    """).fetchone()[0]
    kpis["gmv_growth_jan_aug_2018_vs_2017"] = growth
    return {k: round(float(v), 4) for k, v in kpis.items()}


def delivery_vs_reviews(con) -> pd.DataFrame:
    return con.execute(f"""
        select case when is_late then 'Late' else 'On time' end as delivery,
               count(*) as orders,
               round(avg(review_score), 2) as avg_review,
               round(avg(case when review_score <= 2 then 1.0 else 0 end) * 100, 1) as pct_bad_reviews
        from marts.fct_orders
        where {WINDOW} and is_late is not null and review_score is not null
        group by 1 order by 1 desc
    """).df()


def top_categories(con, n: int = 10) -> pd.DataFrame:
    return con.execute(f"""
        select p.category, count(distinct i.order_id) as orders, round(sum(i.price), 0) as product_revenue,
               round(avg(i.review_score), 2) as avg_review
        from marts.fct_order_items i join marts.dim_products p using (product_id)
        where i.{WINDOW}
        group by 1 order by product_revenue desc limit {n}
    """).df()


def sales_by_state(con) -> pd.DataFrame:
    return con.execute(f"""
        select customer_state as state, count(*) as orders, round(sum(order_value), 0) as gmv,
               round(avg(delivery_days), 1) as avg_delivery_days,
               round(avg(case when is_late then 1.0 when is_late = false then 0.0 end) * 100, 1) as late_pct
        from marts.fct_orders where {WINDOW}
        group by 1 order by gmv desc
    """).df()


def payment_mix(con) -> pd.DataFrame:
    return con.execute(f"""
        select main_payment_type as payment_type, count(*) as orders,
               round(count(*) * 100.0 / sum(count(*)) over (), 1) as pct_orders,
               round(avg(max_installments), 1) as avg_installments
        from marts.fct_orders where {WINDOW} and main_payment_type is not null
        group by 1 order by orders desc
    """).df()


def rfm_summary(con) -> pd.DataFrame:
    return con.execute("""
        select segment, count(*) as customers,
               round(count(*) * 100.0 / sum(count(*)) over (), 1) as pct_customers,
               round(avg(recency_days)) as avg_recency_days, round(avg(frequency), 2) as avg_orders,
               round(avg(monetary), 0) as avg_spend,
               round(sum(monetary) * 100.0 / sum(sum(monetary)) over (), 1) as pct_revenue
        from marts.mart_customer_rfm group by 1 order by customers desc
    """).df()


def cohort_matrix(con, max_month: int = 6) -> pd.DataFrame:
    df = con.execute(f"""
        select strftime(cohort_month, '%Y-%m') as cohort, cohort_size, month_number, retention_rate
        from marts.mart_cohort_retention where month_number between 1 and {max_month}
    """).df()
    return df.pivot_table(index=["cohort", "cohort_size"], columns="month_number", values="retention_rate").reset_index()


def make_figures(monthly, forecast_df, delivery, categories, rfm, cohorts, states):
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(monthly["month"], monthly["gmv"] / 1e3, color=BLUE, marker="o", label="Actual")
    ax.plot(forecast_df["month"], forecast_df["forecast"] / 1e3, color=ORANGE, marker="o", linestyle="--", label="Forecast")
    ax.fill_between(forecast_df["month"], forecast_df["lower_80"] / 1e3, forecast_df["upper_80"] / 1e3,
                    color=ORANGE, alpha=0.2, label="80% interval")
    ax.set_ylabel("Sales (thousand BRL)")
    ax.legend(frameon=False)
    _style(ax, "Monthly sales and 3-month forecast")
    fig.tight_layout(); fig.savefig(FIGURES_DIR / "monthly_sales_forecast.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar(delivery["delivery"], delivery["avg_review"], color=[BLUE, ORANGE])
    for x, (v, bad) in enumerate(zip(delivery["avg_review"], delivery["pct_bad_reviews"])):
        ax.text(x, v + 0.05, f"{v:.2f} stars\n{bad:.0f}% bad reviews", ha="center", fontsize=9)
    ax.set_ylim(0, 5.3); ax.set_ylabel("Average review (1-5)")
    _style(ax, "Late deliveries get much worse reviews")
    fig.tight_layout(); fig.savefig(FIGURES_DIR / "delivery_vs_reviews.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    c = categories.sort_values("product_revenue")
    ax.barh(c["category"].str.replace("_", " "), c["product_revenue"] / 1e3, color=BLUE)
    ax.set_xlabel("Product revenue (thousand BRL)")
    _style(ax, "Top 10 categories by revenue")
    ax.grid(axis="x", alpha=0.3); ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(FIGURES_DIR / "top_categories.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    r = rfm.sort_values("customers")
    ax.barh(r["segment"], r["pct_customers"], color=GREY, label="% of customers")
    ax.barh(r["segment"], r["pct_revenue"], color=BLUE, height=0.4, label="% of revenue")
    ax.set_xlabel("%"); ax.legend(frameon=False, loc="lower right")
    _style(ax, "RFM segments: share of customers vs share of revenue")
    ax.grid(axis="x", alpha=0.3); ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(FIGURES_DIR / "rfm_segments.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 5))
    matrix = cohorts.set_index("cohort").drop(columns="cohort_size") * 100
    im = ax.imshow(matrix.to_numpy(), cmap="Blues", aspect="auto")
    ax.set_xticks(range(matrix.shape[1]), [f"M+{m}" for m in matrix.columns])
    ax.set_yticks(range(matrix.shape[0]), matrix.index, fontsize=8)
    for y, row in enumerate(matrix.to_numpy()):
        for x, v in enumerate(row):
            if pd.notna(v):  # empty cells = months that had not happened yet
                ax.text(x, y, f"{v:.1f}", ha="center", va="center", fontsize=7)
    fig.colorbar(im, ax=ax, label="% of cohort buying again")
    ax.set_title("Repeat purchases by first-purchase month (cohorts)", loc="left", fontsize=12, fontweight="bold")
    fig.tight_layout(); fig.savefig(FIGURES_DIR / "cohort_retention.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4))
    s = states.head(10)
    ax.bar(s["state"], s["gmv"] / 1e6, color=BLUE)
    ax2 = ax.twinx(); ax2.plot(s["state"], s["avg_delivery_days"], color=ORANGE, marker="o")
    ax.set_ylabel("Sales (million BRL)"); ax2.set_ylabel("Avg delivery days", color=ORANGE)
    ax2.spines[["top"]].set_visible(False)
    _style(ax, "Top 10 states: sales and delivery time")
    fig.tight_layout(); fig.savefig(FIGURES_DIR / "states.png", dpi=150); plt.close(fig)


def run() -> dict:
    with duckdb.connect(str(DUCKDB_PATH), read_only=True) as con:
        monthly = con.execute("select * from marts.mart_monthly_sales order by month").df()
        kpis = headline_kpis(con)
        delivery = delivery_vs_reviews(con)
        categories = top_categories(con)
        states = sales_by_state(con)
        payments = payment_mix(con)
        rfm = rfm_summary(con)
        cohorts = cohort_matrix(con)

    series = monthly.set_index(pd.to_datetime(monthly["month"]))["gmv"]
    backtest = fc.backtest(series)
    best_model = backtest.iloc[0]["model"]
    forecast_df = fc.final_forecast(series, best_model)
    forecast_df.to_csv(DATA_DIR / "forecast.csv", index=False)
    monthly["month"] = pd.to_datetime(monthly["month"])
    make_figures(monthly, forecast_df, delivery, categories, rfm, cohorts, states)

    cohort_avg = cohorts.drop(columns=["cohort", "cohort_size"]).mean().round(4)
    results = {
        "analysis_window": ["2017-01-01", "2018-08-31"],
        "kpis": kpis,
        "best_month": monthly.loc[monthly["gmv"].idxmax(), ["month", "gmv", "orders"]].astype(str).to_dict(),
        "delivery_vs_reviews": delivery.to_dict("records"),
        "top_categories": categories.to_dict("records"),
        "top_states": states.head(5).to_dict("records"),
        "sp_share_of_gmv": round(float(states.loc[states.state == "SP", "gmv"].sum() / states.gmv.sum()), 4),
        "payment_mix": payments.to_dict("records"),
        "rfm_segments": rfm.to_dict("records"),
        "cohort_avg_retention": {f"M+{k}": float(v) for k, v in cohort_avg.items()},
        "forecast_backtest": backtest.to_dict("records"),
        "forecast": forecast_df.assign(month=forecast_df["month"].dt.strftime("%Y-%m")).to_dict("records"),
    }
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "results.json").write_text(json.dumps(results, indent=2, default=str))
    print(f"  wrote docs/results.json and {len(list(FIGURES_DIR.glob('*.png')))} figures")
    return results


if __name__ == "__main__":
    run()
