import json
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st
from src.analyzer import analyze_code
from src.scorer import score_all
from src.refactor import suggest_refactor, make_unified_diff

st.set_page_config(
    page_title="CodeSentinel — Bug-Risk Predictor",
    page_icon="🛡️",
    layout="wide",
)

# Custom CSS for sleek cards, badges, and header banner
st.markdown(
    """
    <style>
    .hero-box {
        background: linear-gradient(135deg, #1e293b 0%, #0f172a 60%, #172554 100%);
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1.5rem 2rem;
        margin-bottom: 1.25rem;
    }
    .hero-title {
        font-size: 2rem;
        font-weight: 700;
        color: #f8fafc;
        margin: 0;
    }
    .hero-sub {
        color: #94a3b8;
        font-size: 1rem;
        margin-top: 0.35rem;
    }
    .metric-card {
        background: #1e293b;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1rem 1.2rem;
        text-align: center;
    }
    .metric-label {
        color: #94a3b8;
        font-size: 0.82rem;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .metric-value {
        font-size: 1.85rem;
        font-weight: 700;
        margin-top: 0.2rem;
    }
    .badge {
        display: inline-block;
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-left: 8px;
    }
    .badge-high { background: rgba(239, 68, 68, 0.2); color: #fca5a5; border: 1px solid #ef4444; }
    .badge-med  { background: rgba(245, 158, 11, 0.2); color: #fcd34d; border: 1px solid #f59e0b; }
    .badge-low  { background: rgba(34, 197, 94, 0.2); color: #86efac; border: 1px solid #22c55e; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Sidebar controls
with st.sidebar:
    st.markdown("### 🛡️ CodeSentinel")
    st.caption("Static Analysis + Random Forest Bug Predictor")
    st.divider()

    model_ready = os.path.exists("models/bug_model.joblib")
    st.markdown(
        f"**Model Status:** {'🟢 Active (`RandomForest`)' if model_ready else '🟡 Rule-Only Fallback'}"
    )

    ml_weight = st.slider(
        "ML Model Weight (%)",
        min_value=0,
        max_value=100,
        value=60,
        step=10,
        help="Tune how much the final score relies on the Random Forest model vs. static rules.",
    )
    st.caption(f"Rules Weight: **{100 - ml_weight}%**")
    st.divider()

    use_sample = st.button("Load Demo Sample (`messy_sample.py`)", use_container_width=True)
    st.caption("Or upload any `.py` file in the Analyzer tab.")

# Hero Banner
st.markdown(
    """
    <div class="hero-box">
        <div class="hero-title">🛡️ CodeSentinel — Bug-Risk Predictor</div>
        <div class="hero-sub">
            AST static analysis · Random Forest defect prediction · Side-by-side refactor diffs
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tab_analyze, tab_eval = st.tabs(["🔍 Code Analyzer", "📊 Model Evaluation"])

# ─────────────────────────────────────────────
# TAB 1: CODE ANALYZER
# ─────────────────────────────────────────────
with tab_analyze:
    uploaded_file = st.file_uploader("Upload a Python (`.py`) file", type=["py"])
    source = None
    filename = None

    if uploaded_file is not None:
        source = uploaded_file.read().decode("utf-8", errors="replace")
        filename = uploaded_file.name
    elif use_sample and os.path.exists("samples/messy_sample.py"):
        with open("samples/messy_sample.py", "r", encoding="utf-8") as f:
            source = f.read()
        filename = "samples/messy_sample.py"

    if source is not None:
        try:
            metrics = analyze_code(source)
        except SyntaxError as e:
            st.error(f"Syntax error in `{filename}`: {e}")
            st.stop()

        if not metrics:
            st.info("No functions found in this file.")
            st.stop()

        results = score_all(metrics)

        # Apply live sidebar weight tuning
        w_ml = ml_weight / 100.0
        for item in results:
            if item["ml_probability"] is not None:
                item["risk_score"] = round(
                    w_ml * item["ml_probability"] + (1 - w_ml) * item["rule_score"], 1
                )
            item["risk_level"] = (
                "High" if item["risk_score"] >= 60
                else "Medium" if item["risk_score"] >= 30
                else "Low"
            )
        results.sort(key=lambda x: x["risk_score"], reverse=True)
        df = pd.DataFrame(results)

        high_count = int((df["risk_level"] == "High").sum())
        med_count = int((df["risk_level"] == "Medium").sum())
        low_count = int((df["risk_level"] == "Low").sum())
        avg_risk = df["risk_score"].mean()

        # Styled KPI cards
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">Functions</div>'
                f'<div class="metric-value" style="color:#38bdf8;">{len(results)}</div></div>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">High Risk</div>'
                f'<div class="metric-value" style="color:#f87171;">{high_count}</div></div>',
                unsafe_allow_html=True,
            )
        with c3:
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">Medium / Low</div>'
                f'<div class="metric-value" style="color:#fcd34d;">{med_count} / <span style="color:#4ade80;">{low_count}</span></div></div>',
                unsafe_allow_html=True,
            )
        with c4:
            avg_color = "#f87171" if avg_risk >= 60 else "#fcd34d" if avg_risk >= 30 else "#4ade80"
            st.markdown(
                f'<div class="metric-card"><div class="metric-label">Avg Risk Score</div>'
                f'<div class="metric-value" style="color:{avg_color};">{avg_risk:.1f}</div></div>',
                unsafe_allow_html=True,
            )

        st.markdown("<br>", unsafe_allow_html=True)

        # Risk bar chart + summary table side by side
        col_tbl, col_chart = st.columns([3, 2])
        with col_tbl:
            st.subheader(f"Risk Ranking — `{filename}`")
            display_cols = [
                "function", "line", "risk_score", "risk_level",
                "ml_probability", "rule_score", "complexity", "max_nesting", "bare_excepts",
            ]
            st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

            dl_col1, dl_col2 = st.columns(2)
            with dl_col1:
                csv_data = df[display_cols].to_csv(index=False).encode("utf-8")
                st.download_button(
                    "Download CSV Report",
                    data=csv_data,
                    file_name=f"{filename}_risk_report.csv",
                    mime="text/csv",
                    use_container_width=True,
                )
            with dl_col2:
                export_cols = display_cols + ["warnings"]
                json_data = df[export_cols].to_json(orient="records", indent=2).encode("utf-8")
                st.download_button(
                    "Download JSON Report",
                    data=json_data,
                    file_name=f"{filename}_risk_report.json",
                    mime="application/json",
                    use_container_width=True,
                )

        with col_chart:
            st.subheader("Risk Score by Function")
            fig, ax = plt.subplots(figsize=(5, 3.2))
            fig.patch.set_facecolor("#0f172a")
            ax.set_facecolor("#1e293b")
            colors = [
                "#ef4444" if s >= 60 else "#f59e0b" if s >= 30 else "#22c55e"
                for s in df["risk_score"]
            ]
            ax.barh(df["function"], df["risk_score"], color=colors)
            ax.invert_yaxis()
            ax.set_xlim(0, 100)
            ax.set_xlabel("Risk Score (0–100)", color="#cbd5e1")
            ax.tick_params(colors="#cbd5e1")
            for spine in ax.spines.values():
                spine.set_color("#334155")
            st.pyplot(fig)
            plt.close(fig)

        st.subheader("Detailed Findings & Refactors")
        for item in results:
            badge_cls = (
                "badge-high" if item["risk_level"] == "High"
                else "badge-med" if item["risk_level"] == "Medium"
                else "badge-low"
            )
            label = f"{item['function']} (Line {item['line']}) — {item['risk_score']}/100 ({item['risk_level']})"
            with st.expander(label, expanded=(item["risk_level"] == "High")):
                st.markdown(
                    f"**Status:** <span class='badge {badge_cls}'>{item['risk_level'].upper()} RISK</span> "
                    f"&nbsp;·&nbsp; ML Prob: **{item['ml_probability']}%** "
                    f"&nbsp;·&nbsp; Rule Score: **{item['rule_score']}** "
                    f"&nbsp;·&nbsp; Complexity: **{item['complexity']}** "
                    f"&nbsp;·&nbsp; Nesting: **{item['max_nesting']}**",
                    unsafe_allow_html=True,
                )
                if item["warnings"]:
                    for w in item["warnings"]:
                        st.warning(w)
                else:
                    st.success("No major static-analysis warnings detected.")

                if item["risk_level"] in ("High", "Medium"):
                    refactored, changes = suggest_refactor(item)
                    st.markdown("**Refactor Checklist:**")
                    for ch in changes:
                        st.markdown(f"- {ch}")

                    b_col, a_col = st.columns(2)
                    with b_col:
                        st.caption("Original Code")
                        st.code(item["source"], language="python")
                    with a_col:
                        st.caption("Suggested Refactor")
                        st.code(refactored, language="python")

                    diff_text = make_unified_diff(item["source"], refactored, item["function"])
                    if diff_text:
                        st.caption("Unified Diff")
                        st.code(diff_text, language="diff")

        with st.expander("View Full Uploaded Source Code"):
            st.code(source, language="python")
    else:
        st.info("Upload a `.py` file above—or click **Load Demo Sample** in the sidebar to see it in action instantly.")

# ─────────────────────────────────────────────
# TAB 2: MODEL EVALUATION
# ─────────────────────────────────────────────
with tab_eval:
    st.subheader("Random Forest Defect Classifier — Evaluation")
    metrics_path = "models/metrics.json"
    if not os.path.exists(metrics_path):
        st.warning("Run `python src/train_model.py` first to generate `models/metrics.json`.")
    else:
        with open(metrics_path, "r", encoding="utf-8") as f:
            m = json.load(f)

        e1, e2, e3, e4 = st.columns(4)
        e1.metric("Accuracy", f"{m['accuracy']*100:.1f}%")
        e2.metric("Precision (Buggy)", f"{m['precision']*100:.1f}%")
        e3.metric("Recall (Buggy)", f"{m['recall']*100:.1f}%")
        e4.metric("F1-Score (Buggy)", f"{m['f1']*100:.1f}%")

        st.caption(
            f"Evaluated on {m['test_samples']} held-out test samples "
            f"(out of {m['total_samples']} total samples in `data/dataset.csv`)."
        )

        cm_col, fi_col = st.columns(2)
        with cm_col:
            st.markdown("#### Confusion Matrix")
            cm = np.array(m["confusion_matrix"])
            fig, ax = plt.subplots(figsize=(4.5, 3.6))
            fig.patch.set_facecolor("#0f172a")
            ax.set_facecolor("#1e293b")
            ax.imshow(cm, cmap="Blues")
            ax.set_xticks([0, 1])
            ax.set_yticks([0, 1])
            ax.set_xticklabels(["Pred Clean", "Pred Buggy"], color="#cbd5e1")
            ax.set_yticklabels(["Actual Clean", "Actual Buggy"], color="#cbd5e1")
            for i in range(2):
                for j in range(2):
                    ax.text(
                        j, i, str(cm[i, j]), ha="center", va="center",
                        color="white" if cm[i, j] > cm.max() / 2 else "#0f172a",
                        fontsize=14, fontweight="bold",
                    )
            st.pyplot(fig)
            plt.close(fig)

        with fi_col:
            st.markdown("#### Feature Importances")
            fi = sorted(m["feature_importances"].items(), key=lambda x: x[1])
            names = [k for k, _ in fi]
            vals = [v for _, v in fi]
            fig, ax = plt.subplots(figsize=(4.5, 3.6))
            fig.patch.set_facecolor("#0f172a")
            ax.set_facecolor("#1e293b")
            ax.barh(names, vals, color="#38bdf8")
            ax.set_xlabel("Importance", color="#cbd5e1")
            ax.tick_params(colors="#cbd5e1")
            for spine in ax.spines.values():
                spine.set_color("#334155")
            st.pyplot(fig)
            plt.close(fig)
