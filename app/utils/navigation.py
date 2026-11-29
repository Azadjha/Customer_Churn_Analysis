"""Shared navigation links for the Streamlit pages."""
import streamlit as st


PAGES = [
    ("Home", "Home.py"),
    ("Predict Churn", "pages/1_Predict_Churn.py"),
    ("Batch Prediction", "pages/2_Batch_Prediction.py"),
    ("Analytics Dashboard", "pages/3_Analytics_Dashboard.py"),
    ("Model Insights", "pages/4_Model_Insights.py"),
    ("Prediction History", "pages/5_Prediction_History.py"),
    ("What-If Simulator", "pages/6_What_If_Simulator.py"),
    ("About", "pages/7_About.py"),
]


def render_page_navigation(current_page: str) -> None:
    with st.sidebar:
        with st.expander(
            "Navigate to a page",
            expanded=current_page == "Predict Churn",
        ):
            for label, page_path in PAGES:
                if label != current_page:
                    st.page_link(page_path, label=label)
