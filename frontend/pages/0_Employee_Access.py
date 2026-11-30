"""Employee login and registration page."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st

from backend.utils.database import (
    authenticate_employee,
    init_db,
    register_employee,
)
from frontend.utils.auth import initialize_auth_cookies, login_employee

st.set_page_config(page_title="Employee Access", layout="centered")
auth_cookies = initialize_auth_cookies()
if st.session_state.pop("_employee_login_pending_redirect", False):
    st.switch_page("pages/1_Predict_Churn.py")

init_db()

st.title("Employee Login and Registration")
st.caption("Register an employee account or log in with an existing employee ID.")

mode = st.radio(
    "Choose an option",
    ("Login", "Register"),
    horizontal=True,
    key="employee_auth_mode",
)

if mode == "Login":
    with st.form("employee_login_form"):
        employee_id = st.text_input("Employee ID")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in", type="primary")

    if submitted:
        employee = authenticate_employee(employee_id, password)
        if employee is None:
            st.error("Invalid employee ID or password.")
        else:
            login_employee(employee, auth_cookies)
            st.session_state["_employee_login_pending_redirect"] = True
else:
    with st.form("employee_registration_form"):
        employee_id = st.text_input("Employee ID")
        name = st.text_input("Name")
        phone_number = st.text_input("Phone number")
        gmail = st.text_input("Gmail address")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Register", type="primary")

    if submitted:
        try:
            register_employee(employee_id, name, phone_number, gmail, password)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.success("Registration complete. Select Login and sign in with your employee ID and password.")

    st.caption("Passwords are stored as salted hashes, not as plain text.")

if st.session_state.get("_employee_login_pending_redirect"):
    st.info("Login successful. Continue to the prediction page.")
    st.button("Continue to Predict Churn", key="employee_login_continue")

st.page_link("home_page.py", label="Back to Home")
