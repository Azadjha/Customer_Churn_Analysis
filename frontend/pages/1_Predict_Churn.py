"""1_Predict_Churn.py – single-customer prediction form."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
import numpy as np

from backend.utils.database import init_db, save_prediction
from backend.utils.model_loader import (
    FEATURE_COLUMNS,
    load_metrics,
    load_model,
    risk_color,
    risk_label,
)
from frontend.utils.auth import require_employee
from frontend.utils.charts import gauge_chart
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="Predict Churn", layout="wide")
require_employee()
render_page_navigation("Predict Churn")
init_db()

st.title("Predict Customer Churn")
st.caption("Fill in the customer profile and click **Predict** to get churn probability. Predictions are saved to history automatically.")

model = load_model()
if model is None:
    st.error("Model not found. Run `python backend/train_model.py` first.")
    st.stop()

# ── Input form ───────────────────────────────────────────────────────────
with st.form("predict_form"):
    st.subheader("Customer Profile")
    c1, c2, c3 = st.columns(3)

    with c1:
        customer_id  = st.text_input("Customer ID", value="NEW-001")
        gender       = st.selectbox("Gender", ["Male", "Female"])
        senior       = st.selectbox("Senior Citizen", [0, 1], format_func=lambda x: "Yes" if x else "No")
        partner      = st.selectbox("Partner", ["Yes", "No"])
        dependents   = st.selectbox("Dependents", ["Yes", "No"])
        tenure       = st.slider("Tenure (months)", 0, 72, 12)
        monthly      = st.number_input("Monthly Charges (\$)", 0.0, 200.0, 65.0, step=0.5)
        total_charges= st.number_input("Total Charges (\$)", 0.0, 10000.0,
                                       float(tenure * monthly), step=1.0)

    with c2:
        phone_svc    = st.selectbox("Phone Service", ["Yes", "No"])
        multi_lines  = st.selectbox("Multiple Lines", ["Yes", "No", "No phone service"])
        internet     = st.selectbox("Internet Service", ["DSL", "Fiber optic", "No"])
        online_sec   = st.selectbox("Online Security", ["Yes", "No", "No internet service"])
        online_bk    = st.selectbox("Online Backup", ["Yes", "No", "No internet service"])
        dev_prot     = st.selectbox("Device Protection", ["Yes", "No", "No internet service"])

    with c3:
        tech_sup     = st.selectbox("Tech Support", ["Yes", "No", "No internet service"])
        stream_tv    = st.selectbox("Streaming TV", ["Yes", "No", "No internet service"])
        stream_mv    = st.selectbox("Streaming Movies", ["Yes", "No", "No internet service"])
        contract     = st.selectbox("Contract", ["Month-to-month", "One year", "Two year"])
        paperless    = st.selectbox("Paperless Billing", ["Yes", "No"])
        payment      = st.selectbox("Payment Method",
                                     ["Electronic check", "Mailed check",
                                      "Bank transfer (automatic)", "Credit card (automatic)"])

    notes = st.text_area("Notes (optional)", height=60)
    submitted = st.form_submit_button("Predict", use_container_width=True, type="primary")

# ── Prediction ───────────────────────────────────────────────────────────
if submitted:
    input_df = pd.DataFrame([{
        "gender": gender, "SeniorCitizen": senior, "Partner": partner,
        "Dependents": dependents, "tenure": tenure, "PhoneService": phone_svc,
        "MultipleLines": multi_lines, "InternetService": internet,
        "OnlineSecurity": online_sec, "OnlineBackup": online_bk,
        "DeviceProtection": dev_prot, "TechSupport": tech_sup,
        "StreamingTV": stream_tv, "StreamingMovies": stream_mv,
        "Contract": contract, "PaperlessBilling": paperless,
        "PaymentMethod": payment, "MonthlyCharges": monthly,
        "TotalCharges": total_charges,
    }])

    prob  = float(model.predict_proba(input_df)[0, 1])
    risk  = risk_label(prob)
    color = risk_color(risk)
    save_prediction(customer_id, prob, risk, tenure, monthly,
                    contract, internet, tech_sup, notes)

    st.divider()
    res1, res2, res3 = st.columns([1.2, 1, 1])

    with res1:
        st.plotly_chart(gauge_chart(prob), use_container_width=True)

    with res2:
        st.markdown(f"""
        <div style='background:#F7D6D0;border-radius:12px;padding:24px;text-align:center;
                    border:2px solid {color};margin-top:16px'>
          <div style='color:#4A4A4A;font-size:0.9rem'>Risk Level</div>
          <div style='color:#4A4A4A;font-size:2.5rem;font-weight:800'>{risk}</div>
          <div style='color:#4A4A4A;font-size:0.85rem;margin-top:8px'>
            Probability: <strong style='color:#4A4A4A'>{prob:.1%}</strong>
          </div>
        </div>""", unsafe_allow_html=True)

    with res3:
        st.markdown("#### Top Risk Factors")
        # Rule-based explanations
        factors = []
        if contract == "Month-to-month":
            factors.append(("Month-to-month contract", "High churn risk"))
        if internet == "Fiber optic":
            factors.append(("Fiber optic service", "Often higher churn"))
        if tech_sup == "No":
            factors.append(("No tech support", "Increases churn risk"))
        if online_sec == "No":
            factors.append(("No online security", "Linked to higher churn"))
        if tenure < 12:
            factors.append(("Tenure < 12 months", "New customers churn more"))
        if payment == "Electronic check":
            factors.append(("Electronic check payment", "Correlated with churn"))
        if not factors:
            factors.append(("Profile looks stable", "Low-risk combination"))
        for f, d in factors[:5]:
            st.markdown(f"**{f}**  \n*{d}*")

    st.success(f"Saved prediction for **{customer_id}** to history.")

