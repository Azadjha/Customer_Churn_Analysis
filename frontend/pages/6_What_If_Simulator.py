"""6_What_If_Simulator.py – live risk update as inputs change."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from backend.utils.model_loader import FEATURE_COLUMNS, load_model, risk_color, risk_label
from frontend.utils.auth import require_employee
from frontend.utils.charts import gauge_chart
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="What-If Simulator", layout="wide")
require_employee()
render_page_navigation("What-If Simulator")
st.title("What-If Simulator")
st.caption("Adjust customer parameters and watch the churn probability update in real time.")

model = load_model()
if model is None:
    st.error("Model not found. Run `python backend/train_model.py` first.")
    st.stop()

# ── Default profile ───────────────────────────────────────────────────────
st.sidebar.header("Customer Profile")

gender       = st.sidebar.selectbox("Gender", ["Male","Female"])
senior       = st.sidebar.selectbox("Senior Citizen", [0,1], format_func=lambda x: "Yes" if x else "No")
partner      = st.sidebar.selectbox("Partner", ["Yes","No"])
dependents   = st.sidebar.selectbox("Dependents", ["Yes","No"])
tenure       = st.sidebar.slider("Tenure (months)", 0, 72, 12)
phone_svc    = st.sidebar.selectbox("Phone Service", ["Yes","No"])
multi_lines  = st.sidebar.selectbox("Multiple Lines", ["Yes","No","No phone service"])
internet     = st.sidebar.selectbox("Internet Service", ["DSL","Fiber optic","No"])
online_sec   = st.sidebar.selectbox("Online Security", ["Yes","No","No internet service"])
online_bk    = st.sidebar.selectbox("Online Backup", ["Yes","No","No internet service"])
dev_prot     = st.sidebar.selectbox("Device Protection", ["Yes","No","No internet service"])
tech_sup     = st.sidebar.selectbox("Tech Support", ["Yes","No","No internet service"])
stream_tv    = st.sidebar.selectbox("Streaming TV", ["Yes","No","No internet service"])
stream_mv    = st.sidebar.selectbox("Streaming Movies", ["Yes","No","No internet service"])
contract     = st.sidebar.selectbox("Contract", ["Month-to-month","One year","Two year"])
paperless    = st.sidebar.selectbox("Paperless Billing", ["Yes","No"])
payment      = st.sidebar.selectbox("Payment Method",
                                     ["Electronic check","Mailed check",
                                      "Bank transfer (automatic)","Credit card (automatic)"])
monthly      = st.sidebar.number_input("Monthly Charges (\$)", 0.0, 200.0, 65.0, 0.5)
total_charges= st.sidebar.number_input("Total Charges (\$)", 0.0, 10000.0,
                                        float(tenure * monthly), 1.0)

# ── Build input row ───────────────────────────────────────────────────────
def build_row(**kwargs):
    return pd.DataFrame([kwargs])

base_row = build_row(
    gender=gender, SeniorCitizen=senior, Partner=partner, Dependents=dependents,
    tenure=tenure, PhoneService=phone_svc, MultipleLines=multi_lines,
    InternetService=internet, OnlineSecurity=online_sec, OnlineBackup=online_bk,
    DeviceProtection=dev_prot, TechSupport=tech_sup, StreamingTV=stream_tv,
    StreamingMovies=stream_mv, Contract=contract, PaperlessBilling=paperless,
    PaymentMethod=payment, MonthlyCharges=monthly, TotalCharges=total_charges,
)
prob_base = float(model.predict_proba(base_row[FEATURE_COLUMNS])[0, 1])

# ── What-if scenarios ─────────────────────────────────────────────────────
st.subheader("Live Probability & What-If Scenarios")

col_gauge, col_scenarios = st.columns([1, 2])

with col_gauge:
    gauge = gauge_chart(prob_base, "Current Risk")
    gauge.update_traces(
        title_font_color="#000000",
        number_font_color="#000000",
        gauge_axis_tickfont_color="#000000",
    )
    st.plotly_chart(gauge, use_container_width=True)
    risk = risk_label(prob_base)
    color = risk_color(risk)
    st.markdown(f"""
    <div style='text-align:center;background:#F7D6D0;border-radius:10px;
                padding:12px;border:2px solid {color}'>
      <strong style='color:#4A4A4A;font-size:1.3rem'>{risk} Risk</strong><br>
      <span style='color:#4A4A4A'>Prob: {prob_base:.1%}</span>
    </div>""", unsafe_allow_html=True)

with col_scenarios:
    st.markdown("#### What happens if you change...")

    scenarios = []

    # Scenario 1 – upgrade contract
    if contract != "Two year":
        alt = base_row.copy(); alt["Contract"] = "Two year"
        p1 = float(model.predict_proba(alt[FEATURE_COLUMNS])[0,1])
        scenarios.append(("Upgrade to Two-year contract", p1))

    # Scenario 2 – add tech support
    if tech_sup == "No":
        alt = base_row.copy(); alt["TechSupport"] = "Yes"
        p2 = float(model.predict_proba(alt[FEATURE_COLUMNS])[0,1])
        scenarios.append(("Add Tech Support", p2))

    # Scenario 3 – add online security
    if online_sec == "No":
        alt = base_row.copy(); alt["OnlineSecurity"] = "Yes"
        p3 = float(model.predict_proba(alt[FEATURE_COLUMNS])[0,1])
        scenarios.append(("Add Online Security", p3))

    # Scenario 4 – switch payment to auto
    if payment == "Electronic check":
        alt = base_row.copy(); alt["PaymentMethod"] = "Credit card (automatic)"
        p4 = float(model.predict_proba(alt[FEATURE_COLUMNS])[0,1])
        scenarios.append(("Switch to Auto Payment", p4))

    # Scenario 5 – reduce monthly charges by 10%
    alt = base_row.copy(); alt["MonthlyCharges"] *= 0.90
    p5 = float(model.predict_proba(alt[FEATURE_COLUMNS])[0,1])
    scenarios.append(("Reduce Monthly Charges by 10%", p5))

    if scenarios:
        sc_df = pd.DataFrame(scenarios, columns=["Scenario","Probability"])
        sc_df["Change"] = sc_df["Probability"] - prob_base
        sc_df["Risk"]   = sc_df["Probability"].map(risk_label)

        fig = go.Figure()
        fig.add_hline(y=prob_base, line_dash="dot", line_color="#4A4A4A",
                      annotation_text=f"Baseline {prob_base:.1%}")
        colors = [risk_color(r) for r in sc_df["Risk"]]
        fig.add_trace(go.Bar(x=sc_df["Scenario"], y=sc_df["Probability"],
                             marker_color=colors, text=sc_df["Probability"].map("{:.1%}".format),
                             textposition="outside"))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                          plot_bgcolor="rgba(0,0,0,0)",
                          font_color="#4A4A4A", yaxis_range=[0,1],
                          yaxis_tickformat=".0%",
                          title="Probability under Different Actions")
        st.plotly_chart(fig, use_container_width=True)

        # Delta table
        sc_df["Change %"] = sc_df["Change"].map(lambda d: f"{'▼' if d<0 else '▲'} {abs(d):.1%}")
        sc_df["Probability"] = sc_df["Probability"].map("{:.1%}".format)
        st.dataframe(sc_df[["Scenario","Probability","Change %","Risk"]],
                     hide_index=True, use_container_width=True)

