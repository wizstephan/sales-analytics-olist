"""Paths and constants shared by every step of the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"          # CSVs exactly as published by Olist
CLEAN_DIR = DATA_DIR / "clean"      # typed, cleaned Parquet files
EXPORT_DIR = DATA_DIR / "exports"   # CSVs for Power BI
DUCKDB_PATH = DATA_DIR / "olist.duckdb"
DBT_DIR = ROOT / "dbt"
DASHBOARD_DATA_DIR = ROOT / "dashboard" / "data"   # small files the online dashboard reads
FIGURES_DIR = ROOT / "docs" / "figures"

# Olist published the dataset on Kaggle and in its own GitHub repository.
# We pin one commit so every run downloads exactly the same files.
OLIST_REPO_COMMIT = "d9e49802f3e92d09ee94ab9ccc5e457f207a8959"
OLIST_BASE_URL = (
    f"https://raw.githubusercontent.com/olist/work-at-olist-data/{OLIST_REPO_COMMIT}/datasets"
)

# table name in our warehouse -> file name published by Olist
RAW_FILES = {
    "customers": "olist_customers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "orders": "olist_orders_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
