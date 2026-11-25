"""scikit-ops: @op functions, parsed from source without importing them.

Importing would need each op's environment; parsing needs nothing. The ID is
the one skop.discover() reports: module path, a colon, function name.
"""

from __future__ import annotations

import ast
from pathlib import Path

from . import dois, github_tree


def _is_op(decorator: ast.expr) -> bool:
    target = decorator.func if isinstance(decorator, ast.Call) else decorator
    return (isinstance(target, ast.Name) and target.id == "op") or (
        isinstance(target, ast.Attribute) and target.attr == "op"
    )


def harvest(toolkit, source: str | None = None):
    ref = toolkit.hints["ref"]
    if source:
        root = Path(source).expanduser()
        files = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob("src/skop/ops/**/*.py")}
        where = source
    else:
        files = github_tree("apposed/scikit-ops", ref)
        where = f"https://github.com/apposed/scikit-ops/tree/{ref}"
    symbols = []
    for path, data in sorted(files.items()):
        if not (path.startswith("src/skop/ops/") and path.endswith(".py")):
            continue
        parts = path[len("src/") : -len(".py")].split("/")
        if any(p.startswith("_") and p != "__init__" for p in parts):
            continue
        if parts[-1] == "__init__":
            parts = parts[:-1]
        module = ".".join(parts)
        tree = ast.parse(data)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and any(_is_op(d) for d in node.decorator_list):
                symbols.append(
                    {
                        "id": f"{module}:{node.name}",
                        "name": f"{module}:{node.name}",
                        "kind": "function",
                        "module": module,
                        "url": f"https://github.com/apposed/scikit-ops/blob/{ref}/{path}#L{node.lineno}",
                        "dois": dois(ast.get_docstring(node)),
                    }
                )
    return ref, where, symbols
