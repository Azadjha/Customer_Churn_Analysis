"""2_Batch_Prediction.py – Upload CSV, predict many, download results."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import io
import streamlit as st
import pandas as pd

from backend.utils.model_loader import FEATURE_COLUMNS, load_model, risk_color, risk_label
from frontend.utils.auth import require_employee
from frontend.utils.charts import gauge_chart
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="Batch Prediction", layout="wide")
require_employee()
render_page_navigation("Batch Prediction")
st.title("Batch Prediction")
st.caption("Upload a CSV with customer data and get churn predictions for every row.")

model = load_model()
if model is None:
    st.error("Model not found. Run `python backend/train_model.py` first.")
    st.stop()

TEMPLATE_COLS = FEATURE_COLUMNS  # 19 feature columns (no customerID required)

# ── Sample template download ──────────────────────────────────────────────
with st.expander("Download Sample CSV Template"):
    sample = pd.DataFrame([{
        "customerID":"SAMPLE-001","gender":"Female","SeniorCitizen":0,
        "Partner":"Yes","Dependents":"No","tenure":24,"PhoneService":"Yes",
        "MultipleLines":"No","InternetService":"DSL","OnlineSecurity":"Yes",
        "OnlineBackup":"Yes","DeviceProtection":"No","TechSupport":"No",
        "StreamingTV":"No","StreamingMovies":"No","Contract":"One year",
        "PaperlessBilling":"Yes","PaymentMethod":"Mailed check",
        "MonthlyCharges":53.85,"TotalCharges":1292.4,
    },{
        "customerID":"SAMPLE-002","gender":"Male","SeniorCitizen":0,
        "Partner":"No","Dependents":"No","tenure":2,"PhoneService":"Yes",
        "MultipleLines":"Yes","InternetService":"Fiber optic","OnlineSecurity":"No",
        "OnlineBackup":"No","DeviceProtection":"No","TechSupport":"No",
        "StreamingTV":"Yes","StreamingMovies":"Yes","Contract":"Month-to-month",
        "PaperlessBilling":"Yes","PaymentMethod":"Electronic check",
        "MonthlyCharges":99.65,"TotalCharges":199.3,
    }])
    csv_buf = io.StringIO()
    sample.to_csv(csv_buf, index=False)
    st.download_button("Download Template", csv_buf.getvalue(),
                       "churn_template.csv", "text/csv")
    st.dataframe(sample, use_container_width=True)

# ── File upload ───────────────────────────────────────────────────────────
uploaded = st.file_uploader("Upload your CSV", type=["csv"])

if uploaded:
    df_up = pd.read_csv(uploaded)
    st.info(f"Loaded **{len(df_up):,}** rows and **{len(df_up.columns)}** columns.")

    # ── Validation ────────────────────────────────────────────────────────
    missing = [c for c in TEMPLATE_COLS if c not in df_up.columns]
    if missing:
        st.error(f"Missing required columns: {missing}")
        st.stop()

    has_id = "customerID" in df_up.columns
    df_up["TotalCharges"] = pd.to_numeric(df_up["TotalCharges"], errors="coerce")
    df_up["TotalCharges"].fillna(df_up["TotalCharges"].median(), inplace=True)

    # ── Predict ───────────────────────────────────────────────────────────
    with st.spinner("Running predictions…"):
        probs = model.predict_proba(df_up[FEATURE_COLUMNS])[:, 1]
        df_up["churn_probability"] = probs.round(4)
        df_up["risk_level"]        = [risk_label(p) for p in probs]

    # ── Summary KPIs ──────────────────────────────────────────────────────
    st.divider()
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Total Rows",   f"{len(df_up):,}")
    k2.metric("High Risk",    f"{(df_up.risk_level=='High').sum():,}")
    k3.metric("Medium Risk",  f"{(df_up.risk_level=='Medium').sum():,}")
    k4.metric("Avg Prob",     f"{probs.mean():.1%}")

    # ── Risk distribution ─────────────────────────────────────────────────
    import plotly.express as px
    fig = px.histogram(df_up, x="churn_probability", nbins=30,
                       color="risk_level",
                       color_discrete_map={"Low":"#FFF5F5","Medium":"#F7D6D0","High":"#E2B4BD"},
                       title="Churn Probability Distribution")
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",font_color="#4A4A4A")
    st.plotly_chart(fig, use_container_width=True)

    # ── Results table ─────────────────────────────────────────────────────
    display_cols = (["customerID"] if has_id else []) + [
        "tenure","MonthlyCharges","Contract","InternetService",
        "churn_probability","risk_level"]
    st.dataframe(
        df_up[display_cols].style.background_gradient(
            cmap="RdYlGn_r", subset=["churn_probability"], vmin=0, vmax=1),
        use_container_width=True, height=400)

    # ── Download ──────────────────────────────────────────────────────────
    out_buf = io.StringIO()
    df_up.to_csv(out_buf, index=False)
    st.download_button("Download Results CSV", out_buf.getvalue(),
                       "batch_predictions.csv", "text/csv", type="primary")

