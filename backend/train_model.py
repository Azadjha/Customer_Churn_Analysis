"""Train the churn model and save its artifacts under backend/model/."""
import os, json, warnings, pickle
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (roc_auc_score, accuracy_score, precision_score,
                              recall_score, f1_score, roc_curve, confusion_matrix)
warnings.filterwarnings("ignore")

BASE = os.path.dirname(__file__)
RAW  = os.path.join(BASE, "data", "raw", "telco_churn.csv")
PROC = os.path.join(BASE, "data", "processed", "churn_clean.csv")
MODEL_DIR = os.path.join(BASE, "model")

# ── 1. Load & clean ──────────────────────────────────────────────────────
df = pd.read_csv(RAW)
df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
df["TotalCharges"] = df["TotalCharges"].fillna(df["TotalCharges"].median())
df["Churn_binary"] = (df["Churn"] == "Yes").astype(int)
df = df.dropna(subset=FEATURE_COLUMNS if "FEATURE_COLUMNS" in dir() else ["TotalCharges"]).reset_index(drop=True)

os.makedirs(os.path.dirname(PROC), exist_ok=True)
df.to_csv(PROC, index=False)
print(f"Cleaned data saved → {PROC}  ({len(df):,} rows)")

# ── 2. Features / target ─────────────────────────────────────────────────
FEATURE_COLUMNS = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges",
]
CAT = [
    "gender", "Partner", "Dependents", "PhoneService", "MultipleLines",
    "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies", "Contract",
    "PaperlessBilling", "PaymentMethod",
]
NUM = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]

X = df[FEATURE_COLUMNS]
y = df["Churn_binary"]
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y)

# ── 3. Preprocessor ──────────────────────────────────────────────────────
pre = ColumnTransformer([
    ("num", StandardScaler(), NUM),
    ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT),
])

# ── 4. Train three models, pick best ────────────────────────────────────
candidates = {
    "Logistic Regression": LogisticRegression(max_iter=1000, C=1.0, random_state=42),
    "Random Forest":       RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1),
    "Gradient Boosting":   GradientBoostingClassifier(n_estimators=200, random_state=42),
}
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_scores = {}
for name, clf in candidates.items():
    pipe = Pipeline([("pre", pre), ("clf", clf)])
    scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring="roc_auc", n_jobs=-1)
    cv_scores[name] = scores.mean()
    print(f"   {name:25s} CV-AUC = {scores.mean():.4f} ± {scores.std():.4f}")

best_name = max(cv_scores, key=cv_scores.get)
print(f"\nBest model: {best_name}")

best_pipe = Pipeline([("pre", pre), ("clf", candidates[best_name])])
best_pipe.fit(X_train, y_train)

# ── 5. Test-set metrics ──────────────────────────────────────────────────
probs = best_pipe.predict_proba(X_test)[:, 1]
preds = (probs >= 0.5).astype(int)
fpr, tpr, thresholds = roc_curve(y_test, probs)
cm = confusion_matrix(y_test, preds).tolist()

# Feature importance from tree models, coefficients from LR
clf_obj = best_pipe.named_steps["clf"]
ohe_names = best_pipe.named_steps["pre"].named_transformers_["cat"]\
                .get_feature_names_out(CAT).tolist()
all_feat_names = NUM + ohe_names

if hasattr(clf_obj, "feature_importances_"):
    importances = clf_obj.feature_importances_.tolist()
elif hasattr(clf_obj, "coef_"):
    importances = np.abs(clf_obj.coef_[0]).tolist()
else:
    importances = []

metrics = {
    "best_model":   best_name,
    "test_auc":     round(roc_auc_score(y_test, probs), 4),
    "accuracy":     round(accuracy_score(y_test, preds), 4),
    "precision":    round(precision_score(y_test, preds), 4),
    "recall":       round(recall_score(y_test, preds), 4),
    "f1":           round(f1_score(y_test, preds), 4),
    "cv_scores":    {k: round(v, 4) for k, v in cv_scores.items()},
    "fpr":          fpr.tolist(),
    "tpr":          tpr.tolist(),
    "roc_thresholds": thresholds.tolist(),
    "confusion_matrix": cm,
    "feature_names":    all_feat_names,
    "feature_importances": importances,
    "train_size": int(len(X_train)),
    "test_size":  int(len(X_test)),
}

os.makedirs(MODEL_DIR, exist_ok=True)
with open(os.path.join(MODEL_DIR, "churn_model.pkl"), "wb") as f:
    pickle.dump(best_pipe, f)
with open(os.path.join(MODEL_DIR, "metrics.json"), "w") as f:
    json.dump(metrics, f, indent=2)

print("Model saved  → backend/model/churn_model.pkl")
print(f"   AUC={metrics['test_auc']}  Acc={metrics['accuracy']}  F1={metrics['f1']}")
