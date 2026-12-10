
import os, sys, warnings
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np, pandas as pd
warnings.filterwarnings('ignore')
from src.db_monthly import load_monthly_table, save_monthly_table
from src.monthly.features import make_monthly_frame, regime_labels, add_lag_features
from src.monthly.evaluate import evaluate_series
from src.monthly.models import forecast_model
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import roc_auc_score, balanced_accuracy_score

sid = sys.argv[1]
HORIZONS=[1,3,6]
prices = load_monthly_table('commodity_prices_monthly')
eda = load_monthly_table('eda_tests')
seasonal_map = {r['series_id']: (r['model_decision']=='SARIMA') for _,r in eda.iterrows()} if not eda.empty else {}
name = prices[prices['series_id']==sid]['commodity'].iloc[0]
seasonal = seasonal_map.get(sid, False)
df = make_monthly_frame(prices, sid)
seasonal_model = 'SARIMA' if seasonal else 'ARIMA'
print(f"=== {name} ({sid}) seasonal={seasonal} model={seasonal_model} n={len(df)} ===", flush=True)

summary, detail, backtest = evaluate_series(df, sid, seasonal=seasonal, horizons=HORIZONS, start_origin='2015-01-01', step_months=6)
if not summary.empty:
    print(summary[['model','horizon','mae_ratio_mean','win_rate_vs_naive','coverage_95','n']].to_string(index=False), flush=True)
    metrics = summary.copy()
    metrics['run_date'] = pd.Timestamp.today().date().isoformat()
    metrics['data_vintage'] = pd.to_datetime(prices['obs_date']).max().date().isoformat()
    save_monthly_table('metrics_monthly', metrics, ['run_date','data_vintage','series_id','model','horizon'])
    print('saved metrics', len(metrics), flush=True)
if not backtest.empty:
    save_monthly_table('forecast_log', backtest, ['kind','data_vintage','series_id','model','horizon','target_date'])
    print('saved backtest', len(backtest), flush=True)

# live
last_date = pd.to_datetime(df['date'].max())
live_rows=[]
for m in ['Naive','ETS',seasonal_model,'LightGBM','Ensemble']:
    try:
        fc = forecast_model(m, df[['date','y']], horizon=6, seasonal=seasonal)
        for _,r in fc.iterrows():
            live_rows.append({'kind':'live','data_vintage': last_date.date().isoformat(), 'run_date': pd.Timestamp.today().date().isoformat(),
                'series_id': sid, 'model': m, 'horizon': int(r['horizon']), 'target_date': pd.to_datetime(r['target_date']).date().isoformat(),
                'yhat': float(r['yhat']), 'lower': float(r['lower']), 'upper': float(r['upper']),
                'interval_method': str(r['interval_method']), 'interval_level': float(r['interval_level'])})
    except Exception as e:
        print('WARN live', m, e, flush=True)
if live_rows:
    save_monthly_table('forecast_log', pd.DataFrame(live_rows), ['kind','data_vintage','series_id','model','horizon','target_date'])
    print('saved live', len(live_rows), flush=True)

# regime
d = df.sort_values('date').reset_index(drop=True).copy()
lab = regime_labels(d.rename(columns={'date':'date','y':'y'}), window=6, min_history=60)
feat = add_lag_features(d.rename(columns={'date':'date','y':'y'}))
mrg = feat.merge(lab[['date','regime_high']], on='date', how='left')
mrg['target_regime_next'] = mrg['regime_high'].shift(-1)
feat_cols = [c for c in mrg.columns if c.startswith('lag_') or c.startswith('roll_') or c in ('month_sin','month_cos')]
data = mrg.dropna(subset=feat_cols + ['target_regime_next']).copy()
if len(data) >= 120:
    split = int(len(data)*0.8)
    train = data.iloc[:split]; test=data.iloc[split:]
    Xtr,ytr=train[feat_cols],train['target_regime_next'].astype(int)
    Xte,yte=test[feat_cols],test['target_regime_next'].astype(int)
    maj=int(ytr.mode().iloc[0])
    results=[]
    def add_result(model_name, ypred, yprob=None):
        auc=np.nan
        if yprob is not None:
            try: auc=float(roc_auc_score(yte,yprob))
            except Exception: auc=np.nan
        bal=float(balanced_accuracy_score(yte,ypred))
        results.append({'series_id':sid,'commodity':name,'model':model_name,'auc':auc,'balanced_accuracy':bal,'n_train':len(train),'n_test':len(test),'positive_rate_test':float(yte.mean())})
    add_result('BaselineMajority', np.full(len(yte),maj), None)
    models = {'LogisticRegression': LogisticRegression(max_iter=1000),'DecisionTree':DecisionTreeClassifier(max_depth=4,random_state=42),'RandomForest':RandomForestClassifier(n_estimators=200,max_depth=5,random_state=42),'GradientBoosting':GradientBoostingClassifier(random_state=42)}
    lr_coefs=None
    for mn, model in models.items():
        model.fit(Xtr,ytr); pred=model.predict(Xte); prob=model.predict_proba(Xte)[:,1] if hasattr(model,'predict_proba') else None
        add_result(mn,pred,prob)
        if mn=='LogisticRegression':
            lr_coefs=pd.DataFrame({'series_id':sid,'commodity':name,'feature':feat_cols,'coef':model.coef_[0]})
    rm=pd.DataFrame(results); rm['run_date']=pd.Timestamp.today().date().isoformat()
    save_monthly_table('regime_metrics', rm, ['run_date','series_id','model'])
    if lr_coefs is not None:
        lr_coefs['run_date']=pd.Timestamp.today().date().isoformat()
        save_monthly_table('regime_lr_coefs', lr_coefs, ['run_date','series_id','feature'])
    print('saved regime metrics', flush=True)
print('DONE', sid, flush=True)
