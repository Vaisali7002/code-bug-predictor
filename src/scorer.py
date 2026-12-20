def score_function(metrics: dict) -> dict:
    """Compute a 0-100 rule-based bug risk score and human-readable warnings."""
    score = 0
    warnings = []

    cc = metrics["complexity"]
    if cc >= 10:
        score += 35
        warnings.append(f"High cyclomatic complexity ({cc})")
    elif cc >= 6:
        score += 20
        warnings.append(f"Moderate cyclomatic complexity ({cc})")

    nesting = metrics["max_nesting"]
    if nesting >= 4:
        score += 25
        warnings.append(f"Deep nesting depth ({nesting} levels)")
    elif nesting == 3:
        score += 12
        warnings.append(f"Moderate nesting depth ({nesting} levels)")

    loc = metrics["loc"]
    if loc >= 50:
        score += 20
        warnings.append(f"Long function ({loc} lines)")
    elif loc >= 25:
        score += 10
        warnings.append(f"Getting long ({loc} lines)")

    params = metrics["params"]
    if params >= 5:
        score += 10
        warnings.append(f"Too many parameters ({params})")

    bare = metrics["bare_excepts"]
    if bare > 0:
        score += 15 * bare
        warnings.append(f"Bare 'except:' block found ({bare})")

    score = min(score, 100)

    if score >= 60:
        level = "High"
    elif score >= 30:
        level = "Medium"
    else:
        level = "Low"

    return {
        **metrics,
        "risk_score": score,
        "risk_level": level,
        "warnings": warnings,
    }


def score_all(metrics_list: list[dict]) -> list[dict]:
    scored = [score_function(m) for m in metrics_list]
    return sorted(scored, key=lambda x: x["risk_score"], reverse=True)
