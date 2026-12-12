"""Contract, leakage, and regression tests for KomoditasWatch pipeline."""
import json, unittest
from unittest.mock import patch
import numpy as np
import pandas as pd
from src.classifier import evaluate_direction_classifiers
from src.config import CLASSIFIER_MODELS, FORECAST_MODELS
from src.db import load_table
from src.evaluate import evaluate_all
from src.features import build_classifier_dataset, build_forecast_features
from src.models import forecast

class TestPipelineContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prices = load_table("prices")
        cls.fx = load_table("fx_usdidr")
        cls.gold = (prices[prices["commodity"] == "Gold"][["date", "close"]]
            .sort_values("date").reset_index(drop=True))

    def test_forecast_features_no_future_leakage(self):
        base = build_forecast_features(self.gold, self.fx)
        perturbed = self.gold.copy()
        perturbed.iloc[-10:, perturbed.columns.get_loc("close")] *= 5.0
        changed = build_forecast_features(perturbed, self.fx)
        feat_cols = [c for c in base.columns if c not in ("date", "close")]
        max_diff = (base.iloc[:-10][feat_cols] - changed.iloc[:-10][feat_cols]).abs().max().max()
        self.assertEqual(float(max_diff), 0.0)

    def test_classifier_features_no_future_leakage(self):
        base, feat_cols = build_classifier_dataset(self.gold, self.fx)
        perturbed = self.gold.copy()
        perturbed.iloc[-10:, perturbed.columns.get_loc("close")] *= 5.0
        changed, _ = build_classifier_dataset(perturbed, self.fx)
        max_diff = (base.iloc[:-10][feat_cols] - changed.iloc[:-10][feat_cols]).abs().max().max()
        self.assertEqual(float(max_diff), 0.0)

    def test_all_forecast_models_contract(self):
        last_hist_date = pd.Timestamp(self.gold["date"].max())
        for model_name in FORECAST_MODELS:
            with self.subTest(model=model_name):
                fc = forecast(model_name, self.gold, horizon=7, fx_df=self.fx)
                self.assertEqual(list(fc.columns), ["date", "yhat", "lower", "upper"])
                self.assertEqual(len(fc), 7)
                self.assertTrue((pd.to_datetime(fc["date"]) > last_hist_date).all())
                self.assertTrue((fc["lower"] <= fc["yhat"]).all())
                self.assertTrue((fc["yhat"] <= fc["upper"]).all())

    def test_prophet_holt_fallback_works(self):
        with patch("prophet.Prophet", side_effect=RuntimeError("simulated prophet failure")):
            fc = forecast("Prophet", self.gold.tail(400), horizon=7, fx_df=self.fx)
        self.assertEqual(list(fc.columns), ["date", "yhat", "lower", "upper"])
        self.assertEqual(len(fc), 7)
        self.assertTrue((fc["lower"] <= fc["yhat"]).all())
        self.assertTrue((fc["yhat"] <= fc["upper"]).all())

    def test_evaluate_all_and_classifiers(self):
        eval_df = evaluate_all(self.gold.tail(600), fx_df=self.fx, models=["Naive", "SARIMA", "XGBoost"], n_splits=2, test_size=7)
        self.assertEqual(list(eval_df.columns), ["model", "MAE", "RMSE", "MAPE", "MASE"])
        self.assertEqual(len(eval_df), 3)
        clf_df, fi_df = evaluate_direction_classifiers(self.gold, self.fx)
        self.assertEqual(set(clf_df["model"]), set(CLASSIFIER_MODELS))
        self.assertFalse(fi_df.empty)
        for cm_raw in clf_df["confusion_matrix"]:
            cm = json.loads(cm_raw)
            self.assertEqual(len(cm), 2); self.assertEqual(len(cm[0]), 2)


class TestMonthlyPipeline(unittest.TestCase):
    """Monthly pipeline tests for B1."""

    def test_fred_series_format(self):
        # Offline contract test using local cached data (no network dependency)
        from src.db_monthly import load_monthly_table
        df = load_monthly_table('commodity_prices_monthly')
        self.assertFalse(df.empty)
        for col in ['series_id','commodity','basket','obs_date','value','unit','source']:
            self.assertIn(col, df.columns)
        self.assertTrue(pd.api.types.is_numeric_dtype(df['value']))
        self.assertTrue((df['value'] > 0).all())
        self.assertFalse(df.duplicated(subset=['series_id','obs_date']).any())

    def test_fred_span(self):
        # Uses local cache produced by B1 ingest; verifies span requirement.
        from src.db_monthly import load_monthly_table
        df = load_monthly_table('commodity_prices_monthly')
        self.assertFalse(df.empty)
        by = df.groupby('series_id')['obs_date'].agg(['min','max','count'])
        # All 6 series present
        self.assertGreaterEqual(len(by), 6)
        for sid, row in by.iterrows():
            self.assertGreaterEqual(pd.to_datetime(row['min']).year, 1992)
            self.assertLessEqual(pd.to_datetime(row['min']).year, 2000)
            self.assertGreaterEqual(int(row['count']), 250)

    def test_fx_monthly_format(self):
        from src.db_monthly import load_monthly_table
        df = load_monthly_table('fx_usdidr_monthly')
        self.assertFalse(df.empty); self.assertIn('obs_date', df.columns)
        self.assertIn('fx_mean', df.columns); self.assertTrue((df['fx_mean'] > 0).all())

    def test_validate_and_flag(self):
        from src.data_monthly import validate_and_flag_series
        df = pd.DataFrame({"obs_date": pd.date_range("2024-01-01", periods=12, freq="ME"), "value": [100.0] * 12})
        clean, flags = validate_and_flag_series(df, "TEST")
        self.assertEqual(len(clean), 12); self.assertEqual(flags, []); self.assertEqual(clean["value"].nlargest(1).iloc[0], 100.0)

    def test_validate_no_duplicates(self):
        from src.data_monthly import validate_and_flag_series
        df = pd.DataFrame({"obs_date": [pd.Timestamp("2024-01"), pd.Timestamp("2024-01"), pd.Timestamp("2024-02")], "value": [100.0, 101.0, 102.0]})
        clean, flags = validate_and_flag_series(df, "TEST"); self.assertEqual(len(clean), 2)

    def test_validate_non_positive(self):
        from src.data_monthly import validate_and_flag_series
        df = pd.DataFrame({"obs_date": pd.date_range("2024-01-01", periods=3, freq="ME"), "value": [100.0, -5.0, 102.0]})
        clean, flags = validate_and_flag_series(df, "TEST"); self.assertEqual(len(clean), 2)

    def test_validate_spike_flagging(self):
        from src.data_monthly import validate_and_flag_series
        df = pd.DataFrame({"obs_date": pd.date_range("2024-01-01", periods=12, freq="ME"), "value": [100.0] * 11 + [200.0]})
        clean, flags = validate_and_flag_series(df, "TEST", spike_threshold=0.10)
        self.assertEqual(len(clean), 12); self.assertIn("Spike", flags[-1])

    def test_detect_revisions_none(self):
        from src.data_monthly import detect_revisions
        max_dt = pd.Timestamp("2024-01-01")
        old = pd.DataFrame({"obs_date": [max_dt], "value": [100.0]}); new = pd.DataFrame({"obs_date": [max_dt], "value": [100.0]})
        revs = detect_revisions("TEST", new, old); self.assertEqual(len(revs), 0)

    def test_detect_revisions_difference(self):
        from src.data_monthly import detect_revisions
        max_dt = pd.Timestamp("2024-01-01")
        old = pd.DataFrame({"obs_date": [max_dt], "value": [100.0]}); new = pd.DataFrame({"obs_date": [max_dt], "value": [105.0]})
        revs = detect_revisions("TEST", new, old); self.assertEqual(len(revs), 1)
        row = revs.iloc[0]; self.assertEqual(row["old_value"], 100.0); self.assertEqual(row["new_value"], 105.0)

    def test_forecast_log_append(self):
        test_prices = pd.DataFrame({"series_id": ["TEST"], "commodity": ["Test"], "basket": ["Test"], "obs_date": [pd.Timestamp("2024-01")], "value": [100.0], "unit": ["USD/ton"], "source": ["FRED"], "retrieved_at": ["2024-01-01"]})
        test_freshness = pd.DataFrame({"series_id": ["TEST"], "commodity": ["Test"], "last_obs_date": [pd.Timestamp("2024-01")], "retrieved_at": ["2024-01-01"], "n_obs": [1], "age_days": [10]})
        import tempfile, os
        tmp_dir = tempfile.mkdtemp()
        with patch("src.db_monthly._monthly_cache_path", lambda t: os.path.join(tmp_dir, f"{t}.csv")), patch("src.db_monthly._get_conn", return_value=None):
            from src.db_monthly import save_monthly_table, load_monthly_table
            save_monthly_table("test_commodity_prices_monthly", test_prices, ["series_id", "obs_date"])
            save_monthly_table("test_data_freshness", test_freshness, ["series_id"])
            fresh = load_monthly_table("test_commodity_prices_monthly"); self.assertEqual(len(fresh), 1); self.assertEqual(fresh["value"].iloc[0], 100.0)

    def test_load_forecast_log_default_live(self):
        from src.db_monthly import load_forecast_log
        df = load_forecast_log("live")
        if not df.empty: self.assertEqual(df["kind"].iloc[0], "live"); self.assertTrue((df["kind"] == "live").all())


class TestMonthlyModelsAndAnalytics(unittest.TestCase):
    """B2 & B3 unit tests for monthly models, anti-leakage, evaluation, and dashboard analytics."""

    @classmethod
    def setUpClass(cls):
        dates = pd.date_range("2015-01-01", periods=100, freq="MS")
        vals = 100.0 + np.cumsum(np.sin(np.arange(100) * 0.3) * 2.0 + 0.5)
        cls.series = pd.DataFrame({"date": dates, "y": np.maximum(10.0, vals)})

    def test_monthly_features_no_future_leakage(self):
        from src.monthly.features import add_lag_features
        base = add_lag_features(self.series)
        perturbed = self.series.copy()
        perturbed.iloc[-1, perturbed.columns.get_loc("y")] *= 5.0
        changed = add_lag_features(perturbed)
        feat_cols = [c for c in base.columns if c.startswith("lag_") or c.startswith("roll_")]
        max_diff = (base.iloc[:-2][feat_cols] - changed.iloc[:-2][feat_cols]).abs().max().max()
        self.assertEqual(float(max_diff), 0.0)

    def test_monthly_models_contract(self):
        from src.monthly.models import forecast_model
        last_dt = pd.Timestamp(self.series["date"].max())
        for m in ["Naive", "ETS", "ARIMA", "LightGBM", "Ensemble"]:
            with self.subTest(model=m):
                fc = forecast_model(m, self.series, horizon=3, seasonal=False)
                self.assertEqual(len(fc), 3)
                for col in ["horizon", "target_date", "yhat", "lower", "upper", "interval_method", "interval_level"]:
                    self.assertIn(col, fc.columns)
                self.assertTrue((pd.to_datetime(fc["target_date"]) > last_dt).all())
                self.assertTrue((pd.to_datetime(fc["target_date"]).dt.day == 1).all())
                self.assertTrue((fc["lower"] <= fc["yhat"]).all())
                self.assertTrue((fc["yhat"] <= fc["upper"]).all())

    def test_monthly_evaluate_series_ratios_and_oos(self):
        from src.monthly.evaluate import evaluate_series
        summary, detail, backtest = evaluate_series(
            self.series, "TEST", seasonal=False, horizons=(1, 3), start_origin="2020-01-01", step_months=6
        )
        self.assertFalse(summary.empty)
        self.assertTrue(np.isfinite(summary["mae_ratio_mean"]).all())
        self.assertTrue(((summary["win_rate_vs_naive"] >= 0.0) & (summary["win_rate_vs_naive"] <= 1.0)).all())
        self.assertTrue(((summary["coverage_95"] >= 0.0) & (summary["coverage_95"] <= 1.0)).all())
        self.assertTrue((backtest["kind"] == "backtest").all())

    def test_monthly_analytics_helpers(self):
        from src.monthly_analytics import pct_change_n, indexed_base100, drawdown_pct
        s = pd.Series([100.0, 110.0, 121.0])
        self.assertAlmostEqual(pct_change_n(s, 1), 10.0, places=4)
        self.assertAlmostEqual(pct_change_n(s, 2), 21.0, places=4)
        dd = drawdown_pct(pd.Series([100.0, 120.0, 90.0]))
        self.assertAlmostEqual(float(dd.iloc[-1]), -25.0, places=4)
        df_idx = indexed_base100(
            pd.DataFrame({"obs_date": ["2024-01-01", "2024-02-01"], "commodity": ["A", "A"], "value": [50.0, 75.0]})
        )
        self.assertAlmostEqual(float(df_idx["indexed"].iloc[0]), 100.0, places=4)
        self.assertAlmostEqual(float(df_idx["indexed"].iloc[1]), 150.0, places=4)


if __name__ == "__main__": unittest.main()