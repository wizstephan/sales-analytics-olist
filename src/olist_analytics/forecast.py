"""Simple 3-month sales forecast.

We only have 20 full months (Jan 2017 - Aug 2018), so we keep models simple and
compare them honestly on months they did not see before trusting any of them:

* naive: next months = last month;
* moving average: next months = average of the last 3 months;
* damped Holt (exponential smoothing with a trend that flattens out).

The model with the lowest average error over several held-out windows is refitted on all months
and used for the final forecast, with an 80% prediction interval.
"""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

HORIZON = 3


def mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Mean absolute percentage error, in %."""
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    return float(np.mean(np.abs((actual - predicted) / actual)) * 100)


def forecast_naive(history: pd.Series, horizon: int = HORIZON) -> np.ndarray:
    return np.repeat(history.iloc[-1], horizon)


def forecast_moving_average(history: pd.Series, horizon: int = HORIZON, window: int = 3) -> np.ndarray:
    return np.repeat(history.iloc[-window:].mean(), horizon)


def _fit_holt(history: pd.Series):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return ExponentialSmoothing(
            history.to_numpy(float), trend="add", damped_trend=True, initialization_method="estimated"
        ).fit()


def forecast_holt(history: pd.Series, horizon: int = HORIZON) -> np.ndarray:
    return _fit_holt(history).forecast(horizon)


MODELS = {
    "Naive (last month)": forecast_naive,
    "3-month moving average": forecast_moving_average,
    "Damped Holt trend": forecast_holt,
}


def backtest(series: pd.Series, horizon: int = HORIZON, origins: int = 6) -> pd.DataFrame:
    """Rolling-origin backtest: pretend we are at each of the last `origins` cut-off months,
    forecast the next `horizon` months, and compare with what really happened.
    Averaging over several cut-offs is fairer than testing on one window only."""
    rows = []
    last_cut = len(series) - horizon
    for name, model in MODELS.items():
        errors = []
        for cut in range(last_cut - origins + 1, last_cut + 1):
            train, test = series.iloc[:cut], series.iloc[cut:cut + horizon]
            errors.append(mape(test.to_numpy(), model(train, horizon)))
        rows.append({"model": name, "mape_pct": round(float(np.mean(errors)), 2),
                     "worst_window_mape_pct": round(float(np.max(errors)), 2)})
    return pd.DataFrame(rows).sort_values("mape_pct").reset_index(drop=True)


def final_forecast(series: pd.Series, model_name: str, horizon: int = HORIZON) -> pd.DataFrame:
    """Forecast the next months with an 80% interval from the spread of past one-step errors."""
    predicted = MODELS[model_name](series, horizon)
    # one-step-ahead errors of this model over the last 8 months give a realistic error size
    errors = []
    for end in range(len(series) - 8, len(series)):
        errors.append(series.iloc[end] - MODELS[model_name](series.iloc[:end], 1)[0])
    sigma = float(np.std(errors, ddof=1))
    z80 = 1.2816
    steps = np.arange(1, horizon + 1)
    months = pd.date_range(series.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return pd.DataFrame({
        "month": months,
        "forecast": np.round(predicted, 2),
        "lower_80": np.round(predicted - z80 * sigma * np.sqrt(steps), 2),
        "upper_80": np.round(predicted + z80 * sigma * np.sqrt(steps), 2),
        "model": model_name,
    })
