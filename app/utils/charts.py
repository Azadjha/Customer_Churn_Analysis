"""charts.py – reusable Plotly chart factories."""
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
import numpy as np

PALETTE = px.colors.qualitative.Vivid
CHURN_COLORS = {"Yes": "#FF1744", "No": "#00C853"}


# ── Gauge ──────────────────────────────────────────────────────────────────
def gauge_chart(probability: float, title="Churn Probability"):
    color = "#00C853" if probability < 0.30 else ("#FFB300" if probability < 0.60 else "#FF1744")
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=round(probability * 100, 1),
        title={"text": title, "font": {"size": 16}},
        number={"suffix": "%", "font": {"size": 28}},
        gauge={
            "axis": {"range": [0, 100], "ticksuffix": "%"},
            "bar": {"color": color},
            "steps": [
                {"range": [0, 30],  "color": "rgba(0,200,83,0.15)"},
                {"range": [30, 60], "color": "rgba(255,179,0,0.15)"},
                {"range": [60, 100],"color": "rgba(255,23,68,0.15)"},
            ],
            "threshold": {"line": {"color": "white", "width": 3},
                          "thickness": 0.75, "value": probability * 100},
        },
    ))
    fig.update_layout(height=250, margin=dict(t=40, b=0, l=20, r=20),
                      paper_bgcolor="rgba(0,0,0,0)", font_color="white")
    return fig


# ── Bar – churn by category ────────────────────────────────────────────────
def churn_by_category(df: pd.DataFrame, col: str, title: str = None):
    grp = (df.groupby([col, "Churn"]).size().reset_index(name="count"))
    tot = df.groupby(col).size().reset_index(name="total")
    grp = grp.merge(tot, on=col)
    grp["pct"] = grp["count"] / grp["total"] * 100
    fig = px.bar(grp, x=col, y="pct", color="Churn",
                 color_discrete_map=CHURN_COLORS,
                 title=title or f"Churn % by {col}",
                 text_auto=".1f",
                 labels={"pct": "Churn %"})
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      font_color="white", barmode="group")
    return fig


# ── Histogram – tenure ─────────────────────────────────────────────────────
def tenure_histogram(df: pd.DataFrame):
    fig = px.histogram(df, x="tenure", color="Churn",
                       color_discrete_map=CHURN_COLORS,
                       nbins=30, title="Churn by Tenure (months)",
                       labels={"tenure": "Tenure (months)", "count": "Customers"})
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      font_color="white", barmode="overlay")
    fig.update_traces(opacity=0.75)
    return fig


# ── ROC curve ──────────────────────────────────────────────────────────────
def roc_curve_fig(fpr, tpr, auc_score):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines",
                             name=f"AUC = {auc_score:.3f}",
                             line=dict(color="#6C63FF", width=2)))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                             name="Random", line=dict(dash="dash", color="gray")))
    fig.update_layout(title="ROC Curve", xaxis_title="FPR",
                      yaxis_title="TPR",
                      paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      font_color="white")
    return fig


# ── Confusion matrix heat-map ──────────────────────────────────────────────
def confusion_matrix_fig(cm, labels=("No Churn", "Churn")):
    fig = px.imshow(cm, text_auto=True, color_continuous_scale="Purples",
                    x=list(labels), y=list(labels),
                    labels={"x": "Predicted", "y": "Actual"},
                    title="Confusion Matrix")
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="white")
    return fig


# ── Feature importance bar ─────────────────────────────────────────────────
def feature_importance_fig(names, scores):
    df = pd.DataFrame({"Feature": names, "Importance": scores})
    df = df.sort_values("Importance", ascending=True).tail(15)
    fig = px.bar(df, x="Importance", y="Feature", orientation="h",
                 title="Top Feature Importances",
                 color="Importance", color_continuous_scale="Purples")
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      font_color="white", showlegend=False)
    return fig


# ── Scatter – revenue at risk ──────────────────────────────────────────────
def revenue_risk_scatter(df: pd.DataFrame):
    fig = px.scatter(df, x="tenure", y="MonthlyCharges",
                     size="revenue_at_risk", color="churn_probability",
                     hover_data=["customerID"],
                     color_continuous_scale="Reds",
                     title="Revenue at Risk (bubble = monthly × prob)",
                     labels={"churn_probability": "Churn Prob"})
    fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)",
                      font_color="white")
    return fig


# ── KPI card helper ────────────────────────────────────────────────────────
def kpi_metric(label: str, value: str, delta: str = None, color: str = "#6C63FF"):
    delta_html = f"<span style='font-size:0.85rem;color:#aaa'>{delta}</span>" if delta else ""
    return f"""
    <div style='background:#1E2130;border-radius:12px;padding:20px 24px;
                border-left:4px solid {color};margin-bottom:8px'>
        <div style='color:#aaa;font-size:0.85rem;margin-bottom:4px'>{label}</div>
        <div style='color:white;font-size:1.8rem;font-weight:700'>{value}</div>
        {delta_html}
    </div>"""

