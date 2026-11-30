"""Render the Telecom Churn Predictor front page."""
from html import escape
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd

from backend.paths import PROCESSED_DATA_PATH, RAW_DATA_PATH
from backend.utils.database import init_db, get_summary_stats
from backend.utils.model_loader import load_model, load_metrics
from frontend.utils.auth import is_employee_logged_in, logout_employee
from frontend.utils.charts import kpi_metric

st.set_page_config(
    page_title="Telecom Churn Predictor",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Init DB ──────────────────────────────────────────────────────────────
init_db()

# ── Load data snapshot for KPIs ──────────────────────────────────────────
@st.cache_data(show_spinner=False)
def load_data():
    path = PROCESSED_DATA_PATH if PROCESSED_DATA_PATH.exists() else RAW_DATA_PATH
    df = pd.read_csv(path)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    return df

df = load_data()
metrics = load_metrics()
is_logged_in = is_employee_logged_in()
db_stats = get_summary_stats() if is_logged_in else None

churn_rate = (df["Churn"] == "Yes").mean() * 100
total_customers = len(df)
auc = metrics.get("test_auc", "—")
model_name = metrics.get("best_model", "—")

if is_logged_in:
    employee_name = escape(str(st.session_state.get("employee_name", "employee")))
    st.markdown(
        f"""
        <style>
        .home-account-label {{
            position: fixed;
            top: 0.9rem;
            left: 5.2vw;
            z-index: 1000020;
            color: #4A4A4A;
            font-size: 0.8rem;
            white-space: nowrap;
        }}
        .st-key-home_logout {{
            position: fixed;
            top: 0.7rem;
            right: 7.5rem;
            width: 5rem;
            z-index: 1000020;
        }}
        .st-key-home_logout button {{
            width: 100% !important;
            min-width: 0 !important;
            min-height: 2rem !important;
            height: 2rem !important;
            padding: 0 0.35rem !important;
            font-size: 0.72rem !important;
        }}
        </style>
        <div class="home-account-label">Signed in as {employee_name}.</div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("LOG OUT", key="home_logout", use_container_width=True):
        logout_employee()

# ── Header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center;padding:2rem 0 1rem'>
  <h1 style='font-size:2.8rem;font-weight:800;color:#4A4A4A'>
    Telecom Churn Predictor
  </h1>
  <p style='color:#4A4A4A;font-size:1.1rem;max-width:650px;margin:0 auto'>
    An end-to-end machine-learning platform to predict, analyse, and act on
    customer churn risk in real time.
  </p>
</div>
""", unsafe_allow_html=True)

if is_logged_in:
    _, action_col, _ = st.columns(3)
    with action_col:
        _, predict_col, _ = st.columns([1, 2, 1])
        with predict_col:
            if st.button(
                "PREDICT CHURN",
                type="primary",
                use_container_width=True,
                key="home_predict_churn",
            ):
                st.switch_page("pages/1_Predict_Churn.py")
else:
    st.info("Employee login is required to use the prediction and analysis pages.")
    _, login_col, register_col, _ = st.columns([1, 2, 2, 1])
    with login_col:
        if st.button(
            "EMPLOYEE LOGIN",
            type="primary",
            use_container_width=True,
            key="home_employee_login",
        ):
            st.session_state["employee_auth_mode"] = "Login"
            st.switch_page("pages/0_Employee_Access.py")
    with register_col:
        if st.button(
            "REGISTER EMPLOYEE",
            use_container_width=True,
            key="home_employee_register",
        ):
            st.session_state["employee_auth_mode"] = "Register"
            st.switch_page("pages/0_Employee_Access.py")

# ── KPI cards ────────────────────────────────────────────────────────────
st.divider()
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(kpi_metric("Total Customers", f"{total_customers:,}", color="#E2B4BD"),
                unsafe_allow_html=True)
with col2:
    st.markdown(kpi_metric("Dataset Churn Rate", f"{churn_rate:.1f}%",
                            delta="Churned customers", color="#F7D6D0"),
                unsafe_allow_html=True)
with col3:
    st.markdown(kpi_metric("Model ROC-AUC", str(auc) if auc != "—" else "Run backend/train_model.py",
                            delta=model_name, color="#E2B4BD"),
                unsafe_allow_html=True)
with col4:
    if db_stats is None:
        st.markdown(kpi_metric("Employee Access", "Login required",
                               delta="Register or log in to continue", color="#F7D6D0"),
                    unsafe_allow_html=True)
    else:
        st.markdown(kpi_metric("Saved Predictions", str(db_stats["total"]),
                               delta=f"{db_stats['high_risk']} high-risk", color="#F7D6D0"),
                    unsafe_allow_html=True)

st.divider()

# ── Page information ─────────────────────────────────────────────────────
st.subheader("Explore the project pages")
st.caption("Sign in or register above to access these pages.")

PAGES = [
    (
        "1 · Predict Churn",
        "Enter a customer profile to see its churn probability, risk level, and rule-based risk factors. Successful predictions are saved automatically.",
    ),
    (
        "2 · Batch Prediction",
        "Upload customer data in CSV format, score multiple rows, review risk summaries, and download the results.",
    ),
    (
        "3 · Analytics Dashboard",
        "Explore churn patterns in the source dataset with filters and charts for contract, tenure, internet service, payment method, and charges.",
    ),
    (
        "4 · Model Insights",
        "Review cross-validation results, test metrics, ROC curve, confusion matrix, and feature importance.",
    ),
    (
        "5 · Prediction History",
        "Review saved individual predictions, filter the list, export it to CSV, or delete a record.",
    ),
    (
        "6 · What-If Simulator",
        "Change a customer profile and compare predicted churn risk across hypothetical scenarios.",
    ),
    (
        "7 · About",
        "Read about the dataset, data preparation, model methodology, limitations, and future improvements.",
    ),
]

cols = st.columns(2)
for i, (name, description) in enumerate(PAGES):
    with cols[i % 2]:
        st.markdown(f"""
        <div style='background:#F7D6D0;border-radius:12px;padding:16px 20px;
                    margin-bottom:12px;border-left:3px solid #E2B4BD'>
          <strong style='color:#4A4A4A'>{name}</strong>
          <p style='color:#4A4A4A;font-size:0.85rem;margin:4px 0 0'>{description}</p>
        </div>""", unsafe_allow_html=True)

st.divider()

# ── Setup notice ─────────────────────────────────────────────────────────
if not metrics:
    st.warning(
        "**Model not trained yet.** "
        "Run `python backend/train_model.py` from the project folder first.",
    )
else:
    st.success(
        f"**{model_name}** loaded — AUC {auc} on hold-out test set. "
        "All pages are ready to use.",
    )

st.caption("Dataset: IBM Telco Customer Churn · 7,043 rows · 20 features")

