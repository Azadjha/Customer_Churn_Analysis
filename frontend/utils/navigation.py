"""Shared navigation links for the Streamlit pages."""
import streamlit as st

from frontend.utils.auth import logout_employee


PAGES = [
    ("Home", "home_page.py"),
    ("Predict Churn", "pages/1_Predict_Churn.py"),
    ("Batch Prediction", "pages/2_Batch_Prediction.py"),
    ("Analytics Dashboard", "pages/3_Analytics_Dashboard.py"),
    ("Model Insights", "pages/4_Model_Insights.py"),
    ("Prediction History", "pages/5_Prediction_History.py"),
    ("What-If Simulator", "pages/6_What_If_Simulator.py"),
    ("About", "pages/7_About.py"),
]


def render_page_navigation(current_page: str) -> None:
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"],
        [data-testid="stSidebar"] > div,
        [data-testid="stSidebar"] [data-testid="stSidebarContent"],
        [data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {
            background-color: #B0BA99 !important;
        }
        [data-testid="stSidebar"] * {
            color: #FFFFFF !important;
        }
        [data-testid="stSidebar"] button[data-testid="stBaseButton-secondary"] {
            color: #4A4A4A !important;
            background-color: #9CB687 !important;
            border-color: #000000 !important;
        }
        [data-testid="stSidebar"] [data-testid="stButton"] button {
            color: #000000 !important;
            background-color: #9CB687 !important;
        }
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] textarea,
        [data-testid="stSidebar"] [data-baseweb="select"] * {
            color: #4A4A4A !important;
        }
        [data-testid="stSidebar"] input,
        [data-testid="stSidebar"] textarea,
        [data-testid="stSidebar"] [data-baseweb="select"] > div {
            background-color: #FFF5F5 !important;
        }
        [data-testid="stSidebar"] hr {
            border-color: #B0BA99 !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    with st.sidebar:
        st.caption(f"Signed in as {st.session_state.get('employee_name', 'employee')}")
        if st.button("Log out", key="employee_logout"):
            logout_employee()
        st.divider()

        with st.expander(
            "Navigate to a page",
            expanded=current_page == "Predict Churn",
        ):
            for label, page_path in PAGES:
                if label != current_page:
                    st.page_link(page_path, label=label)
