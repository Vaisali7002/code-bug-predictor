import difflib
import re


def suggest_refactor(func_metrics: dict) -> tuple[str, list[str]]:
    """Generate a refactored version of a function and a list of applied/suggested changes."""
    original = func_metrics.get("source", "")
    refactored = original
    changes = []

    if not original:
        return original, ["Could not extract source segment for this function."]

    # 1. Auto-fix bare 'except:' blocks
    if func_metrics["bare_excepts"] > 0:
        refactored = re.sub(
            r"(?m)^(\s*)except\s*:",
            r"\1except Exception as exc:  # TODO: narrow exception type",
            refactored,
        )
        changes.append("Replaced bare `except:` with `except Exception as exc:` to avoid catching system exits.")

    # 2. Structural suggestions for high complexity / deep nesting
    if func_metrics["max_nesting"] >= 3:
        changes.append("Reduce nesting depth using early returns (guard clauses) or helper functions.")

    if func_metrics["complexity"] >= 6:
        changes.append("Split branching logic into smaller, single-purpose helper functions.")

    if func_metrics["params"] >= 5:
        changes.append("Group related parameters into a dictionary or `@dataclass`.")

    if func_metrics["loc"] >= 25:
        changes.append("Break this long function into shorter steps (aim for under 25 lines per function).")

    return refactored, changes


def make_unified_diff(original: str, refactored: str, func_name: str) -> str:
    """Create a unified diff string comparing original and refactored code."""
    diff = difflib.unified_diff(
        original.splitlines(),
        refactored.splitlines(),
        fromfile=f"{func_name} (original)",
        tofile=f"{func_name} (refactored)",
        lineterm="",
    )
    return "\n".join(diff)
