"""scipy.ndimage: introspect the installed package."""

import scipy

from ._python import functions


def harvest(toolkit):
    symbols = functions(
        "scipy.ndimage",
        lambda m, n: f"https://docs.scipy.org/doc/scipy/reference/generated/{m}.{n}.html",
        kinds=("function",),
    )
    return scipy.__version__, "installed package (PyPI)", symbols
