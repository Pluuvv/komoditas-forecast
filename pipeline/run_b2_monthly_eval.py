
"""Run B2 monthly evaluation (real rolling-origin) and produce metrics/backtest/live forecasts.
Compute-heavy but real (no fabricated numbers)."""
import os, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')

from src.db_monthly import load_monthly_table, save_monthly_table
from src.monthly.features import make_monthly_frame, regime_labels, add_lag_features
from src.monthly.evaluate import evaluate_series
from src.monthly.models import forecast_model

from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import roc_auc_score, balanced_accuracy_score

HORIZONS = [1,3,6]

def load_seasonal_decision():
    eda = load_monthly_table('eda_tests')
    if eda.empty:
        return {}
    return {r['series_id']: (r['model_decision'] == 'SARIMA') for _,r in eda.iterrows()}

def latest_regime_probs(prices):
    """Fit the selected regime model on all known labels and score the latest month.

    The target is next-month regime, so only rows with a realized next-month label
    are used for fitting. Features at the latest month are already lagged/rolling,
    so scoring the latest row does not use future information.
    """
    rows = []
    for sid, g in prices.groupby('series_id'):
        name = g['commodity'].iloc[0]
        d = make_monthly_frame(prices, sid)
        lab = regime_labels(d, window=6, min_history=60)
        feat = add_lag_features(d)
        m = feat.merge(lab[['date', 'regime_high']], on='date', how='left')
        m['target_regime_next'] = m['regime_high'].shift(-1)
        feat_cols = [c for c in m.columns if c.startswith('lag_') or c.startswith('roll_') or c in ('month_sin', 'month_cos')]
        train = m.dropna(subset=feat_cols + ['target_regime_next']).copy()
        latest = m.dropna(subset=feat_cols).tail(1)
        if train.empty or latest.empty:
            continue
        model = RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42)
        model.fit(train[feat_cols], train['target_regime_next'].astype(int))
        prob = float(model.predict_proba(latest[feat_cols])[0, 1])
        as_of = pd.Timestamp(latest['date'].iloc[0])
        rows.append({
            'series_id': sid,
            'commodity': name,
            'as_of_date': as_of.date().isoformat(),
            'target_month': (as_of + pd.offsets.MonthBegin(1)).date().isoformat(),
            'model': 'RandomForest',
            'prob_high_next': prob,
            'threshold': 0.5,
            'n_train': int(len(train)),
        })
    return pd.DataFrame(rows)


def eval_regime(series_id, name, df):
    d = df.sort_values('date').reset_index(drop=True).copy()
    lab = regime_labels(d.rename(columns={'date':'date','y':'y'}), window=6, min_history=60)
    feat = add_lag_features(d.rename(columns={'date':'date','y':'y'}))
    m = feat.merge(lab[['date','regime_high']], on='date', how='left')
    m['target_regime_next'] = m['regime_high'].shift(-1)
    feat_cols = [c for c in m.columns if c.startswith('lag_') or c.startswith('roll_') or c in ('month_sin','month_cos')]
    data = m.dropna(subset=feat_cols + ['target_regime_next']).copy()
    if len(data) < 120:
        return None, None
    split = int(len(data)*0.8)
    train = data.iloc[:split]
    test = data.iloc[split:]
    Xtr, ytr = train[feat_cols], train['target_regime_next'].astype(int)
    Xte, yte = test[feat_cols], test['target_regime_next'].astype(int)
    maj = int(ytr.mode().iloc[0])
    baseline_pred = np.full(len(yte), maj)
    results = []
    def add_result(model_name, ypred, yprob=None):
        auc = np.nan
        if yprob is not None:
            try:
                auc = float(roc_auc_score(yte, yprob))
            except Exception:
                auc = np.nan
        bal = float(balanced_accuracy_score(yte, ypred))
        results.append({'series_id':series_id,'commodity':name,'model':model_name,'auc':auc,'balanced_accuracy':bal,'n_train':len(train),'n_test':len(test),'positive_rate_test':float(yte.mean())})
    add_result('BaselineMajority', baseline_pred, None)
    models = {
        'LogisticRegression': LogisticRegression(max_iter=1000),
        'DecisionTree': DecisionTreeClassifier(max_depth=4, random_state=42),
        'RandomForest': RandomForestClassifier(n_estimators=200, max_depth=5, random_state=42),
        'GradientBoosting': GradientBoostingClassifier(random_state=42),
    }
    lr_coefs = None
    for mn, model in models.items():
        model.fit(Xtr, ytr)
        pred = model.predict(Xte)
        prob = model.predict_proba(Xte)[:,1] if hasattr(model,'predict_proba') else None
        add_result(mn, pred, prob)
        if mn == 'LogisticRegression':
            lr_coefs = pd.DataFrame({'series_id':series_id,'commodity':name,'feature':feat_cols,'coef':model.coef_[0]})
    return pd.DataFrame(results), lr_coefs

def main():
    prices = load_monthly_table('commodity_prices_monthly')
    seasonal_map = load_seasonal_decision()
    all_summary=[]; all_backtest=[]
    regime_metrics=[]; regime_coefs=[]

    for sid, g in prices.groupby('series_id'):
        name = g['commodity'].iloc[0]
        seasonal = seasonal_map.get(sid, False) # default ARIMA if unknown
        df = make_monthly_frame(prices, sid)
        seasonal_model = 'SARIMA' if seasonal else 'ARIMA'
        print(f"\n=== {name} ({sid}) seasonal={seasonal} model={seasonal_model} n={len(df)} ===", flush=True)

        summary, detail, backtest = evaluate_series(df, sid, seasonal=seasonal, horizons=HORIZONS, start_origin='2015-01-01', step_months=6)
        if not summary.empty:
            print(summary[['model','horizon','mae_ratio_mean','win_rate_vs_naive','coverage_95','n']].to_string(index=False), flush=True)
            all_summary.append(summary)
            # incremental save
            metrics = pd.concat(all_summary, ignore_index=True)
            metrics['run_date'] = pd.Timestamp.today().date().isoformat()
            metrics['data_vintage'] = pd.to_datetime(prices['obs_date']).max().date().isoformat()
            save_monthly_table('metrics_monthly', metrics, ['run_date','data_vintage','series_id','model','horizon'])
        if not backtest.empty:
            all_backtest.append(backtest)
            bt = pd.concat(all_backtest, ignore_index=True).drop_duplicates(subset=['kind','data_vintage','series_id','model','horizon','target_date'])
            save_monthly_table('forecast_log', bt, ['kind','data_vintage','series_id','model','horizon','target_date'])
            print(f"  backtest rows: {len(backtest)} (saved incrementally)", flush=True)

        last_date = pd.to_datetime(df['date'].max())
        live_rows=[]
        for m in ['Naive','ETS',seasonal_model,'LightGBM','Ensemble']:
            try:
                fc = forecast_model(m, df[['date','y']], horizon=6, seasonal=seasonal)
                for _,r in fc.iterrows():
                    live_rows.append({
                        'kind':'live','data_vintage': last_date.date().isoformat(), 'run_date': pd.Timestamp.today().date().isoformat(),
                        'series_id': sid, 'model': m, 'horizon': int(r['horizon']), 'target_date': pd.to_datetime(r['target_date']).date().isoformat(),
                        'yhat': float(r['yhat']), 'lower': float(r['lower']), 'upper': float(r['upper']),
                        'interval_method': str(r['interval_method']), 'interval_level': float(r['interval_level']),
                    })
            except Exception as e:
                print(f"  [WARN] live forecast failed {sid}/{m}: {e}", flush=True)
        if live_rows:
            save_monthly_table('forecast_log', pd.DataFrame(live_rows), ['kind','data_vintage','series_id','model','horizon','target_date'])
            print(f"  saved live forecasts: {len(live_rows)} rows", flush=True)

        try:
            rm, rc = eval_regime(sid, name, df)
            if rm is not None:
                regime_metrics.append(rm)
                rmm = pd.concat(regime_metrics, ignore_index=True)
                rmm['run_date'] = pd.Timestamp.today().date().isoformat()
                save_monthly_table('regime_metrics', rmm, ['run_date','series_id','model'])
                print('  regime:', rm[['model','auc','balanced_accuracy']].to_string(index=False), flush=True)
            if rc is not None:
                regime_coefs.append(rc)
                rcc = pd.concat(regime_coefs, ignore_index=True)
                rcc['run_date'] = pd.Timestamp.today().date().isoformat()
                save_monthly_table('regime_lr_coefs', rcc, ['run_date','series_id','feature'])
        except Exception as e:
            print(f"  [WARN] regime eval failed: {e}", flush=True)

    # Snapshot of next-month high-regime probability (selected Random Forest model).
    try:
        probs = latest_regime_probs(prices)
        if not probs.empty:
            probs['run_date'] = pd.Timestamp.today().date().isoformat()
            save_monthly_table('regime_prob', probs, ['run_date','series_id','model'])
            print(f"Saved regime_prob: {len(probs)} rows")
    except Exception as e:
        print(f"  [WARN] regime probability failed: {e}", flush=True)

    if all_summary:
        metrics = pd.concat(all_summary, ignore_index=True)
        metrics['run_date'] = pd.Timestamp.today().date().isoformat()
        metrics['data_vintage'] = pd.to_datetime(prices['obs_date']).max().date().isoformat()
        save_monthly_table('metrics_monthly', metrics, ['run_date','data_vintage','series_id','model','horizon'])
        print(f"\nSaved metrics_monthly: {len(metrics)} rows")
    if all_backtest:
        bt = pd.concat(all_backtest, ignore_index=True)
        bt = bt.drop_duplicates(subset=['kind','data_vintage','series_id','model','horizon','target_date'])
        save_monthly_table('forecast_log', bt, ['kind','data_vintage','series_id','model','horizon','target_date'])
        print(f"Saved backtest rows to forecast_log: {len(bt)}")
    if regime_metrics:
        rmm = pd.concat(regime_metrics, ignore_index=True)
        rmm['run_date'] = pd.Timestamp.today().date().isoformat()
        save_monthly_table('regime_metrics', rmm, ['run_date','series_id','model'])
        print(f"Saved regime_metrics: {len(rmm)} rows")
    if regime_coefs:
        rcc = pd.concat(regime_coefs, ignore_index=True)
        rcc['run_date'] = pd.Timestamp.today().date().isoformat()
        save_monthly_table('regime_lr_coefs', rcc, ['run_date','series_id','feature'])
        print(f"Saved regime_lr_coefs: {len(rcc)} rows")

    if all_summary:
        m = pd.concat(all_summary, ignore_index=True)
        print('\n=== OVERALL (mean across series) ===')
        print(m.groupby(['model','horizon'])[['mae_ratio_mean','win_rate_vs_naive','coverage_95']].mean().round(4).to_string())

if __name__=='__main__':
    main()
