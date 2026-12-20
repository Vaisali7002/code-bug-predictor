import streamlit as st
import pandas as pd
from src.analyzer import analyze_code
from src.scorer import score_all
from src.refactor import suggest_refactor, make_unified_diff

st.set_page_config(page_title="Code Bug-Risk Predictor", layout="wide")

st.title("Code Bug-Risk Predictor")
st.write(
    "Upload a Python (`.py`) file to analyze function complexity, predict bug risk "
    "with a Random Forest model + static rules, and view suggested refactors."
)

uploaded_file = st.file_uploader("Upload a Python file", type=["py"])

if uploaded_file is not None:
    source = uploaded_file.read().decode("utf-8", errors="replace")

    try:
        metrics = analyze_code(source)
    except SyntaxError as e:
        st.error(f"Syntax error in uploaded file: {e}")
        st.stop()

    if not metrics:
        st.info("No functions found in this file.")
        st.stop()

    results = score_all(metrics)
    df = pd.DataFrame(results)

    # Top summary metrics
    c1, c2, c3 = st.columns(3)
    c1.metric("Functions Analyzed", len(results))
    c2.metric("High-Risk Functions", int((df["risk_level"] == "High").sum()))
    c3.metric("Average Risk Score", f"{df['risk_score'].mean():.1f} / 100")

    st.subheader("Risk Summary Table")
    display_cols = [
        "function", "line", "risk_score", "risk_level",
        "ml_probability", "rule_score",
        "complexity", "max_nesting", "loc", "params", "bare_excepts",
    ]
    st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

    st.subheader("Detailed Findings & Suggested Refactors")
    for item in results:
        label = f"{item['function']} (Line {item['line']}) — {item['risk_score']}/100 ({item['risk_level']})"
        with st.expander(label, expanded=(item["risk_level"] == "High")):
            if item["warnings"]:
                for w in item["warnings"]:
                    st.warning(w)
            else:
                st.success("No major static-analysis warnings detected.")

            if item["risk_level"] in ("High", "Medium"):
                refactored, changes = suggest_refactor(item)
                st.markdown("**Refactor Suggestions:**")
                for ch in changes:
                    st.markdown(f"- {ch}")

                col_before, col_after = st.columns(2)
                with col_before:
                    st.caption("Original Code")
                    st.code(item["source"], language="python")
                with col_after:
                    st.caption("Suggested Refactor")
                    st.code(refactored, language="python")

                diff_text = make_unified_diff(item["source"], refactored, item["function"])
                if diff_text:
                    st.caption("Unified Diff")
                    st.code(diff_text, language="diff")

    with st.expander("View Full Uploaded Source Code"):
        st.code(source, language="python")
