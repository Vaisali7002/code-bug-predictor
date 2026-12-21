import ast
import re
from radon.complexity import cc_visit

SECRET_VAR_PATTERN = re.compile(r"(password|passwd|secret|api_key|token|auth_key)", re.IGNORECASE)


def max_nesting_depth(node: ast.AST, current: int = 0) -> int:
    """Calculate the deepest level of nested loops/conditionals in a function."""
    nesting_nodes = (ast.If, ast.For, ast.While, ast.With, ast.Try)
    depth = current
    for child in ast.iter_child_nodes(node):
        if isinstance(child, nesting_nodes):
            depth = max(depth, max_nesting_depth(child, current + 1))
        else:
            depth = max(depth, max_nesting_depth(child, current))
    return depth


def count_bare_excepts(node: ast.AST) -> int:
    """Count 'except:' blocks that don't specify an exception type."""
    return sum(
        1 for child in ast.walk(node)
        if isinstance(child, ast.ExceptHandler) and child.type is None
    )


def count_mutable_defaults(node: ast.FunctionDef | ast.AsyncFunctionDef) -> int:
    """Count mutable default arguments like [], {}, or set()."""
    mutable_types = (ast.List, ast.Dict, ast.Set)
    count = 0
    for default in node.args.defaults + node.args.kw_defaults:
        if isinstance(default, mutable_types):
            count += 1
        elif isinstance(default, ast.Call) and isinstance(default.func, ast.Name):
            if default.func.id in ("list", "dict", "set"):
                count += 1
    return count


def count_unclosed_opens(node: ast.AST) -> int:
    """Count open(...) calls that are not managed by a 'with' statement."""
    safe_opens = set()
    for child in ast.walk(node):
        if isinstance(child, (ast.With, ast.AsyncWith)):
            for item in child.items:
                for sub in ast.walk(item.context_expr):
                    if isinstance(sub, ast.Call):
                        safe_opens.add(sub)

    unclosed = 0
    for child in ast.walk(node):
        if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
            if child.func.id == "open" and child not in safe_opens:
                unclosed += 1
    return unclosed


def count_hardcoded_secrets(node: ast.AST) -> int:
    """Count assignments of non-empty string literals to secret-like variable names."""
    count = 0
    for child in ast.walk(node):
        if isinstance(child, ast.Assign) and isinstance(child.value, ast.Constant):
            if isinstance(child.value.value, str) and len(child.value.value) >= 4:
                for target in child.targets:
                    if isinstance(target, ast.Name) and SECRET_VAR_PATTERN.search(target.id):
                        count += 1
    return count


def analyze_code(source: str) -> list[dict]:
    """Analyze Python source code and return metrics and source per function."""
    tree = ast.parse(source)
    cc_map = {block.name: block.complexity for block in cc_visit(source)}

    results = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            loc = (node.end_lineno or node.lineno) - node.lineno + 1
            source_segment = ast.get_source_segment(source, node) or ""
            results.append({
                "function": node.name,
                "line": node.lineno,
                "loc": loc,
                "params": len(node.args.args),
                "complexity": cc_map.get(node.name, 1),
                "max_nesting": max_nesting_depth(node),
                "bare_excepts": count_bare_excepts(node),
                "mutable_defaults": count_mutable_defaults(node),
                "unclosed_opens": count_unclosed_opens(node),
                "hardcoded_secrets": count_hardcoded_secrets(node),
                "source": source_segment,
            })
    return results


if __name__ == "__main__":
    import sys
    path = sys.argv[1]
    with open(path, "r", encoding="utf-8") as f:
        code = f.read()
    for item in analyze_code(code):
        print(item)
