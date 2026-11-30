"""3_Analytics_Dashboard.py – KPIs, charts, sidebar filters, key insights."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
import plotly.express as px

from backend.paths import PROCESSED_DATA_PATH, RAW_DATA_PATH
from frontend.utils.auth import require_employee
from frontend.utils.charts import churn_by_category, kpi_metric, tenure_histogram
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="Analytics Dashboard", layout="wide")
require_employee()
render_page_navigation("Analytics Dashboard")
st.title("Analytics Dashboard")

DATA_PATH = PROCESSED_DATA_PATH
RAW_PATH = RAW_DATA_PATH

@st.cache_data(show_spinner=False)
def load_data():
    path = DATA_PATH if DATA_PATH.exists() else RAW_PATH
    df = pd.read_csv(path)
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    df.dropna(subset=["TotalCharges"], inplace=True)
    return df

df_full = load_data()

# ── Sidebar filters ───────────────────────────────────────────────────────
with st.sidebar:
    st.header("Filters")
    contract_opt   = st.multiselect("Contract Type",
                                    df_full["Contract"].unique().tolist(),
                                    default=df_full["Contract"].unique().tolist())
    internet_opt   = st.multiselect("Internet Service",
                                    df_full["InternetService"].unique().tolist(),
                                    default=df_full["InternetService"].unique().tolist())
    senior_opt     = st.multiselect("Senior Citizen", [0, 1], default=[0, 1])
    tenure_range   = st.slider("Tenure (months)", 0, 72, (0, 72))
    monthly_range  = st.slider("Monthly Charges (\$)", 0.0, 120.0, (0.0, 120.0))

df = df_full[
    df_full["Contract"].isin(contract_opt) &
    df_full["InternetService"].isin(internet_opt) &
    df_full["SeniorCitizen"].isin(senior_opt) &
    df_full["tenure"].between(*tenure_range) &
    df_full["MonthlyCharges"].between(*monthly_range)
].copy()

if df.empty:
    st.warning("No data matches the selected filters."); st.stop()

# ── KPI row ───────────────────────────────────────────────────────────────
churn_rate = (df["Churn"] == "Yes").mean()
c1, c2, c3, c4 = st.columns(4)
c1.markdown(kpi_metric("Filtered Customers", f"{len(df):,}", color="#E2B4BD"), unsafe_allow_html=True)
c2.markdown(kpi_metric("Churn Rate", f"{churn_rate:.1%}", color="#F7D6D0"), unsafe_allow_html=True)
c3.markdown(kpi_metric("Avg Monthly Charges",
                        f"\${df['MonthlyCharges'].mean():.2f}", color="#F7D6D0"),
            unsafe_allow_html=True)
c4.markdown(kpi_metric("Avg Tenure", f"{df['tenure'].mean():.1f} mo", color="#E2B4BD"),
            unsafe_allow_html=True)

st.divider()

# ── Charts grid ───────────────────────────────────────────────────────────
row1_c1, row1_c2 = st.columns(2)
with row1_c1:
    st.plotly_chart(churn_by_category(df, "Contract", "Churn % by Contract Type"),
                    use_container_width=True)
with row1_c2:
    st.plotly_chart(tenure_histogram(df), use_container_width=True)

row2_c1, row2_c2 = st.columns(2)
with row2_c1:
    st.plotly_chart(churn_by_category(df, "InternetService", "Churn % by Internet Service"),
                    use_container_width=True)
with row2_c2:
    st.plotly_chart(churn_by_category(df, "PaymentMethod", "Churn % by Payment Method"),
                    use_container_width=True)

# ── Monthly charges box ───────────────────────────────────────────────────
fig_box = px.box(df, x="Churn", y="MonthlyCharges",
                 color="Churn",
                 color_discrete_map={"Yes":"#E2B4BD","No":"#F7D6D0"},
                 title="Monthly Charges Distribution by Churn")
fig_box.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font_color="#4A4A4A")
st.plotly_chart(fig_box, use_container_width=True)

# ── Key Insights box ──────────────────────────────────────────────────────
st.divider()
st.subheader("Key Insights")

churned = df[df["Churn"] == "Yes"]
mtm_rate = (df[df["Contract"]=="Month-to-month"]["Churn"]=="Yes").mean()
fo_rate  = (df[df["InternetService"]=="Fiber optic"]["Churn"]=="Yes").mean()
ec_rate  = (df[df["PaymentMethod"]=="Electronic check"]["Churn"]=="Yes").mean()
long_rate= (df[df["tenure"]>=24]["Churn"]=="Yes").mean()

st.markdown(f"""
> **1. Month-to-month contracts drive churn.** {mtm_rate:.0%} of monthly customers churned vs. much lower for annual/biennial contracts.

> **2. Fiber optic subscribers churn more.** {fo_rate:.0%} churn rate — likely reflecting higher competition and pricing pressure in that segment.

> **3. Electronic check payers have higher churn.** {ec_rate:.0%} vs. auto-payment methods — friction or dissatisfaction signal.

> **4. Tenure is the strongest retention signal.** Customers with ≥ 24 months have only {long_rate:.0%} churn; focus retention efforts on the first year.

> **5. Senior citizens churn at a higher rate** than non-seniors, warranting targeted loyalty programmes.
""")

