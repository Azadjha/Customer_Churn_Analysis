"""Home.py – Telecom Churn Predictor front page."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "utils"))

import streamlit as st
import pandas as pd

from utils.model_loader import load_model, load_metrics
from utils.database import init_db, get_summary_stats
from utils.charts import kpi_metric

st.set_page_config(
    page_title="Telecom Churn Predictor",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Init DB ──────────────────────────────────────────────────────────────
init_db()

# ── Load data snapshot for KPIs ──────────────────────────────────────────
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data",
                         "processed", "churn_clean.csv")
RAW_PATH  = os.path.join(os.path.dirname(__file__), "..", "data",
                         "raw", "telco_churn.csv")

@st.cache_data(show_spinner=False)
def load_data():
    path = DATA_PATH if os.path.exists(DATA_PATH) else RAW_PATH
    df = pd.read_csv(path)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    return df

df = load_data()
metrics = load_metrics()
db_stats = get_summary_stats()

churn_rate = (df["Churn"] == "Yes").mean() * 100
total_customers = len(df)
auc = metrics.get("test_auc", "—")
model_name = metrics.get("best_model", "—")

# ── Header ───────────────────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center;padding:2rem 0 1rem'>
  <h1 style='font-size:2.8rem;font-weight:800;
             background:linear-gradient(135deg,#6C63FF,#FF6584);
             -webkit-background-clip:text;-webkit-text-fill-color:transparent'>
    Telecom Churn Predictor
  </h1>
  <p style='color:#aaa;font-size:1.1rem;max-width:650px;margin:0 auto'>
    An end-to-end machine-learning platform to predict, analyse, and act on
    customer churn risk in real time.
  </p>
</div>
""", unsafe_allow_html=True)

with st.columns([1, 2, 1])[1]:
    if st.button(
        "PREDICT CHURN",
        type="primary",
        use_container_width=True,
        key="home_predict_churn",
    ):
        st.switch_page("pages/1_Predict_Churn.py")

# ── KPI cards ────────────────────────────────────────────────────────────
st.divider()
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown(kpi_metric("Total Customers", f"{total_customers:,}", color="#6C63FF"),
                unsafe_allow_html=True)
with col2:
    st.markdown(kpi_metric("Dataset Churn Rate", f"{churn_rate:.1f}%",
                            delta="Churned customers", color="#FF1744"),
                unsafe_allow_html=True)
with col3:
    st.markdown(kpi_metric("Model ROC-AUC", str(auc) if auc != "—" else "Run train_model.py",
                            delta=model_name, color="#00C853"),
                unsafe_allow_html=True)
with col4:
    st.markdown(kpi_metric("Saved Predictions", str(db_stats["total"]),
                            delta=f"{db_stats['high_risk']} high-risk", color="#FFB300"),
                unsafe_allow_html=True)

st.divider()

# ── Page information ─────────────────────────────────────────────────────
st.subheader("Explore the project pages")
st.caption("These cards describe each page. Use the Predict Churn button above to enter the app.")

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
        <div style='background:#1E2130;border-radius:12px;padding:16px 20px;
                    margin-bottom:12px;border-left:3px solid #6C63FF'>
          <strong style='color:white'>{name}</strong>
          <p style='color:#aaa;font-size:0.85rem;margin:4px 0 0'>{description}</p>
        </div>""", unsafe_allow_html=True)

st.divider()

# ── Setup notice ─────────────────────────────────────────────────────────
if not metrics:
    st.warning(
        "**Model not trained yet.** "
        "Run `python train_model.py` from the `telecom-churn/` folder first.",
    )
else:
    st.success(
        f"**{model_name}** loaded — AUC {auc} on hold-out test set. "
        "All pages are ready to use.",
    )

st.caption("Dataset: IBM Telco Customer Churn · 7,043 rows · 20 features")

