"""4_Model_Insights.py – comparison, ROC, confusion matrix, importances, threshold."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
import pandas as pd
import numpy as np

from backend.utils.model_loader import load_metrics
from frontend.utils.auth import require_employee
from frontend.utils.charts import (
    confusion_matrix_fig,
    feature_importance_fig,
    roc_curve_fig,
)
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="Model Insights", layout="wide")
require_employee()
render_page_navigation("Model Insights")
st.title("Model Insights")

metrics = load_metrics()
if not metrics:
    st.error("metrics.json not found. Run `python backend/train_model.py` first.")
    st.stop()

# ── Model comparison table ────────────────────────────────────────────────
st.subheader("Model Comparison (5-Fold CV AUC)")
cv = metrics.get("cv_scores", {})
comp = pd.DataFrame([
    {"Model": k, "CV AUC": f"{v:.4f}",
     "Best": "Yes" if k == metrics["best_model"] else ""}
    for k, v in cv.items()
])
st.table(comp)

# ── Test-set metrics ──────────────────────────────────────────────────────
st.subheader("Test-Set Performance")
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("AUC",       metrics.get("test_auc", "—"))
m2.metric("Accuracy",  metrics.get("accuracy",  "—"))
m3.metric("Precision", metrics.get("precision", "—"))
m4.metric("Recall",    metrics.get("recall",    "—"))
m5.metric("F1",        metrics.get("f1",        "—"))

st.divider()

# ── Threshold slider ──────────────────────────────────────────────────────
threshold = st.slider("Classification Threshold", 0.1, 0.9, 0.5, 0.01)
st.caption("Lowering the threshold increases recall (catches more churners) at the cost of precision.")

fpr_arr = np.array(metrics.get("fpr", [0, 1]))
tpr_arr = np.array(metrics.get("tpr", [0, 1]))
thresholds = np.array(metrics.get("roc_thresholds", [1, 0]))

# Find operating point
idx = np.argmin(np.abs(thresholds - threshold))
op_fpr = fpr_arr[idx] if idx < len(fpr_arr) else fpr_arr[-1]
op_tpr = tpr_arr[idx] if idx < len(tpr_arr) else tpr_arr[-1]

col_roc, col_cm = st.columns(2)

with col_roc:
    fig_roc = roc_curve_fig(fpr_arr, tpr_arr, metrics.get("test_auc", 0))
    fig_roc.add_scatter(x=[op_fpr], y=[op_tpr], mode="markers",
                        marker=dict(size=12, color="#E2B4BD"),
                        name=f"Threshold {threshold:.2f}")
    st.plotly_chart(fig_roc, use_container_width=True)

with col_cm:
    # Reconstruct CM at threshold using saved CM (approximate at 0.5)
    cm_data = np.array(metrics.get("confusion_matrix", [[0,0],[0,0]]))
    if abs(threshold - 0.5) < 0.05:
        st.plotly_chart(confusion_matrix_fig(cm_data), use_container_width=True)
    else:
        st.info(f"Confusion matrix shown at threshold = 0.50 (default). "
                "For exact CM at other thresholds, re-run evaluation in the notebook.")
        st.plotly_chart(confusion_matrix_fig(cm_data), use_container_width=True)

# ── Feature importance ────────────────────────────────────────────────────
st.divider()
st.subheader("Feature Importances")
feat_names  = metrics.get("feature_names", [])
feat_scores = metrics.get("feature_importances", [])

if feat_names and feat_scores:
    st.plotly_chart(feature_importance_fig(feat_names, feat_scores),
                    use_container_width=True)
else:
    st.info("Feature importances not available for this model type.")

