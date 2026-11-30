"""5_Prediction_History.py – browse SQLite saved predictions."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import io
import streamlit as st
import pandas as pd

from backend.utils.database import delete_record, get_history, init_db
from frontend.utils.auth import require_employee
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="Prediction History", layout="wide")
require_employee()
render_page_navigation("Prediction History")
init_db()
st.title("Prediction History")
st.caption("All predictions saved from the **Predict Churn** page.")

# ── Filters ───────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Filters")
    risk_filter = st.selectbox("Risk Level", ["All", "High", "Medium", "Low"])
    days_filter = st.selectbox("Time Window",
                               {"Last 7 days": 7, "Last 30 days": 30,
                                "Last 90 days": 90, "All time": None}.keys())
    days_map = {"Last 7 days": 7, "Last 30 days": 30,
                "Last 90 days": 90, "All time": None}
    days = days_map[days_filter]

df = get_history(risk_filter=risk_filter, days=days)
total_saved = len(get_history())

if "deleted_history_row_number" in st.session_state:
    deleted_row = st.session_state.pop("deleted_history_row_number")
    st.success(f"Deleted prediction row {deleted_row}.")

if df.empty:
    if total_saved:
        st.info(f"No records match the selected filters. There are {total_saved} predictions saved in total.")
    else:
        st.info("No predictions saved yet. Use **Predict Churn** to create some.")
    st.stop()

# ── KPIs ──────────────────────────────────────────────────────────────────
k1, k2, k3, k4 = st.columns(4)
k1.metric("Total Saved", total_saved)
k2.metric("Rows Shown", len(df))
k3.metric("High Risk (Shown)", (df["risk_level"] == "High").sum())
k4.metric("Avg Probability (Shown)", f"{df['churn_probability'].mean():.1%}")

st.divider()

# ── Table ─────────────────────────────────────────────────────────────────
display_df = df.drop(columns=["id"]).copy()
display_df.insert(0, "Row #", range(len(display_df)))
display_df["churn_probability"] = display_df["churn_probability"].map(lambda p: f"{p:.1%}")

st.dataframe(display_df, use_container_width=True, height=400, hide_index=True)

# ── Download ──────────────────────────────────────────────────────────────
csv_buf = io.StringIO()
df.to_csv(csv_buf, index=False)
st.download_button("Download CSV", csv_buf.getvalue(),
                   "prediction_history.csv", "text/csv")

# ── Delete single record ──────────────────────────────────────────────────
st.divider()
with st.expander("Delete a record"):
    row_numbers = list(range(len(df)))
    if row_numbers:
        st.caption("Row numbers match the table and are renumbered after filtering or deletion.")
        selected_row = st.selectbox("Row number to delete", row_numbers)
        if st.button("Delete", type="primary"):
            record_id = int(df.iloc[selected_row]["id"])
            delete_record(record_id)
            st.session_state["deleted_history_row_number"] = selected_row
            st.rerun()
    else:
        st.info("No records to delete.")

