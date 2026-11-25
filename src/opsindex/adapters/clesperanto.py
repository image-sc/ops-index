"""clEsperanto: introspect the installed pyclesperanto package.

The same operations exist in CLIJ2 for Fiji and in clesperanto for other
languages; the Python package is the one CI can install. Its documentation
site has no per-function pages, so symbols link to their source.
"""

import inspect
import os

import pyclesperanto as cle

from ._python import functions

GITHUB = "https://github.com/clEsperanto/pyclesperanto/blob/{v}/pyclesperanto/{path}#L{line}"


def _source(module, name):
    try:
        fn = inspect.unwrap(getattr(cle, name))
        path = os.path.relpath(inspect.getsourcefile(fn), os.path.dirname(cle.__file__))
        return GITHUB.format(v=cle.__version__, path=path, line=inspect.getsourcelines(fn)[1])
    except (TypeError, OSError):
        return f"https://github.com/clEsperanto/pyclesperanto/tree/{cle.__version__}"


def harvest(toolkit):
    symbols = functions("pyclesperanto", _source, kinds=("function",))
    return cle.__version__, "installed package (PyPI)", symbols
