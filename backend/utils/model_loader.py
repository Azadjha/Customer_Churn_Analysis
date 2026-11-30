"""model_loader.py – load trained model artefacts once and cache them."""
import pickle
import json
import streamlit as st

from backend.paths import MODEL_DIR

MODEL_PATH = MODEL_DIR / "churn_model.pkl"
METRICS_PATH = MODEL_DIR / "metrics.json"


@st.cache_resource(show_spinner="Loading model…")
def load_model():
    """Return the fitted sklearn Pipeline (preprocessor + classifier)."""
    if not MODEL_PATH.exists():
        return None
    with open(MODEL_PATH, "rb") as f:
        return pickle.load(f)


@st.cache_data(show_spinner=False)
def load_metrics():
    """Return the dict stored in metrics.json (or empty dict)."""
    if not METRICS_PATH.exists():
        return {}
    with open(METRICS_PATH, "r") as f:
        return json.load(f)


FEATURE_COLUMNS = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges",
]

CATEGORICAL_COLS = [
    "gender", "Partner", "Dependents", "PhoneService", "MultipleLines",
    "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies", "Contract",
    "PaperlessBilling", "PaymentMethod",
]

NUMERIC_COLS = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]

RISK_THRESHOLDS = {"Low": 0.30, "Medium": 0.60, "High": 1.01}


def risk_label(prob: float) -> str:
    if prob < 0.30:
        return "Low"
    elif prob < 0.60:
        return "Medium"
    return "High"


def risk_color(label: str) -> str:
    return {
        "Low": "#FFF5F5",
        "Medium": "#F7D6D0",
        "High": "#E2B4BD",
    }.get(label, "#4A4A4A")

