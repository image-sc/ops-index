"""ImageJ (1.x): menu commands from IJ_Props.txt, and AutoThresholder's methods.

ImageJ chooses a threshold method by name, from the AutoThresholder.Method
enum, both in Java (AutoThresholder.getThreshold) and in the macro language
(setAutoThreshold), so each method becomes a flag symbol on each of those.
"""

import re

from . import github_tree

API = "https://imagej.net/ij/developer/api/ij/"
MACRO = "https://imagej.net/ij/developer/macro/functions.html#setAutoThreshold"


def harvest(toolkit):
    ref = toolkit.hints["ref"]
    files = github_tree("imagej/ImageJ", ref)
    symbols = []

    for line in files["IJ_Props.txt"].decode("latin-1").splitlines():
        m = re.match(r'\w+\d+="([^"]+)",(ij\.[\w.]+)', line)
        if m and m.group(1) != "-":
            label, cls = m.groups()
            cls_path = cls.split("(")[0].replace(".", "/")
            symbols.append(
                {
                    "id": f"command:{label}",
                    "name": f"{label} (command)",
                    "kind": "command",
                    "module": cls.split("(")[0],
                    "url": f"{API}{cls_path}.html",
                }
            )

    source = files["ij/process/AutoThresholder.java"].decode()
    methods = re.search(r"enum Method\s*\{([^}]*)\}", source).group(1)
    for method in re.findall(r"\b([A-Z]\w*)\b", methods):
        symbols.append(
            {
                "id": f"AutoThresholder.getThreshold[{method}]",
                "name": f"AutoThresholder.getThreshold(Method.{method}, histogram)",
                "kind": "flag",
                "module": "ij.process.AutoThresholder",
                "url": f"{API}ij/process/AutoThresholder.html",
                "binding": {"method": method},
            }
        )
        symbols.append(
            {
                "id": f"setAutoThreshold[{method}]",
                "name": f'setAutoThreshold("{method}")',
                "kind": "flag",
                "module": "macro language",
                "url": MACRO,
                "binding": {"method": method},
            }
        )
    return ref, f"https://github.com/imagej/ImageJ/tree/{ref}", symbols
