"""
Direction Classifier: predicts whether tomorrow's commodity price closes UP (1) or DOWN (0).
Strictly chronological Train/Test split (no shuffling, zero look-ahead).
Includes course models (Decision Tree, Random Forest, Logistic Regression, Gradient Boosting)
plus external model (XGBoost).
"""

import json
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.config import CLF_TEST_RATIO
from src.features import build_classifier_dataset


def _get_classifiers() -> dict:
    return {
        "LogisticRegression": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, C=0.5, random_state=42)),
        ]),
        "DecisionTree": DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=42),
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=6, min_samples_leaf=15, random_state=42, n_jobs=-1
        ),
        "GradientBoosting": GradientBoostingClassifier(
            n_estimators=150, max_depth=3, learning_rate=0.05, random_state=42
        ),
        "XGBoost": XGBClassifier(
            n_estimators=150,
            max_depth=4,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
            verbosity=0,
        ),
    }


def evaluate_direction_classifiers(
    series: pd.DataFrame,
    fx_df: pd.DataFrame | None = None,
    test_ratio: float = CLF_TEST_RATIO,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Train & evaluate all direction classifiers on a strictly chronological train/test split.
    Returns:
        metrics_df: DataFrame[model, accuracy, precision, recall, f1, roc_auc, train_accuracy, confusion_matrix]
        fi_df: DataFrame[feature, importance] from RandomForest
    """
    df, feature_cols = build_classifier_dataset(series, fx_df)
    split_idx = int(len(df) * (1.0 - test_ratio))

    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train, y_train = train_df[feature_cols].values, train_df["target_up"].values
    X_test, y_test = test_df[feature_cols].values, test_df["target_up"].values

    rows = []
    fi_df = pd.DataFrame(columns=["feature", "importance"])

    for name, clf in _get_classifiers().items():
        clf.fit(X_train, y_train)
        y_pred_train = clf.predict(X_train)
        y_pred_test = clf.predict(X_test)
        y_prob_test = clf.predict_proba(X_test)[:, 1] if hasattr(clf, "predict_proba") else y_pred_test

        cm = confusion_matrix(y_test, y_pred_test, labels=[0, 1]).tolist()

        rows.append({
            "model": name,
            "accuracy": round(float(accuracy_score(y_test, y_pred_test)), 4),
            "precision": round(float(precision_score(y_test, y_pred_test, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, y_pred_test, zero_division=0)), 4),
            "f1": round(float(f1_score(y_test, y_pred_test, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, y_prob_test)), 4),
            "train_accuracy": round(float(accuracy_score(y_train, y_pred_train)), 4),
            "confusion_matrix": json.dumps(cm),
        })

        if name == "RandomForest":
            fi_df = pd.DataFrame({
                "feature": feature_cols,
                "importance": clf.feature_importances_,
            }).sort_values("importance", ascending=False).reset_index(drop=True)

    metrics_df = pd.DataFrame(rows).sort_values("f1", ascending=False).reset_index(drop=True)
    return metrics_df, fi_df
