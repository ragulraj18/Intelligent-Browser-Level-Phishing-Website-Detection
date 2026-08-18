# ============================================================
# Phishing URL Detection - Model Training Script
# (LightGBM + RFE Feature Selection)
# ============================================================

import os
import pandas as pd
import numpy as np
import joblib

import lightgbm as lgb

from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from sklearn.feature_selection import RFE


# ------------------------------------------------------------
# Load dataset
# ------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "phishing.csv")

print("Loading dataset...")
data = pd.read_csv(DATASET_PATH)

# ------------------------------------------------------------
# Keep numeric columns only
# ------------------------------------------------------------
numeric_data = data.select_dtypes(include=["number"])

if "label" not in numeric_data.columns:
    raise ValueError("❌ 'label' column not found")

y = numeric_data["label"]

# Convert (-1,1) → (0,1)
if set(y.unique()) == {-1, 1}:
    y = y.map({-1: 0, 1: 1})

X = numeric_data.drop(columns=["label"])

print(f"Original features: {X.shape[1]}")

# ------------------------------------------------------------
# RFE FEATURE SELECTION (NEW)
# ------------------------------------------------------------
print("Applying RFE feature selection...")

base_estimator = lgb.LGBMClassifier(
    n_estimators=200,
    learning_rate=0.05,
    random_state=42
)

rfe = RFE(
    estimator=base_estimator,
    n_features_to_select=15
)

X_selected = rfe.fit_transform(X, y)
selected_features = X.columns[rfe.support_]

print("Selected features:", list(selected_features))

# ------------------------------------------------------------
# Train-test split
# ------------------------------------------------------------
X_train, X_test, y_train, y_test = train_test_split(
    X_selected,
    y,
    test_size=0.3,
    random_state=42,
    stratify=y
)

# ------------------------------------------------------------
# Train final LightGBM model
# ------------------------------------------------------------
print("Training LightGBM model...")

model = lgb.LGBMClassifier(
    n_estimators=300,
    learning_rate=0.05,
    random_state=42
)

model.fit(X_train, y_train)

# ------------------------------------------------------------
# Evaluation
# ------------------------------------------------------------
y_pred = model.predict(X_test)

print("\nModel Evaluation")
print("Accuracy:", accuracy_score(y_test, y_pred))
print(classification_report(y_test, y_pred))

# ------------------------------------------------------------
# Save artifacts
# ------------------------------------------------------------
MODEL_DIR = os.path.join(BASE_DIR, "..", "backend", "model")
os.makedirs(MODEL_DIR, exist_ok=True)

joblib.dump(model, os.path.join(MODEL_DIR, "phishing_model.pkl"))
joblib.dump(rfe, os.path.join(MODEL_DIR, "feature_selector.pkl"))
joblib.dump(selected_features, os.path.join(MODEL_DIR, "selected_features.pkl"))

print("\n✅ Model + RFE selector saved successfully")
