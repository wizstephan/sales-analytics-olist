# Power BI build guide

This guide rebuilds the dashboard in **Power BI Desktop** (free, Windows) from the CSV files the
pipeline writes to `data/exports/`. Plan about 2 to 3 hours the first time. Every step is something you
can explain in an interview.

The finished file goes in `powerbi/olist_sales.pbix`. Add screenshots of each page to `powerbi/screenshots/`
and link them in the README: recruiters look at pictures first.

---

## 0. Before you start

1. Run the pipeline once: `python run_pipeline.py`. Check that `data/exports/` holds 9 CSV files.
2. Install Power BI Desktop from the Microsoft Store.
3. File > Options and settings > Options > Regional settings: set the locale to **English (United States)**
   so dots are read as decimal separators.

## 1. Load the data (Power Query)

Home > Get data > Text/CSV, then for each file click **Transform Data** (not Load):

| File | Keep as table name |
|---|---|
| fct_orders.csv | fct_orders |
| fct_order_items.csv | fct_order_items |
| dim_customers.csv | dim_customers |
| dim_products.csv | dim_products |
| dim_sellers.csv | dim_sellers |
| dim_date.csv | dim_date |
| mart_customer_rfm.csv | mart_customer_rfm |
| mart_cohort_retention.csv | mart_cohort_retention |
| forecast.csv | forecast |

In the Power Query editor, fix the types (click the icon left of each column name):

* **Text**: every `*_id` column, `zip_code_prefix` (otherwise "01037" becomes 1037), `state`, `city`, `category`.
* **Date**: `purchase_date`, `purchase_month`, `date_day`, `month_start`, `first_purchase_date`, `cohort_month`, `last_purchase_date`, `forecast[month]`.
* **Date/Time**: `purchased_at`, `approved_at`, `shipped_at`, `delivered_at`, `estimated_delivery_at`.
* **True/False**: `is_valid_sale`, `is_late`, `is_repeat_purchase`, `is_repeat_customer`, `review_has_comment`, `is_weekend`, `in_analysis_window`.
* **Decimal number**: money columns (`order_value`, `price`, `freight_value`, `product_revenue`, `monetary`, `lifetime_value`, `retention_rate`...).
* **Whole number**: counts, scores and `review_score`.

**Merge the RFM segment into the customer table** (so there is one customer table, not two):

1. Select `dim_customers` > Home > Merge Queries.
2. Second table `mart_customer_rfm`, match on `customer_unique_id` both sides, join kind *Left outer*.
3. Expand the new column and keep only `segment`, `r_score`, `f_score`, `m_score`, `rfm_code`. Untick "Use original column name as prefix".
4. Right-click `mart_customer_rfm` > untick **Enable load** (it is now inside `dim_customers`).

Click **Close & Apply**.

> Interview line: "I did type fixes and the RFM merge in Power Query so the model stays a clean star schema."

## 2. The data model (star schema)

Model view. Delete any relationship Power BI guessed, then create these (all *Many to one*, single direction):

| From (many) | To (one) |
|---|---|
| fct_orders[customer_unique_id] | dim_customers[customer_unique_id] |
| fct_orders[purchase_date] | dim_date[date_day] |
| fct_order_items[purchase_date] | dim_date[date_day] |
| fct_order_items[product_id] | dim_products[product_id] |
| fct_order_items[seller_id] | dim_sellers[seller_id] |
| fct_order_items[customer_unique_id] | dim_customers[customer_unique_id] |
| forecast[month] | dim_date[date_day] |

`mart_cohort_retention` stays on its own (it is already a summary table).

Then:

* Select `dim_date` > Table tools > **Mark as date table** > column `date_day`.
* In `dim_date`, select `year_month` > Column tools > Sort by column > `month_start`. Do the same for `month_name` (sort by `month`) and `day_name` (sort by `day_of_week`).
* Hide the id columns in the fact tables (right-click > Hide in report view) so report builders use dimensions.

Why two fact tables and no link between them? `fct_orders` is one row per order (money, delivery, review),
`fct_order_items` is one row per product line (category, seller). Linking them directly would create two
filter paths to `dim_customers`, which Power BI rejects as ambiguous. Shared dimensions are the standard fix.

```
            dim_date
           /   |    \
 fct_orders  forecast  fct_order_items --- dim_products
       \                 /        \
        dim_customers ---          dim_sellers
```

## 3. Measures

1. Home > Enter data > name it `_Measures` > Load. (Delete its "Column1" once you have one measure.)
2. Open `powerbi/measures.dax`. For each measure: select `_Measures` > New measure > paste > Enter.
3. Format: `Sales (GMV)`, `Product Revenue`, `Average Order Value` etc. as currency **R$** with 0 decimals;
   every `%` measure as Percentage with 1 decimal; `Average Review` as decimal with 2 decimals.
4. Put measures into display folders (Model view > Properties > Display folder): Sales, Customers,
   Delivery, Time intelligence, Products, RFM, Forecast.

Check your numbers against the Streamlit dashboard for the full period (Jan 2017 to Aug 2018):
**Sales (GMV) about R$ 15.69 M, Orders 97,910, Customers 94,707, Average Review 4.12, Late Delivery Rate 6.8%.**
If yours differ, a filter or a type is wrong.

## 4. Report pages

Theme: View > Themes > Customize: primary `#2F6DB5`, secondary `#E07B39`. Canvas 16:9.

On **every page** add a page-level filter: `dim_date[in_analysis_window]` is **True** (2016 and Sept-Oct 2018 have almost no data).
Add two slicers you sync across pages (View > Sync slicers): `dim_date[year_month]` (between) and `dim_customers[state]` (dropdown).

### Page 1: Executive overview
* 6 cards: Sales (GMV), Orders, Customers, Average Order Value, Average Review, Late Delivery Rate.
* Line chart: X `dim_date[year_month]`, Y `Sales (GMV)`, `Sales 3M Moving Average`, `Forecast Sales`.
  Format the forecast line dashed and orange. Add `Forecast Low 80` and `Forecast High 80` as an error band
  (Format > Error bars) or as thin dotted lines.
* Clustered bar: Axis `dim_customers[state]`, value `Sales (GMV)`, Top N filter = 10.
* Donut: Legend `fct_orders[main_payment_type]`, value `Orders`.
* Card with `Selected Period` as a subtitle.

### Page 2: Products and sellers
* Bar: `dim_products[category]` by `Item Revenue`, filter `Category Rank` <= 15, colour saturation by `Average Review`.
* Table: category, Item Revenue, Category Share %, Items Sold, Average Review.
* Bar: `dim_sellers[state]` by `Item Revenue`.
* Card: Active Sellers.

### Page 3: Customers
* Treemap: Group `dim_customers[segment]`, values `Segment Customers`, tooltip `Segment Revenue Share %`.
* Matrix (cohort table): Rows `mart_cohort_retention[cohort_month]`, Columns `mart_cohort_retention[month_number]`
  (filter 1 to 6), Values `Retention %`. Format > Cell elements > Background colour > gradient (white to blue).
* Line: `dim_date[year_month]` with `New Customers` and `Returning Customers`.
* Card: Repeat Customer Rate.

### Page 4: Delivery and satisfaction
* Clustered column: Axis `fct_orders[is_late]`, values `Average Review` and `% Bad Reviews`.
* Bar: `dim_customers[state]` by `Average Delivery Days`, colour by `Late Delivery Rate`.
* Line: `dim_date[year_month]` with `Late Delivery Rate` and `Average Review` (secondary axis). The dips in
  review match the spikes in late deliveries (Nov 2017, Feb-Mar 2018).

## 5. Finish

* Add a short text box on page 1 with the 3 main findings (see the README).
* Save as `powerbi/olist_sales.pbix`, export pages as images (File > Export > PDF, or screenshots).
* Optional: publish to the Power BI service and use **Publish to web** only if your account allows it;
  otherwise the screenshots plus the Streamlit link are enough for recruiters.

## Interview questions you should be ready for

* **Why a star schema?** Fast, simple filters; each dimension filters the facts in one direction.
* **Why mark a date table?** Time intelligence functions (DATEADD, SAMEPERIODLASTYEAR, TOTALYTD) need a continuous calendar.
* **CALCULATE in one sentence?** It evaluates an expression after changing the filter context.
* **Why is Repeat Customer Rate a measure and not a column?** It depends on the dates and states selected, so it must be computed at query time.
* **Why not use the payment table for revenue?** Payments include instalment interest and vouchers; the item prices are the clean sales figure, and a dbt test checks orders and items add up.
