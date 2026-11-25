"""scikit-image: introspect the installed package."""

import skimage

from ._python import functions


def harvest(toolkit):
    symbols = []
    for module in toolkit.hints.get("modules", []):
        symbols += functions(
            module,
            lambda m, n: f"https://scikit-image.org/docs/stable/api/{m}.html#{m}.{n}",
            kinds=("function",),
        )
    return skimage.__version__, "installed package (PyPI)", symbols
