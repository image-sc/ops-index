"""OpenCV: introspect cv2, and expand algorithm-selecting flags into symbols.

OpenCV often chooses an algorithm by a flag (cv2.threshold with THRESH_OTSU),
so each flag of a known family becomes a symbol of its own, carrying the
flag as its binding.
"""

import cv2

from ._python import functions

DOCS = "https://docs.opencv.org/4.x"
# Flag families: constant prefix -> the function the flag is passed to.
FLAGS = {"THRESH_": "threshold", "ADAPTIVE_THRESH_": "adaptiveThreshold"}


def harvest(toolkit):
    pages = toolkit.hints.get("pages", {})
    symbols = functions(
        "cv2",
        lambda m, n: f"{DOCS}/{pages[n]}" if n in pages else f"{DOCS}/",
        kinds=("function",),
    )
    for s in symbols:
        s["id"] = s["name"]
    for prefix, function in FLAGS.items():
        for const in dir(cv2):
            if const.startswith(prefix) and not (prefix == "THRESH_" and const.startswith("THRESH_MASK")):
                symbols.append(
                    {
                        "id": f"{function}[{const}]",
                        "name": f"cv2.{function}(…, cv2.{const})",
                        "kind": "flag",
                        "module": "cv2",
                        "url": f"{DOCS}/{pages[function]}" if function in pages else f"{DOCS}/",
                        "binding": {"flag": const},
                    }
                )
    return cv2.__version__, "installed package opencv-python-headless (PyPI)", symbols
