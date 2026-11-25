"""ITK, harvested through SimpleITK's procedural interface.

SimpleITK wraps ITK's image filters one to one, so its class list is a
reliable inventory of ITK's filters. Symbols are named by the ITK class; the
SimpleITK spelling is kept as the name users of Python call.
"""

import inspect

import SimpleITK as sitk

DOXYGEN = "https://docs.itk.org/projects/doxygen/en/stable/classitk_1_1{}.html"


def harvest(toolkit):
    symbols = []
    for name in dir(sitk):
        obj = getattr(sitk, name)
        if inspect.isclass(obj) and name.endswith("ImageFilter"):
            symbols.append(
                {
                    "id": f"itk::{name}",
                    "name": name,
                    "aka": f"sitk.{name}",
                    "kind": "class",
                    "module": "ITK",
                    "url": DOXYGEN.format(name),
                }
            )
    return f"ITK via SimpleITK {sitk.Version_VersionString()}", "installed package SimpleITK (PyPI)", symbols
