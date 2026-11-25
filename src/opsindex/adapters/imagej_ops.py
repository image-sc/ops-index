"""ImageJ Ops: read the SciJava plugin index in the release jar.

Each op is a plugin whose type is an interface nested in net.imagej.ops.Ops,
and the op name follows from that interface: Ops$Threshold$Otsu is
threshold.otsu.
"""

import json

from . import fetch, jar_entry

REPO = "https://maven.scijava.org/content/groups/public/net/imagej/imagej-ops/{v}/imagej-ops-{v}.jar"
GITHUB = "https://github.com/imagej/imagej-ops/blob/master/src/main/java/{}.java"


def _decapitalize(part: str) -> str:
    # Note: ImageJ Ops spells Ops$Threshold$IJ1 as threshold.ij1, so an
    # all-capitals part is lowered whole.
    return part.lower() if part.upper() == part else part[0].lower() + part[1:]


def _op_name(iface: str) -> str:
    parts = iface.split("Ops$", 1)[1].split("$")
    return ".".join(_decapitalize(p) for p in parts)


def harvest(toolkit):
    version = toolkit.hints["release"]
    data = jar_entry(fetch(REPO.format(v=version)), "META-INF/json/org.scijava.plugin.Plugin")
    symbols = {}
    # The index is a sequence of JSON objects, one per plugin, not a list.
    decoder, text, pos = json.JSONDecoder(), data.decode(), 0
    while pos < len(text):
        while pos < len(text) and text[pos].isspace():
            pos += 1
        if pos >= len(text):
            break
        item, pos = decoder.raw_decode(text, pos)
        iface = (item.get("values") or {}).get("type", "")
        if "net.imagej.ops.Ops$" not in iface:
            continue
        name = _op_name(iface)
        cls = item["class"]
        sid = f"{name}@{cls.rsplit('.', 1)[-1]}"
        symbols[sid] = {
            "id": sid,
            "name": name,
            "kind": "op",
            "module": cls.rsplit(".", 1)[0],
            "url": GITHUB.format(cls.split("$")[0].replace(".", "/")),
            "class": cls,
        }
    return version, REPO.format(v=version), list(symbols.values())
