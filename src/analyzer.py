import ast
from radon.complexity import cc_visit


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
