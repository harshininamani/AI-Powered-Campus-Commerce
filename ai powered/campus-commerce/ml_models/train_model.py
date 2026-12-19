"""Loads dataset/campus_products.csv, cleans data, trains RandomForestRegressor, and saves model."""

import json
import os
import joblib
import pandas as pd

from ml_models.generate_dataset import generate_dataset
from ml_models.pure_rf import PureRandomForestPipeline, pure_mae_and_r2, pure_train_test_split

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "campus_products.csv")
MODEL_DIR = os.path.join(BASE_DIR, "ml_models", "saved_model")
MODEL_PATH = os.path.join(MODEL_DIR, "price_model.joblib")
METRICS_PATH = os.path.join(MODEL_DIR, "model_metrics.json")

CATEGORICAL_FEATURES = ["category", "brand", "condition", "usage_level", "demand_level"]
NUMERIC_FEATURES = ["original_price", "product_age_months"]
ALL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES


def train_price_model(dataset_path=DATASET_PATH):
    if not os.path.exists(dataset_path):
        generate_dataset(dataset_path)

    raw_df = pd.read_csv(dataset_path)
    raw_count = len(raw_df)

    # Clean duplicates and missing values
    df = raw_df.drop_duplicates(subset=["product_id"]).copy()
    df = df.dropna(subset=["original_price", "selling_price", "category", "condition"])
    df["product_age_months"] = pd.to_numeric(df["product_age_months"], errors="coerce").fillna(6)
    df["original_price"] = pd.to_numeric(df["original_price"], errors="coerce")
    df["selling_price"] = pd.to_numeric(df["selling_price"], errors="coerce")
    df = df.dropna(subset=["original_price", "selling_price"])
    df["brand"] = df["brand"].fillna("Generic")
    df["usage_level"] = df["usage_level"].fillna("Moderate")
    df["demand_level"] = df["demand_level"].fillna("Medium")

    X = df[ALL_FEATURES].reset_index(drop=True)
    y = df["selling_price"].reset_index(drop=True)

    try:
        from sklearn.compose import ColumnTransformer
        from sklearn.ensemble import RandomForestRegressor
        from sklearn.metrics import mean_absolute_error, r2_score
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.20, random_state=42)
        preprocessor = ColumnTransformer(
            transformers=[
                ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
                ("num", "passthrough", NUMERIC_FEATURES),
            ]
        )
        model = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                (
                    "regressor",
                    RandomForestRegressor(
                        n_estimators=180,
                        max_depth=16,
                        min_samples_leaf=2,
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        )
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae = float(round(mean_absolute_error(y_test, preds), 2))
        r2 = float(round(r2_score(y_test, preds), 4))
        model_label = "RandomForestRegressor (scikit-learn)"
    except Exception:
        # Pure-Python Random Forest Regressor when native Cython .pyd DLLs are blocked by OS policy
        X_train, X_test, y_train, y_test = pure_train_test_split(X, y, test_size=0.20, random_state=42)
        model = PureRandomForestPipeline(
            CATEGORICAL_FEATURES, NUMERIC_FEATURES, n_estimators=45, max_depth=10, random_state=42
        )
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae, r2 = pure_mae_and_r2(y_test, preds)
        model_label = "RandomForestRegressor (Pure-Python Ensemble)"

    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    metrics = {
        "model_type": model_label,
        "raw_records": raw_count,
        "cleaned_records": len(df),
        "train_records": len(X_train),
        "test_records": len(X_test),
        "mae": mae,
        "r2_score": r2,
        "features": ALL_FEATURES,
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    return metrics


if __name__ == "__main__":
    results = train_price_model()
    print("Model trained successfully:", json.dumps(results, indent=2))
