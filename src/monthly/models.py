"""Monthly forecasting models (B2). No training in Streamlit pages."""
from __future__ import annotations
import warnings
import numpy as np
import pandas as pd
from dataclasses import dataclass

from .features import add_lag_features, build_supervised


def _month_start_after(last_date: pd.Timestamp, horizon: int) -> list[pd.Timestamp]:
    # last_date is month-start timestamp
    return [ (last_date + pd.offsets.MonthBegin(h)) for h in range(1, horizon+1) ]


def _naive_sigma(series: pd.Series, window: int = 60) -> float:
    diffs = series.diff().dropna().tail(window)
    return float(diffs.std()) if len(diffs) > 5 else float(series.std() * 0.05)


def fit_predict_naive(train_df: pd.DataFrame, horizon: int = 6) -> pd.DataFrame:
    d = train_df.sort_values('date').reset_index(drop=True)
    last_date = pd.Timestamp(d['date'].iloc[-1])
    last_val = float(d['y'].iloc[-1])
    sigma = _naive_sigma(d['y'], 60)
    dates = _month_start_after(last_date, horizon)
    steps = np.arange(1, horizon+1, dtype=float)
    margin = 1.96 * sigma * np.sqrt(steps)
    return pd.DataFrame({
        'target_date': dates,
        'yhat': np.full(horizon, last_val),
        'lower': np.maximum(0.0, last_val - margin),
        'upper': last_val + margin,
        'interval_method': 'naive_rw_sigma60_nominal',
        'interval_level': 0.95,
    })


def fit_predict_ets(train_df: pd.DataFrame, horizon: int = 6) -> pd.DataFrame:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    d = train_df.sort_values('date').reset_index(drop=True)
    y = d['y'].astype(float)
    last_date = pd.Timestamp(d['date'].iloc[-1])
    dates = _month_start_after(last_date, horizon)
    # simple robust config selection by AIC (limited grid)
    candidates = [
        dict(trend='add', damped_trend=False, seasonal=None),
        dict(trend=None, damped_trend=False, seasonal=None),
        dict(trend='add', damped_trend=True, seasonal=None),
    ]
    best = None; best_aic = np.inf
    for cfg in candidates:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                m = ExponentialSmoothing(y, initialization_method='estimated', **cfg).fit(optimized=True)
            aic = getattr(m, 'aic', np.inf)
            if np.isfinite(aic) and aic < best_aic:
                best_aic = aic; best = m
        except Exception:
            continue
    if best is None:
        # fallback: simple last value
        return fit_predict_naive(train_df, horizon)
    pred = best.forecast(horizon)
    # nominal interval from in-sample resid std scaled by sqrt(h) as fallback; will be replaced by OOS residual bands in evaluation
    resid = (y - best.fittedvalues).dropna()
    sigma = float(resid.std()) if len(resid) > 10 else _naive_sigma(y, 60)
    steps = np.arange(1, horizon+1)
    margin = 1.96 * sigma * np.sqrt(steps)
    yhat = np.asarray(pred, dtype=float)
    return pd.DataFrame({
        'target_date': dates,
        'yhat': yhat,
        'lower': np.maximum(0.0, yhat - margin),
        'upper': yhat + margin,
        'interval_method': 'ets_insample_resid_nominal',
        'interval_level': 0.95,
    })


def fit_predict_sarima(train_df: pd.DataFrame, horizon: int = 6, seasonal: bool = True) -> pd.DataFrame:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    d = train_df.sort_values('date').reset_index(drop=True)
    y = d['y'].astype(float)
    last_date = pd.Timestamp(d['date'].iloc[-1])
    dates = _month_start_after(last_date, horizon)
    # limited grid (small, fast enough for monthly)
    orders = [(1,1,1),(0,1,1),(1,1,0),(2,1,1)]
    seasonal_orders = [(0,0,0,0)]
    if seasonal:
        seasonal_orders = [(1,0,1,12),(0,0,1,12),(1,0,0,12),(0,0,0,0)]
    best_res = None; best_aic = np.inf
    for order in orders:
        for sorder in seasonal_orders:
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    mod = SARIMAX(y, order=order, seasonal_order=sorder, enforce_stationarity=False, enforce_invertibility=False)
                    res = mod.fit(disp=False)
                aic = float(res.aic)
                if np.isfinite(aic) and aic < best_aic:
                    best_aic=aic; best_res=res
            except Exception:
                continue
    if best_res is None:
        return fit_predict_naive(train_df, horizon)
    fc = best_res.get_forecast(steps=horizon)
    mean = np.asarray(fc.predicted_mean, dtype=float)
    # use model conf_int as nominal; may be under/over-covering, B2 evaluates coverage
    try:
        ci = fc.conf_int(alpha=0.05)
        lower = np.asarray(ci.iloc[:,0], dtype=float)
        upper = np.asarray(ci.iloc[:,1], dtype=float)
        method = 'sarima_model_ci_nominal'
    except Exception:
        resid = pd.Series(best_res.resid).dropna()
        sigma = float(resid.std()) if len(resid)>10 else _naive_sigma(y,60)
        steps = np.arange(1,horizon+1)
        margin = 1.96*sigma*np.sqrt(steps)
        lower = mean-margin; upper = mean+margin
        method = 'sarima_resid_nominal'
    return pd.DataFrame({
        'target_date': dates,
        'yhat': mean,
        'lower': np.maximum(0.0, lower),
        'upper': upper,
        'interval_method': method,
        'interval_level': 0.95,
    })


def fit_predict_arima(train_df: pd.DataFrame, horizon: int = 6) -> pd.DataFrame:
    df = fit_predict_sarima(train_df, horizon=horizon, seasonal=False)
    df['interval_method'] = df['interval_method'].str.replace('sarima','arima', regex=False)
    return df


def _lgbm_available() -> bool:
    try:
        import lightgbm  # noqa
        return True
    except Exception:
        return False


def fit_predict_lgbm_logret(train_df: pd.DataFrame, horizon: int = 6) -> pd.DataFrame:
    """Direct per-horizon LightGBM on log-return target. Recursive avoided; direct is simpler & stable."""
    if not _lgbm_available():
        # explicit fallback: return Naive but mark method
        out = fit_predict_naive(train_df, horizon)
        out['interval_method'] = 'lgbm_unavailable_fallback_naive'
        return out
    import lightgbm as lgb
    d = train_df.sort_values('date').reset_index(drop=True)
    last_date = pd.Timestamp(d['date'].iloc[-1])
    dates = _month_start_after(last_date, horizon)
    preds = []; lowers=[]; uppers=[]
    feat_cols = None
    # use residual std from backfit as nominal interval proxy
    for h in range(1, horizon+1):
        sup = build_supervised(d, h)
        if len(sup) < 48:
            # not enough data
            na = fit_predict_naive(train_df, h).iloc[-1]
            preds.append(float(na['yhat'])); lowers.append(float(na['lower'])); uppers.append(float(na['upper']))
            continue
        feat_cols = [c for c in sup.columns if c.startswith('lag_') or c.startswith('roll_') or c in ('month_sin','month_cos')]
        X = sup[feat_cols]
        y = sup[f'target_ret_{h}']
        model = lgb.LGBMRegressor(
            n_estimators=200, learning_rate=0.05, num_leaves=31, subsample=0.9, colsample_bytree=0.9, random_state=42, verbose=-1
        )
        model.fit(X, y)
        # predict at last available feature row (latest date in sup is t with known features)
        last_row = sup.iloc[[-1]][feat_cols]
        pred_ret = float(model.predict(last_row)[0])
        # reconstruct price
        base_price = float(d['y'].iloc[-1])
        yhat = base_price * float(np.exp(pred_ret))
        # residual-based nominal interval
        resid = y - model.predict(X)
        sigma = float(np.std(resid)) if len(resid) > 10 else 0.05
        lower = base_price * float(np.exp(pred_ret - 1.96*sigma))
        upper = base_price * float(np.exp(pred_ret + 1.96*sigma))
        preds.append(yhat); lowers.append(max(0.0, lower)); uppers.append(upper)
    return pd.DataFrame({
        'target_date': dates,
        'yhat': preds,
        'lower': np.maximum(0.0, lowers),
        'upper': uppers,
        'interval_method': 'lgbm_direct_logret_resid_nominal',
        'interval_level': 0.95,
    })


def fit_predict_ensemble(train_df: pd.DataFrame, horizon: int = 6, seasonal: bool = True) -> pd.DataFrame:
    # average of 3 core models
    m1 = fit_predict_ets(train_df, horizon)
    m2 = fit_predict_sarima(train_df, horizon, seasonal=seasonal) if seasonal else fit_predict_arima(train_df, horizon)
    m3 = fit_predict_lgbm_logret(train_df, horizon)
    yhat = (m1['yhat'] + m2['yhat'] + m3['yhat']) / 3.0
    # nominal interval: average width around yhat (placeholder; proper interval comes from OOS residuals in evaluation)
    lower = (m1['lower'] + m2['lower'] + m3['lower']) / 3.0
    upper = (m1['upper'] + m2['upper'] + m3['upper']) / 3.0
    return pd.DataFrame({
        'target_date': m1['target_date'],
        'yhat': yhat,
        'lower': np.maximum(0.0, lower),
        'upper': upper,
        'interval_method': 'ensemble_avg_nominal',
        'interval_level': 0.95,
    })


MODEL_FUNCS = {
    'Naive': lambda df,h,seasonal=True: fit_predict_naive(df,h),
    'ETS': lambda df,h,seasonal=True: fit_predict_ets(df,h),
    'SARIMA': lambda df,h,seasonal=True: fit_predict_sarima(df,h,seasonal=True),
    'ARIMA': lambda df,h,seasonal=True: fit_predict_arima(df,h),
    'LightGBM': lambda df,h,seasonal=True: fit_predict_lgbm_logret(df,h),
    'Ensemble': lambda df,h,seasonal=True: fit_predict_ensemble(df,h,seasonal=seasonal),
}

def forecast_model(model_name: str, train_df: pd.DataFrame, horizon: int = 6, seasonal: bool = True) -> pd.DataFrame:
    fn = MODEL_FUNCS[model_name]
    out = fn(train_df, horizon, seasonal)
    out = out.copy()
    out['model'] = model_name
    out['horizon'] = np.arange(1, len(out)+1)
    return out
