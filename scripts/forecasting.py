"""Forecast methods and rolling-origin backtest shared by the pipeline and evaluation script."""
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

MIN_TRAIN = 12          # minimum months of history before a backtest origin
BACKTEST_HORIZON = 2    # months forecast at each origin


def _future_index(series, h):
    return pd.date_range(series.index.max() + pd.offsets.MonthBegin(1), periods=h, freq="MS")


def seasonal_naive(series, h):
    idx = _future_index(series, h)
    vals = []
    for d in idx:
        back = d - pd.DateOffset(years=1)
        vals.append(series.loc[back] if back in series.index else series.tail(3).mean())
    return pd.Series(vals, index=idx)


def moving_average(series, h):
    return pd.Series([series.tail(3).mean()] * h, index=_future_index(series, h))


def holt_damped(series, h):
    # Non-seasonal damped trend: <24 months of history cannot support seasonal initialisation.
    fit = ExponentialSmoothing(series, trend="add", damped_trend=True,
                               initialization_method="estimated").fit(optimized=True)
    return fit.forecast(h)


METHODS = {
    "Seasonal naive": seasonal_naive,
    "Holt damped trend": holt_damped,
    "3-month moving average": moving_average,
}


def _wape(actual, pred):
    denom = np.abs(actual).sum()
    return float(np.abs(actual - pred).sum() / denom * 100) if denom else np.nan


def backtest(series):
    """Rolling-origin evaluation. Returns (summary, per-origin detail)."""
    rows = []
    n = len(series)
    for train_len in range(MIN_TRAIN, n - BACKTEST_HORIZON + 1):
        train = series.iloc[:train_len]
        test = series.iloc[train_len:train_len + BACKTEST_HORIZON]
        for name, fn in METHODS.items():
            try:
                pred = fn(train, BACKTEST_HORIZON).clip(lower=0)
            except Exception:
                continue
            for d in test.index:
                rows.append({"origin_end": train.index[-1], "month": d, "method": name,
                             "actual": float(test[d]), "forecast": float(pred[d])})
    detail = pd.DataFrame(rows)
    if detail.empty:
        return pd.DataFrame(), detail
    summ = []
    for name, g in detail.groupby("method"):
        err = g.actual - g.forecast
        summ.append({"method": name, "origins": g.origin_end.nunique(), "points": len(g),
                     "MAE": err.abs().mean(), "RMSE": float(np.sqrt((err ** 2).mean())),
                     "WAPE_pct": _wape(g.actual, g.forecast)})
    summary = pd.DataFrame(summ).sort_values("WAPE_pct").reset_index(drop=True)
    return summary, detail


def best_method(summary):
    return summary.iloc[0]["method"] if len(summary) else "3-month moving average"


def forecast_series(series, h, method):
    return METHODS[method](series, h).clip(lower=0)
