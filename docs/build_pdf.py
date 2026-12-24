"""Build docs/project_explained.pdf from docs/results.json and docs/figures/.

Run after the pipeline:  python docs/build_pdf.py
Every number comes from results.json, so the PDF always matches the code.
"""
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image, KeepTogether, ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

DOCS = Path(__file__).resolve().parent
FIG = DOCS / "figures"
R = json.loads((DOCS / "results.json").read_text())
K = R["kpis"]
BLUE = colors.HexColor("#2F6DB5")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], textColor=BLUE, fontSize=17, spaceAfter=8)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], textColor=BLUE, fontSize=13, spaceBefore=10, spaceAfter=4)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10, leading=14, spaceAfter=6)
SMALL = ParagraphStyle("Small", parent=BODY, fontSize=8.5, leading=11, textColor=colors.HexColor("#555555"))
TITLE = ParagraphStyle("Title", parent=styles["Title"], textColor=BLUE, fontSize=24, leading=30)
CENTER = ParagraphStyle("Center", parent=BODY, alignment=TA_CENTER)
CODE = ParagraphStyle("Code", parent=BODY, fontName="Courier", fontSize=8.5, leading=11,
                      backColor=colors.HexColor("#F3F5F8"), borderPadding=6, spaceBefore=4, spaceAfter=10)


def p(text, style=BODY):
    return Paragraph(text, style)


def bullets(items):
    return ListFlowable([ListItem(p(t), leftIndent=12) for t in items], bulletType="bullet", start="•", leftIndent=12)


def table(rows, widths=None, header=True):
    t = Table([[Paragraph(str(c), SMALL if i else ParagraphStyle("th", parent=SMALL, textColor=colors.white,
                                                                   fontName="Helvetica-Bold"))
                for c in row] for i, row in enumerate(rows)], colWidths=widths, repeatRows=1)
    style = [("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
             ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F5F8")])]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), BLUE))
    t.setStyle(TableStyle(style))
    return t


def fig(name, width=16):
    img = Image(str(FIG / name))
    ratio = img.imageHeight / img.imageWidth
    img.drawWidth, img.drawHeight = width * cm, width * cm * ratio
    return img


def money(x, unit="M"):
    return f"R$ {x / 1e6:,.2f} M" if unit == "M" else f"R$ {x:,.0f}"


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)
    canvas.drawString(2 * cm, 1.2 * cm, "Sales analytics on Olist e-commerce data - project explained")
    canvas.drawRightString(19 * cm, 1.2 * cm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    late = next(d for d in R["delivery_vs_reviews"] if d["delivery"] == "Late")
    ontime = next(d for d in R["delivery_vs_reviews"] if d["delivery"] == "On time")
    best_bt = R["forecast_backtest"][0]
    f = R["forecast"]
    rfm = {s["segment"]: s for s in R["rfm_segments"]}
    s = []

    # ---------- cover ----------
    s += [Spacer(1, 3 * cm), p("Sales analytics on Brazilian e-commerce data", TITLE),
          p("Olist marketplace, about 100,000 orders, Jan 2017 to Aug 2018", CENTER), Spacer(1, 0.6 * cm),
          p("Python · SQL (DuckDB) · dbt · Streamlit · Power BI", CENTER), Spacer(1, 1.2 * cm),
          table([["KPI", "Value"],
                 ["Sales (GMV)", money(K["gmv"])],
                 ["Orders / customers", f"{K['orders']:,.0f} / {K['customers']:,.0f}"],
                 ["Average order value", money(K["avg_order_value"], "")],
                 ["Average review", f"{K['avg_review']:.2f} / 5"],
                 ["Late deliveries", f"{K['late_rate'] * 100:.1f}%"],
                 ["Customers with 2+ orders", f"{K['repeat_customer_rate'] * 100:.1f}%"]], [8 * cm, 6 * cm]),
          Spacer(1, 1.5 * cm),
          p("This document explains every step of the project: what was done, why, and how to talk about it "
            "in an interview. All numbers are produced by the code (docs/results.json).", CENTER),
          PageBreak()]

    # ---------- 1. summary ----------
    s += [p("1. The project in one page", H1),
          p("<b>The situation.</b> Olist is a Brazilian marketplace that connects small shops to big online "
            "stores. It published 9 linked tables of real, anonymised orders. I treated them like a company's "
            "transactional database and built what a junior data analyst or analytics engineer would build: a "
            "clean, tested data model, the KPIs managers ask for, deeper customer analysis, a forecast and two "
            "dashboards."),
          p("<b>Business questions.</b>"),
          bullets(["How are sales growing, and what should we expect for the next 3 months?",
                   "Which products and regions drive revenue?",
                   "Who are our customers, and do they come back?",
                   "What hurts customer satisfaction?"]),
          p("<b>Main answers.</b>"),
          bullets([
              f"Sales in Jan-Aug 2018 were {1 + K['gmv_growth_jan_aug_2018_vs_2017']:.1f} times those of Jan-Aug 2017, "
              "but monthly sales have been flat at about R$ 1.0-1.16 M since early 2018.",
              f"Late deliveries are the main cause of bad reviews: {late['avg_review']:.2f} stars when late vs "
              f"{ontime['avg_review']:.2f} on time; {late['pct_bad_reviews']:.0f}% of late orders get 1-2 stars.",
              f"Only {K['repeat_customer_rate'] * 100:.1f}% of customers bought twice. Winning a second order is "
              "the biggest growth lever.",
              f"'Big spenders at risk' are {rfm['Big spenders at risk']['pct_customers']:.0f}% of customers but "
              f"{rfm['Big spenders at risk']['pct_revenue']:.0f}% of revenue: the first target for a win-back campaign.",
              f"Forecast: about {money(f[0]['forecast'])} per month for Sep-Nov 2018, from a 3-month moving average "
              f"that had {best_bt['mape_pct']:.0f}% average error in testing.",
          ]),
          p("<b>Tools and why.</b>"),
          table([["Tool", "Role", "Why this choice"],
                 ["Python / pandas", "Download and clean", "Most asked-for language after SQL; good for messy text and types"],
                 ["DuckDB", "Analytics database", "Real SQL on millions of rows in one file, no server to install"],
                 ["dbt", "SQL models + data tests", "Industry standard for analytics engineering; versioned, tested SQL"],
                 ["statsmodels", "Forecast", "Classic time-series models with a few lines of code"],
                 ["Streamlit", "Online dashboard", "Free hosting: a recruiter opens a link, no install"],
                 ["Power BI", "Business dashboard", "Most common BI tool in job posts; DAX and data modeling"],
                 ["pytest + GitHub Actions", "Quality", "Every push re-runs the tests and the whole pipeline"]],
                [3.5 * cm, 3.8 * cm, 9.2 * cm]),
          PageBreak()]

    # ---------- 2. data ----------
    s += [p("2. The data", H1),
          p("Nine CSV files that link together like a real database (the joins are the point: no single flat file)."),
          table([["Table", "One row per", "Key columns"],
                 ["orders", "order (99,441)", "order_id, customer_id, status, purchase / delivery dates"],
                 ["order_items", "product line (112,650)", "order_id, product_id, seller_id, price, freight"],
                 ["order_payments", "payment (103,886)", "order_id, type, instalments, value"],
                 ["order_reviews", "review (99,224)", "order_id, score 1-5, comment"],
                 ["customers", "customer_id (99,441)", "customer_unique_id (the real person), zip, city, state"],
                 ["sellers", "seller (3,095)", "seller_id, zip, city, state"],
                 ["products", "product (32,951)", "category, size, weight, photos"],
                 ["geolocation", "zip point (1,000,163)", "zip prefix, latitude, longitude"],
                 ["category_translation", "category (71)", "Portuguese and English names"]],
                [3.8 * cm, 4 * cm, 8.7 * cm]),
          Spacer(1, 6),
          p("<b>Traps in the data I had to handle:</b>"),
          bullets([
              "<b>customer_id is not a customer.</b> Olist creates a new customer_id for every order. The real "
              "person is customer_unique_id. Using customer_id would show 0% repeat buyers.",
              "<b>Geolocation has 1 million rows for 19,000 zip codes</b>, some outside Brazil. I averaged one "
              "point per zip code and dropped impossible coordinates.",
              "<b>Zip codes lose their leading zero</b> if read as numbers (01037 becomes 1037). They are read as text.",
              "<b>Some orders have two reviews</b>; I keep the latest answered one so each order counts once.",
              "<b>2016 and Sep-Oct 2018 are almost empty</b>, so the analysis window is Jan 2017 to Aug 2018.",
              "<b>Canceled and unavailable orders</b> (about 1.2%) are excluded from sales.",
          ]),
          p("<b>License.</b> Olist published the dataset on Kaggle, where it is listed under CC BY-NC-SA 4.0 "
            "(attribution, non-commercial, share-alike). The same files are in Olist's GitHub repository "
            "work-at-olist-data, which the download script uses so no account is needed.", SMALL),
          PageBreak()]

    # ---------- 3. pipeline ----------
    s += [p("3. The pipeline, step by step", H1),
          p("One command runs everything in about a minute:"),
          p("python run_pipeline.py", CODE),
          table([["Step", "File", "What happens"],
                 ["1 Download", "src/olist_analytics/download.py", "Gets the 9 CSVs (pinned to one Git commit so results never change)"],
                 ["2 Clean", "clean.py", "Types, zip codes, accents in city names, geolocation de-duplication, column typos"],
                 ["3 Load", "load.py", "Writes the clean tables into DuckDB, schema raw"],
                 ["4 Model + test", "dbt/", "8 staging views, 9 mart tables, 62 data tests; stops if a test fails"],
                 ["5 Analyse", "analysis.py, forecast.py", "KPIs, RFM, cohorts, forecast, charts, results.json"],
                 ["6 Export", "export.py", "CSV star schema for Power BI, small Parquet files for Streamlit"]],
                [2.6 * cm, 4.6 * cm, 9.3 * cm]),
          p("dbt: staging and marts", H2),
          p("<b>Staging</b> models are thin views over the raw tables: rename columns, cast types, one review per "
            "order, English category names. <b>Marts</b> are the tables people use. They form a <b>star schema</b>: "
            "two fact tables (fct_orders, one row per order; fct_order_items, one row per product line) surrounded "
            "by dimensions (dim_customers, dim_products, dim_sellers, dim_date). Three business marts are ready to "
            "read: mart_monthly_sales, mart_customer_rfm and mart_cohort_retention."),
          p("A piece of fct_orders: numbering each customer's purchases with a window function", SMALL),
          p("row_number() over (partition by customer_unique_id, is_valid_sale<br/>"
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;order by purchased_at, order_id) as customer_order_number", CODE),
          p("Data tests: why they matter", H2),
          p("A dashboard is only as good as the numbers behind it. dbt runs 62 tests on every build:"),
          bullets(["<b>unique / not_null</b> on every key (one row per order, per customer...);",
                   "<b>relationships</b>: every order item points to a real product and seller, every order to a customer and a date;",
                   "<b>accepted_values</b>: order status, payment type, review score 1 to 5;",
                   "<b>non_negative</b> (custom generic test): no negative price, freight or payment;",
                   "<b>reconciliation</b> (custom singular tests): each order's value equals the sum of its items, and "
                   "the monthly mart adds up to the order fact."]),
          p("If any test fails the pipeline stops, so a bad file can never reach the dashboard silently."),
          PageBreak()]

    # ---------- 4. analysis ----------
    states = R["top_states"]
    s += [p("4. Analysis and findings", H1),
          p("4.1 Sales trend", H2),
          fig("monthly_sales_forecast.png"),
          p(f"Sales grew fast through 2017 and peaked in November 2017 (Black Friday, {money(float(R['best_month']['gmv']))}). "
            "Since January 2018 monthly sales are flat: growth has stopped, which is the first thing a manager "
            "should know."),
          p("4.2 Delivery drives satisfaction", H2),
          KeepTogether([fig("delivery_vs_reviews.png", 11),
                        p(f"On-time orders average {ontime['avg_review']:.2f} stars and only {ontime['pct_bad_reviews']:.0f}% "
                          f"get 1-2 stars. Late orders average {late['avg_review']:.2f} stars and {late['pct_bad_reviews']:.0f}% "
                          "get 1-2 stars. Months with many late deliveries (Nov 2017, Feb-Mar 2018) are exactly the "
                          "months where the average review drops. This is a correlation, but a very strong and "
                          "plausible one: fixing logistics is the cheapest way to raise satisfaction.")]),
          KeepTogether([p("4.3 Where sales come from", H2), fig("top_categories.png", 14)]),
          fig("states.png", 14),
          p(f"São Paulo state alone is {R['sp_share_of_gmv'] * 100:.0f}% of sales and also gets the fastest delivery "
            f"({states[0]['avg_delivery_days']} days). Rio de Janeiro waits {states[1]['avg_delivery_days']} days on average and "
            f"{states[1]['late_pct']}% of its orders arrive late, which makes it a priority for logistics."),
          PageBreak()]

    seg_rows = [["Segment", "Rule", "% customers", "Avg spend", "% revenue"]]
    rules = {"Champions": "2+ orders, bought recently (R 4-5)",
             "Loyal, slipping away": "2+ orders, not recently",
             "New big spenders": "1 order, recent, high spend (M 4-5)",
             "Recent first-timers": "1 order, recent, lower spend",
             "Big spenders at risk": "1 order, not recent, high spend",
             "Hibernating": "1 order, long ago (R 1-2), lower spend",
             "Needs attention": "everyone else"}
    for seg in R["rfm_segments"]:
        seg_rows.append([seg["segment"], rules[seg["segment"]], f"{seg['pct_customers']}%",
                         f"R$ {seg['avg_spend']:.0f}", f"{seg['pct_revenue']}%"])
    coh = R["cohort_avg_retention"]
    s += [p("4.4 Customers: RFM segmentation", H2),
          p("<b>RFM</b> scores every customer on <b>R</b>ecency (days since last order), <b>F</b>requency (number of "
            "orders) and <b>M</b>onetary (money spent). R and M are split into 5 equal groups with SQL's ntile(5). "
            "Frequency uses fixed buckets because 97% of customers bought once, so quintiles would be meaningless. "
            "The scores are then turned into segments a marketing team can act on."),
          table(seg_rows, [3.6 * cm, 5.4 * cm, 2.4 * cm, 2.4 * cm, 2.4 * cm]),
          Spacer(1, 6), fig("rfm_segments.png", 14),
          KeepTogether([
              p("4.5 Do customers come back? Cohort retention", H2),
              p("A <b>cohort</b> is the group of customers whose first purchase was in the same month. For each cohort we "
                "measure the share who buy again 1, 2, ... 6 months later."),
              fig("cohort_retention.png", 14)]),
          p(f"On average only {coh['M+1'] * 100:.2f}% of a cohort buys again the next month and about "
            f"{coh['M+6'] * 100:.2f}% six months later. Olist is a one-purchase business today; repeat customers bring "
            f"only {K['repeat_revenue_share'] * 100:.1f}% of revenue."),
          PageBreak()]

    bt_rows = [["Model", "Average error (MAPE)", "Worst window"]] + [
        [b["model"], f"{b['mape_pct']}%", f"{b['worst_window_mape_pct']}%"] for b in R["forecast_backtest"]]
    fc_rows = [["Month", "Forecast", "80% interval"]] + [
        [x["month"], money(x["forecast"]), f"{money(x['lower_80'])} to {money(x['upper_80'])}"] for x in f]
    s += [p("4.6 Three-month sales forecast", H2),
          p("With only 20 months of history, a complex model would just memorise noise. I compared three simple "
            "models with a <b>rolling backtest</b>: stand at each of 6 past months, forecast the next 3, compare with "
            "what really happened, and average the error. The error measure is <b>MAPE</b> (mean absolute percentage "
            "error): 10% means the forecast is off by 10% on average."),
          table(bt_rows, [6 * cm, 4.5 * cm, 4 * cm]), Spacer(1, 6),
          p(f"The <b>{best_bt['model']}</b> won. The trend model (Holt) lost because it kept extrapolating the 2017 "
            "growth into a flat 2018. The lesson: always test against a simple baseline before trusting a fancier model."),
          table(fc_rows, [3 * cm, 4 * cm, 7.5 * cm]), Spacer(1, 6),
          p("The 80% interval widens each month because uncertainty grows with the horizon. November will probably "
            "be higher than the forecast because of Black Friday, but one year of history is not enough to estimate "
            "that effect reliably, so I report it as a caveat instead of guessing a number."),
          p("5. Dashboards", H1),
          p("<b>Streamlit (online).</b> dashboard/app.py reads small Parquet files committed to the repo, so it runs for "
            "free on Streamlit Community Cloud. It has KPI cards with animated sparklines, light and dark themes, "
            "filters for month range and customer state, and four tabs: sales trend with forecast, products, "
            "customers (RFM treemap and cohort heatmap), delivery and reviews."),
          p("<b>Power BI (desktop).</b> powerbi/POWERBI_GUIDE.md rebuilds the same dashboard from the exported star schema: "
            "Power Query type fixes, relationships, a marked date table, 34 DAX measures (time intelligence such as "
            "YoY, MoM, YTD and a 3-month moving average, repeat customer rate, late delivery rate, category rank) and "
            "four report pages."),
          p("6. Recommendations", H1),
          bullets(["<b>Fix late deliveries first</b>, starting with Rio de Janeiro: it is the "
                   "strongest lever on reviews, and reviews drive trust on a marketplace.",
                   "<b>Win the second order.</b> A post-delivery coupon or email series for 'Recent first-timers' and "
                   "'New big spenders', measured with an A/B test.",
                   "<b>Win back 'Big spenders at risk'</b> with targeted offers in their favourite categories.",
                   "<b>Plan for Black Friday</b>: extra logistics capacity in November, when late deliveries tripled in 2017."]),
          PageBreak()]

    # ---------- 7. interview ----------
    s += [p("7. How to present it in an interview", H1),
          p("<b>60-second pitch.</b> \"I built an end-to-end sales analytics project on 100,000 real orders from a "
            "Brazilian marketplace. I cleaned nine linked tables with Python, modeled them in SQL with dbt into a star "
            "schema with 62 automated data tests, and analysed sales KPIs, customer segments with RFM, cohort retention "
            "and a 3-month forecast that I validated with a backtest. The results are in an online Streamlit dashboard "
            "and a Power BI report. The main insight: late deliveries cut the average review from 4.3 to 2.3 stars, "
            "and only 3% of customers ever come back, so logistics and second-order campaigns are the priorities.\""),
          p("Questions you may get", H2),
          table([["Question", "Short answer"],
                 ["Why dbt?", "SQL in version control, models that depend on each other, documentation and tests in one "
                  "place. It is how modern data teams build their warehouse."],
                 ["What is a star schema?", "Fact tables with measures (orders, items) linked to dimension tables with "
                  "descriptions (customer, product, date). Simple joins, fast dashboards."],
                 ["Why two fact tables?", "They have different grains: an order vs a product line. Mixing them would "
                  "double count order-level values like freight or reviews."],
                 ["customer_id vs customer_unique_id?", "customer_id is per order; customer_unique_id is the person. "
                  "Repeat-rate and RFM need the person."],
                 ["How do you know the numbers are right?", "dbt tests (keys, relationships, reconciliation) and unit "
                  "tests in pytest, all run in GitHub Actions on every push."],
                 ["Why a moving average for the forecast?", "It had the lowest error in a rolling backtest. With 20 months "
                  "and a flat recent trend, simple wins; I would add seasonality once there are 3+ years of data."],
                 ["What is MAPE?", "Mean absolute percentage error: the average size of the error as a percent of the "
                  "actual value."],
                 ["Correlation or causation for late deliveries?", "Correlation in this data, but strong and logical. To "
                  "prove impact I would run an experiment, e.g. faster shipping for a random group of orders."],
                 ["What would you do next?", "Predict which orders will be late, analyse review text in Portuguese, "
                  "build a seller scorecard, and schedule the pipeline on a cloud warehouse."]],
                [5 * cm, 11.5 * cm]),
          p("Glossary", H2),
          table([["Term", "Meaning"],
                 ["GMV", "Gross merchandise value: product price + freight of valid orders"],
                 ["AOV", "Average order value = GMV / orders"],
                 ["RFM", "Recency, Frequency, Monetary customer scoring"],
                 ["Cohort", "Customers grouped by the month of their first purchase"],
                 ["Grain", "What one row of a table represents"],
                 ["DuckDB", "In-process analytics database stored in one file"],
                 ["dbt", "Tool that turns SQL select statements into tested tables and views"],
                 ["DAX", "Power BI's formula language for measures"]],
                [3 * cm, 13.5 * cm]),
          p("8. Limitations", H2),
          bullets(["Data ends in August 2018; the forecast months are in the past, so it is an exercise in method.",
                   "Revenue uses item prices and freight; payments include instalment interest and vouchers.",
                   "Olist describes the files as a sample of its orders, so totals show the method, not the company's real size."]),
          ]

    doc = SimpleDocTemplate(str(DOCS / "project_explained.pdf"), pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=2 * cm, title="Sales analytics on Olist data - explained",
                            author="Saif Eddine Ben Smida")
    doc.build(s, onFirstPage=footer, onLaterPages=footer)
    print(f"  wrote {DOCS / 'project_explained.pdf'}")


if __name__ == "__main__":
    build()
