"""Session helpers for protecting employee-only pages."""
from datetime import datetime, timedelta, timezone

import streamlit as st
from streamlit_cookies_controller import CookieController

from backend.utils.database import (
    create_employee_session,
    get_employee_for_session,
    revoke_employee_session,
)

SESSION_COOKIE_NAME = "telecom_churn_session"
SESSION_COOKIE_KEY = "employee_auth_cookie_controller"
SESSION_TOKEN_STATE_KEY = "_employee_session_token"
SESSION_COOKIE_TTL = timedelta(hours=24)


def _cookie_controller() -> CookieController:
    return CookieController(key=SESSION_COOKIE_KEY)


def initialize_auth_cookies() -> CookieController:
    return _cookie_controller()


def login_employee(employee: dict, cookies: CookieController) -> None:
    token = create_employee_session(employee["employee_id"])
    cookies.set(
        SESSION_COOKIE_NAME,
        token,
        expires=datetime.now(timezone.utc) + SESSION_COOKIE_TTL,
        max_age=SESSION_COOKIE_TTL.total_seconds(),
        same_site="lax",
    )
    st.session_state["employee_id"] = employee["employee_id"]
    st.session_state["employee_name"] = employee["name"]
    st.session_state["employee_gmail"] = employee["gmail"]
    st.session_state[SESSION_TOKEN_STATE_KEY] = token


def _restore_employee_session() -> bool:
    token = st.session_state.get(SESSION_TOKEN_STATE_KEY)
    if token:
        employee = get_employee_for_session(token)
        if employee is not None:
            st.session_state["employee_id"] = employee["employee_id"]
            st.session_state["employee_name"] = employee["name"]
            st.session_state["employee_gmail"] = employee["gmail"]
            return True
        for key in ("employee_id", "employee_name", "employee_gmail", SESSION_TOKEN_STATE_KEY):
            st.session_state.pop(key, None)

    cookies = _cookie_controller()
    token = cookies.get(SESSION_COOKIE_NAME)
    if not token:
        return False

    employee = get_employee_for_session(token)
    if employee is None:
        cookies.remove(SESSION_COOKIE_NAME, same_site="lax")
        return False

    st.session_state["employee_id"] = employee["employee_id"]
    st.session_state["employee_name"] = employee["name"]
    st.session_state["employee_gmail"] = employee["gmail"]
    st.session_state[SESSION_TOKEN_STATE_KEY] = token
    return True


def is_employee_logged_in() -> bool:
    return _restore_employee_session()


def require_employee() -> None:
    if is_employee_logged_in():
        return

    st.warning("Please log in with your employee account to access this page.")
    st.page_link(
        "pages/0_Employee_Access.py",
        label="Go to employee login or registration",
    )
    st.stop()


def logout_employee() -> None:
    cookies = _cookie_controller()
    token = st.session_state.get(SESSION_TOKEN_STATE_KEY)
    if not token:
        token = cookies.get(SESSION_COOKIE_NAME)
    if token:
        revoke_employee_session(token)
    if cookies.get(SESSION_COOKIE_NAME):
        cookies.remove(SESSION_COOKIE_NAME, same_site="lax")

    for key in (
        "employee_id",
        "employee_name",
        "employee_gmail",
        SESSION_TOKEN_STATE_KEY,
    ):
        st.session_state.pop(key, None)
    st.switch_page("home_page.py")
