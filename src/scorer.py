import os
import joblib
import pandas as pd

FEATURES = ["loc", "params", "complexity", "max_nesting", "bare_excepts"]
MODEL_PATH = os.path.join("models", "bug_model.joblib")

_model = joblib.load(MODEL_PATH) if os.path.exists(MODEL_PATH) else None


def predict_ml_risk(metrics: dict) -> float | None:
    """Return ML-predicted bug probability (0-100), or None if model missing."""
    if _model is None:
        return None
    X = pd.DataFrame([{k: metrics[k] for k in FEATURES}])
    prob = _model.predict_proba(X)[0][1]
    return round(float(prob) * 100, 1)


def score_function(metrics: dict) -> dict:
    """Compute rule-based warnings, rule score, and ML bug-risk probability."""
    rule_score = 0
    warnings = []

    cc = metrics["complexity"]
    if cc >= 10:
        rule_score += 35
        warnings.append(f"High cyclomatic complexity ({cc})")
    elif cc >= 6:
        rule_score += 20
        warnings.append(f"Moderate cyclomatic complexity ({cc})")

    nesting = metrics["max_nesting"]
    if nesting >= 4:
        rule_score += 25
        warnings.append(f"Deep nesting depth ({nesting} levels)")
    elif nesting == 3:
        rule_score += 12
        warnings.append(f"Moderate nesting depth ({nesting} levels)")

    loc = metrics["loc"]
    if loc >= 50:
        rule_score += 20
        warnings.append(f"Long function ({loc} lines)")
    elif loc >= 25:
        rule_score += 10
        warnings.append(f"Getting long ({loc} lines)")

    params = metrics["params"]
    if params >= 5:
        rule_score += 10
        warnings.append(f"Too many parameters ({params})")

    bare = metrics.get("bare_excepts", 0)
    if bare > 0:
        rule_score += 15 * bare
        warnings.append(f"Bare 'except:' block found ({bare})")

    mutable = metrics.get("mutable_defaults", 0)
    if mutable > 0:
        rule_score += 20 * mutable
        warnings.append(f"Mutable default argument detected ({mutable}) — use None instead")

    unclosed = metrics.get("unclosed_opens", 0)
    if unclosed > 0:
        rule_score += 15 * unclosed
        warnings.append(f"Unclosed open() call without 'with' context manager ({unclosed})")

    secrets = metrics.get("hardcoded_secrets", 0)
    if secrets > 0:
        rule_score += 30 * secrets
        warnings.append(f"Potential hardcoded secret/credential detected ({secrets})")

    rule_score = min(rule_score, 100)
    ml_prob = predict_ml_risk(metrics)

    final_score = round(0.6 * ml_prob + 0.4 * rule_score, 1) if ml_prob is not None else float(rule_score)

    if final_score >= 60:
        level = "High"
    elif final_score >= 30:
        level = "Medium"
    else:
        level = "Low"

    return {
        **metrics,
        "rule_score": rule_score,
        "ml_probability": ml_prob,
        "risk_score": final_score,
        "risk_level": level,
        "warnings": warnings,
    }


def score_all(metrics_list: list[dict]) -> list[dict]:
    scored = [score_function(m) for m in metrics_list]
    return sorted(scored, key=lambda x: x["risk_score"], reverse=True)
