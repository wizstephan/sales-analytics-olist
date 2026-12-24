import pandas as pd

from olist_analytics import clean


def test_normalize_text_removes_accents_case_and_spaces():
    s = pd.Series(["São  Paulo ", "BELO HORIZONTE", None])
    out = clean.normalize_text(s)
    assert out.iloc[0] == "sao paulo"
    assert out.iloc[1] == "belo horizonte"
    assert pd.isna(out.iloc[2])


def test_pad_zip_keeps_leading_zeros():
    assert clean.pad_zip(pd.Series(["1037", "14409"])).tolist() == ["01037", "14409"]


def test_geolocation_one_row_per_zip_and_drops_points_outside_brazil():
    raw = pd.DataFrame({
        "geolocation_zip_code_prefix": ["1037", "01037", "20000", "30000"],
        "geolocation_lat": ["-23.5", "-23.7", "-22.9", "40.0"],      # last point is in the northern hemisphere
        "geolocation_lng": ["-46.6", "-46.8", "-43.2", "-3.0"],
        "geolocation_city": ["São Paulo", "sao paulo", "rio de janeiro", "madrid"],
        "geolocation_state": ["SP", "SP", "RJ", "XX"],
    })
    out = clean.clean_geolocation(raw).set_index("geolocation_zip_code_prefix")
    assert list(out.index) == ["01037", "20000"]
    assert abs(out.loc["01037", "geolocation_lat"] - (-23.6)) < 1e-9
    assert out.loc["01037", "geolocation_city"] == "sao paulo"


def test_products_fix_column_typos_and_types():
    raw = pd.DataFrame({
        "product_id": ["p1"], "product_category_name": ["perfumaria"],
        "product_name_lenght": ["40"], "product_description_lenght": ["287"], "product_photos_qty": ["1"],
        "product_weight_g": ["225"], "product_length_cm": ["16"], "product_height_cm": ["10"], "product_width_cm": [""],
    })
    out = clean.clean_products(raw)
    assert "product_name_length" in out.columns and "product_name_lenght" not in out.columns
    assert out.loc[0, "product_weight_g"] == 225
    assert pd.isna(out.loc[0, "product_width_cm"])


def test_order_items_drop_exact_duplicates_and_cast_money():
    row = {"order_id": "o1", "order_item_id": "1", "product_id": "p", "seller_id": "s",
           "shipping_limit_date": "2017-09-19 09:45:35", "price": "58.90", "freight_value": "13.29"}
    out = clean.clean_order_items(pd.DataFrame([row, row]))
    assert len(out) == 1
    assert out.loc[0, "price"] == 58.90
    assert out["shipping_limit_date"].dtype.kind == "M"


def test_category_translation_adds_missing_categories_once():
    raw = pd.DataFrame({"product_category_name": ["beleza_saude", "pc_gamer"],
                        "product_category_name_english": ["health_beauty", "pc_gamer"]})
    out = clean.clean_category_translation(raw)
    assert out["product_category_name"].is_unique
    assert "portateis_cozinha_e_preparadores_de_alimentos" in set(out["product_category_name"])


def test_download_retries_when_the_server_is_busy(tmp_path, monkeypatch):
    import io
    import urllib.error

    from olist_analytics import download

    calls = {"n": 0}

    def fake_urlopen(url, timeout):
        calls["n"] += 1
        if calls["n"] < 3:
            raise urllib.error.HTTPError(url, 503, "Backend.max_conn reached", {}, None)
        return io.BytesIO(b"a,b\n1,2\n")

    monkeypatch.setattr(download.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(download.time, "sleep", lambda s: None)
    target = tmp_path / "x.csv"
    download._fetch("https://example.invalid/x.csv", target)
    assert target.read_bytes() == b"a,b\n1,2\n" and calls["n"] == 3
