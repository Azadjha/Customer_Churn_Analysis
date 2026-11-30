"""Route requests to the Telecom Churn Predictor pages."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

pages = [
    st.Page("home_page.py", title="Home", default=True),
    st.Page("pages/0_Employee_Access.py", title="Employee Access", url_path="employee-access"),
    st.Page("pages/1_Predict_Churn.py", title="Predict Churn", url_path="predict-churn"),
    st.Page("pages/2_Batch_Prediction.py", title="Batch Prediction", url_path="batch-prediction"),
    st.Page("pages/3_Analytics_Dashboard.py", title="Analytics Dashboard", url_path="analytics-dashboard"),
    st.Page("pages/4_Model_Insights.py", title="Model Insights", url_path="model-insights"),
    st.Page("pages/5_Prediction_History.py", title="Prediction History", url_path="prediction-history"),
    st.Page("pages/6_What_If_Simulator.py", title="What-If Simulator", url_path="what-if-simulator"),
    st.Page("pages/7_About.py", title="About", url_path="about"),
]

st.navigation(pages, position="hidden").run()
