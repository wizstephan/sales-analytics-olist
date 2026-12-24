"""Step 2 - clean the raw CSVs with pandas and save typed Parquet files to data/clean/.

What "clean" means here (each rule is small, explained and unit-tested):
* read every column with the right type (ids as text, dates as timestamps, money as float);
* zip code prefixes keep their leading zeros ("01037", not 1037);
* city names are lower-cased with accents removed, so "São Paulo" and "sao paulo" match;
* the geolocation table (1M rows, many per zip code) becomes one row per zip code,
  after dropping points that fall outside Brazil;
* typos in Olist's column names are fixed ("lenght" -> "length");
* exact duplicate rows are dropped;
* two product categories missing from Olist's translation file get an English name.
"""
from __future__ import annotations

import unicodedata

import pandas as pd

from .config import CLEAN_DIR, RAW_DIR, RAW_FILES

# Brazil's bounding box, used to drop impossible coordinates
BRAZIL_LAT = (-33.75, 5.27)
BRAZIL_LNG = (-73.99, -34.79)

MISSING_TRANSLATIONS = {
    "pc_gamer": "pc_gamer",
    "portateis_cozinha_e_preparadores_de_alimentos": "portable_kitchen_and_food_processors",
}


def normalize_text(values: pd.Series) -> pd.Series:
    """Lower-case, remove accents and extra spaces: 'São  Paulo ' -> 'sao paulo'."""
    def _one(value):
        if pd.isna(value):
            return value
        text = unicodedata.normalize("NFKD", str(value))
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        return " ".join(text.lower().split())
    return values.map(_one)


def pad_zip(values: pd.Series) -> pd.Series:
    """Zip code prefixes are 5 digits; pandas would read 01037 as the number 1037."""
    return values.astype(str).str.strip().str.zfill(5)


def to_timestamp(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for column in columns:
        frame[column] = pd.to_datetime(frame[column], errors="coerce")
    return frame


def read_raw(table: str) -> pd.DataFrame:
    # everything as text first; we choose the types ourselves
    return pd.read_csv(RAW_DIR / RAW_FILES[table], dtype=str, encoding="utf-8-sig")


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df["customer_zip_code_prefix"] = pad_zip(df["customer_zip_code_prefix"])
    df["customer_city"] = normalize_text(df["customer_city"])
    df["customer_state"] = df["customer_state"].str.upper().str.strip()
    return df


def clean_sellers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df["seller_zip_code_prefix"] = pad_zip(df["seller_zip_code_prefix"])
    df["seller_city"] = normalize_text(df["seller_city"])
    df["seller_state"] = df["seller_state"].str.upper().str.strip()
    return df


def clean_geolocation(df: pd.DataFrame) -> pd.DataFrame:
    """One row per zip prefix: average position, most common city and state."""
    df = df.copy()
    df["geolocation_zip_code_prefix"] = pad_zip(df["geolocation_zip_code_prefix"])
    df["geolocation_lat"] = pd.to_numeric(df["geolocation_lat"], errors="coerce")
    df["geolocation_lng"] = pd.to_numeric(df["geolocation_lng"], errors="coerce")
    df["geolocation_city"] = normalize_text(df["geolocation_city"])
    inside_brazil = df["geolocation_lat"].between(*BRAZIL_LAT) & df["geolocation_lng"].between(*BRAZIL_LNG)
    df = df[inside_brazil]
    grouped = df.groupby("geolocation_zip_code_prefix")
    out = grouped.agg(
        geolocation_lat=("geolocation_lat", "mean"),
        geolocation_lng=("geolocation_lng", "mean"),
        geolocation_city=("geolocation_city", lambda s: s.mode().iat[0]),
        geolocation_state=("geolocation_state", lambda s: s.mode().iat[0]),
    )
    return out.reset_index()


def clean_orders(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    return to_timestamp(df, [
        "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
        "order_delivered_customer_date", "order_estimated_delivery_date",
    ])


def clean_order_items(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df["order_item_id"] = df["order_item_id"].astype(int)
    df["price"] = df["price"].astype(float)
    df["freight_value"] = df["freight_value"].astype(float)
    return to_timestamp(df, ["shipping_limit_date"])


def clean_order_payments(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df["payment_sequential"] = df["payment_sequential"].astype(int)
    df["payment_installments"] = df["payment_installments"].astype(int)
    df["payment_value"] = df["payment_value"].astype(float)
    return df


def clean_order_reviews(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df["review_score"] = df["review_score"].astype(int)
    for column in ["review_comment_title", "review_comment_message"]:
        df[column] = df[column].str.strip().replace("", pd.NA)
    return to_timestamp(df, ["review_creation_date", "review_answer_timestamp"])


def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df = df.rename(columns={
        "product_name_lenght": "product_name_length",
        "product_description_lenght": "product_description_length",
    })
    numeric = [
        "product_name_length", "product_description_length", "product_photos_qty",
        "product_weight_g", "product_length_cm", "product_height_cm", "product_width_cm",
    ]
    for column in numeric:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    return df


def clean_category_translation(df: pd.DataFrame) -> pd.DataFrame:
    df = df.drop_duplicates().copy()
    df.columns = [c.strip() for c in df.columns]
    missing = {k: v for k, v in MISSING_TRANSLATIONS.items() if k not in set(df["product_category_name"])}
    extra = pd.DataFrame({"product_category_name": list(missing), "product_category_name_english": list(missing.values())})
    return pd.concat([df, extra], ignore_index=True)


CLEANERS = {
    "customers": clean_customers,
    "geolocation": clean_geolocation,
    "order_items": clean_order_items,
    "order_payments": clean_order_payments,
    "order_reviews": clean_order_reviews,
    "orders": clean_orders,
    "products": clean_products,
    "sellers": clean_sellers,
    "category_translation": clean_category_translation,
}


def clean_all() -> dict[str, int]:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    row_counts = {}
    for table, cleaner in CLEANERS.items():
        raw = read_raw(table)
        cleaned = cleaner(raw)
        cleaned.to_parquet(CLEAN_DIR / f"{table}.parquet", index=False)
        row_counts[table] = len(cleaned)
        print(f"  {table:<22} {len(raw):>9,} raw rows -> {len(cleaned):>9,} clean rows")
    return row_counts


if __name__ == "__main__":
    clean_all()
