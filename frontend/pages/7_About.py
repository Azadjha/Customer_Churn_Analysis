"""7_About.py – dataset source, model card, limitations, future work."""
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import streamlit as st
from backend.utils.model_loader import load_metrics
from frontend.utils.auth import require_employee
from frontend.utils.navigation import render_page_navigation

st.set_page_config(page_title="About", layout="wide")
require_employee()
render_page_navigation("About")
st.title("About This Project")

metrics = load_metrics()

# ── Dataset source ────────────────────────────────────────────────────────
st.header("Dataset")
st.markdown("""
**IBM Telco Customer Churn** — a widely-used benchmark dataset for binary classification.

| Property | Value |
|---|---|
| Source | IBM Sample Data Sets / Kaggle |
| Rows | 7,043 customers |
| Features | 20 (demographics, services, billing) |
| Target | `Churn` (Yes / No) |
| Churn rate | ~26.5% |
| License | Public / research use |

**Columns:**
- **Demographics:** `gender`, `SeniorCitizen`, `Partner`, `Dependents`
- **Account:** `tenure`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, `TotalCharges`
- **Services:** `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`
""")

# ── Cleaning decisions ────────────────────────────────────────────────────
st.header("Data Cleaning")
st.markdown("""
1. **TotalCharges** contained 11 blank strings for customers with `tenure = 0`. These were coerced to `NaN` and filled with the column median.
2. `SeniorCitizen` is already `0/1` — no further encoding needed.
3. No duplicates were found. `customerID` was retained as an identifier (not a feature).
4. No other missing values existed in the original file.
""")

# ── Model card ────────────────────────────────────────────────────────────
st.header("Model Card")
best = metrics.get("best_model", "—")
st.markdown(f"""
| Property | Value |
|---|---|
| Algorithm | **{best}** (selected by 5-fold CV AUC) |
| Train / Test split | 80 / 20 stratified |
| Preprocessing | StandardScaler (numeric) + OneHotEncoder (categorical) |
| Test AUC | **{metrics.get('test_auc','—')}** |
| Test Accuracy | {metrics.get('accuracy','—')} |
| Test Precision | {metrics.get('precision','—')} |
| Test Recall | {metrics.get('recall','—')} |
| Test F1 | {metrics.get('f1','—')} |

**Candidates compared:** Logistic Regression, Random Forest, Gradient Boosting.
""")

cv = metrics.get("cv_scores", {})
if cv:
    st.markdown("**CV AUC per model:**")
    for name, score in cv.items():
        bar = "█" * int(score * 20)
        st.markdown(f"`{name:25s}` {bar} {score:.4f}")

# ── Limitations ───────────────────────────────────────────────────────────
st.header("Limitations")
st.markdown("""
- The dataset is **synthetic / anonymised** and may not reflect real-world telecom distributions.
- Features are **static snapshots** — no time-series or event-sequence information is used.
- The model was trained once; production use would require **periodic retraining** as behaviour drifts.
- **Class imbalance** (~26 % churn) was not explicitly handled; consider SMOTE or class weights for production.
- Explanations on the Predict page are **rule-based heuristics**, not true SHAP values.
- The K-Means segments are computed on only 4 numeric features; richer embeddings would improve quality.
""")

# ── Future work ───────────────────────────────────────────────────────────
st.header("Future Work")
st.markdown("""
1. **SHAP explanations** — replace heuristic top-factors with true SHAP waterfall plots.
2. **AutoML / Optuna** — hyperparameter tuning for the best model.
3. **Survival analysis** — predict *when* a customer will churn, not just *if*.
4. **Real-time scoring API** — wrap the model in FastAPI and call it from the UI.
5. **Retraining pipeline** — scheduled Airflow/Prefect DAG that retrains on fresh data.
6. **A/B test tracking** — log retention actions and measure lift.
7. **Alerting** — email / Slack notification when high-risk customers are detected.
""")

st.divider()
st.caption("Built with Streamlit · scikit-learn · Plotly · SQLite")

