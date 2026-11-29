"""model_loader.py – load trained model artefacts once and cache them."""
import os
import pickle
import json
import streamlit as st

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "model")
MODEL_PATH   = os.path.join(MODEL_DIR, "churn_model.pkl")
METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")


@st.cache_resource(show_spinner="Loading model…")
def load_model():
    """Return the fitted sklearn Pipeline (preprocessor + classifier)."""
    if not os.path.exists(MODEL_PATH):
        return None
    with open(MODEL_PATH, "rb") as f:
        return pickle.load(f)


@st.cache_data(show_spinner=False)
def load_metrics():
    """Return the dict stored in metrics.json (or empty dict)."""
    if not os.path.exists(METRICS_PATH):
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
    return {"Low": "#00C853", "Medium": "#FFB300", "High": "#FF1744"}.get(label, "gray")

