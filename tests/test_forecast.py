import numpy as np
import pandas as pd

from olist_analytics import forecast as fc


def _series(values):
    return pd.Series(values, index=pd.date_range("2017-01-01", periods=len(values), freq="MS"), dtype=float)


def test_mape():
    assert fc.mape(np.array([100, 200]), np.array([110, 180])) == 10.0


def test_baselines():
    s = _series([10, 20, 30, 40])
    assert fc.forecast_naive(s).tolist() == [40, 40, 40]
    assert fc.forecast_moving_average(s).tolist() == [30, 30, 30]


def test_backtest_ranks_models_and_holt_wins_on_a_clean_trend():
    s = _series(np.arange(1, 21) * 100.0)
    result = fc.backtest(s)
    assert set(result["model"]) == set(fc.MODELS)
    assert result["mape_pct"].is_monotonic_increasing
    assert result.iloc[0]["model"] == "Damped Holt trend"


def test_final_forecast_shape_and_interval():
    rng = np.random.default_rng(0)
    s = _series(1000 + rng.normal(0, 50, 20))
    out = fc.final_forecast(s, "3-month moving average")
    assert len(out) == 3
    assert out["month"].iloc[0] == pd.Timestamp("2018-09-01")
    assert (out["lower_80"] < out["forecast"]).all() and (out["forecast"] < out["upper_80"]).all()
    # uncertainty grows with the horizon
    width = out["upper_80"] - out["lower_80"]
    assert width.is_monotonic_increasing
