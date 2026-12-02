"""Contract, leakage, and regression tests for KomoditasWatch pipeline."""

import json
import unittest
from unittest.mock import patch

import pandas as pd

from src.classifier import evaluate_direction_classifiers
from src.config import CLASSIFIER_MODELS, FORECAST_MODELS
from src.db import load_table
from src.evaluate import evaluate_all
from src.features import build_classifier_dataset, build_forecast_features
from src.models import forecast


class TestPipelineContracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        prices = load_table("prices")
        cls.fx = load_table("fx_usdidr")
        cls.gold = (
            prices[prices["commodity"] == "Gold"][["date", "close"]]
            .sort_values("date")
            .reset_index(drop=True)
        )

    def test_forecast_features_no_future_leakage(self) -> None:
        base = build_forecast_features(self.gold, self.fx)
        perturbed = self.gold.copy()
        perturbed.iloc[-10:, perturbed.columns.get_loc("close")] *= 5.0
        changed = build_forecast_features(perturbed, self.fx)

        feat_cols = [c for c in base.columns if c not in ("date", "close")]
        max_diff = (base.iloc[:-10][feat_cols] - changed.iloc[:-10][feat_cols]).abs().max().max()
        self.assertEqual(float(max_diff), 0.0)

    def test_classifier_features_no_future_leakage(self) -> None:
        base, feat_cols = build_classifier_dataset(self.gold, self.fx)
        perturbed = self.gold.copy()
        perturbed.iloc[-10:, perturbed.columns.get_loc("close")] *= 5.0
        changed, _ = build_classifier_dataset(perturbed, self.fx)

        max_diff = (base.iloc[:-10][feat_cols] - changed.iloc[:-10][feat_cols]).abs().max().max()
        self.assertEqual(float(max_diff), 0.0)

    def test_all_forecast_models_contract(self) -> None:
        last_hist_date = pd.Timestamp(self.gold["date"].max())
        for model_name in FORECAST_MODELS:
            with self.subTest(model=model_name):
                fc = forecast(model_name, self.gold, horizon=7, fx_df=self.fx)
                self.assertEqual(list(fc.columns), ["date", "yhat", "lower", "upper"])
                self.assertEqual(len(fc), 7)
                self.assertTrue((pd.to_datetime(fc["date"]) > last_hist_date).all())
                self.assertTrue((fc["lower"] <= fc["yhat"]).all())
                self.assertTrue((fc["yhat"] <= fc["upper"]).all())

    def test_prophet_holt_fallback_works(self) -> None:
        with patch("prophet.Prophet", side_effect=RuntimeError("simulated prophet failure")):
            fc = forecast("Prophet", self.gold.tail(400), horizon=7, fx_df=self.fx)
        self.assertEqual(list(fc.columns), ["date", "yhat", "lower", "upper"])
        self.assertEqual(len(fc), 7)
        self.assertTrue((fc["lower"] <= fc["yhat"]).all())
        self.assertTrue((fc["yhat"] <= fc["upper"]).all())

    def test_evaluate_all_and_classifiers(self) -> None:
        eval_df = evaluate_all(
            self.gold.tail(600),
            fx_df=self.fx,
            models=["Naive", "SARIMA", "XGBoost"],
            n_splits=2,
            test_size=7,
        )
        self.assertEqual(list(eval_df.columns), ["model", "MAE", "RMSE", "MAPE", "MASE"])
        self.assertEqual(len(eval_df), 3)

        clf_df, fi_df = evaluate_direction_classifiers(self.gold, self.fx)
        self.assertEqual(set(clf_df["model"]), set(CLASSIFIER_MODELS))
        self.assertFalse(fi_df.empty)
        for cm_raw in clf_df["confusion_matrix"]:
            cm = json.loads(cm_raw)
            self.assertEqual(len(cm), 2)
            self.assertEqual(len(cm[0]), 2)


if __name__ == "__main__":
    unittest.main()
