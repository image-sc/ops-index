"""Shared introspection for toolkits installed as Python packages."""

from __future__ import annotations

import importlib
import inspect

from . import dois


def functions(module_name: str, url, kinds=("function", "class")) -> list[dict]:
    """Every public function (and optionally class) of a module, as symbols."""
    module = importlib.import_module(module_name)
    names = getattr(module, "__all__", None) or [n for n in dir(module) if not n.startswith("_")]
    symbols = []
    for name in names:
        obj = getattr(module, name, None)
        if obj is None or inspect.ismodule(obj):
            continue
        if inspect.isclass(obj):
            kind = "class"
        elif callable(obj):
            kind = "function"
        else:
            continue
        if kind not in kinds:
            continue
        symbols.append(
            {
                "id": f"{module_name}.{name}",
                "name": name,
                "kind": kind,
                "module": module_name,
                "url": url(module_name, name),
                "dois": dois(inspect.getdoc(obj)),
            }
        )
    return symbols
