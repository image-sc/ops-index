"""SciJava Ops: read the ops.yaml that scijava-ops-indexer writes into each jar.

One symbol per op name and declaring class or method, since that is the
granularity at which an op's contract differs: ComputeOtsuThreshold takes a
histogram, ApplyThresholdMethod$Otsu takes an image. Overloads of one method
are merged and counted.
"""

from __future__ import annotations

import urllib.parse
from pathlib import Path

import yaml

from . import dois, fetch, jar_entry

CENTRAL = "https://repo1.maven.org/maven2/org/scijava/{a}/{v}/{a}-{v}.jar"
Loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def harvest(toolkit, source: str | None = None):
    hints = toolkit.hints
    artifact = hints["artifact"]
    if source:
        path = Path(source).expanduser()
        text = path.read_bytes() if path.suffix != ".jar" else jar_entry(path.read_bytes(), "ops.yaml")
        # Note: The harvest is committed, so it must not record a path on this machine.
        where = f"{path.name} from a local build of {artifact}"
    else:
        url = CENTRAL.format(a=artifact, v=hints["release"])
        text = jar_entry(fetch(url), "ops.yaml")
        where = url
    ops = yaml.load(text, Loader=Loader)

    symbols: dict[str, dict] = {}
    version = None
    for entry in ops:
        op = entry["op"]
        version = version or op.get("version")
        kind, _, target = op["source"].partition(":/")
        target = urllib.parse.unquote(target).split("(")[0]
        if kind == "javaClass":
            fqcn, member = target, None
        else:
            fqcn, _, member = target.rpartition(".")
        outer = fqcn.split("$")[0]
        simple = fqcn.rsplit(".", 1)[-1] + (f".{member}" if member else "")
        url = f"{hints['source_url']}/{outer.replace('.', '/')}.java"
        for name in op["names"]:
            sid = f"{name}@{simple}"
            if sid in symbols:
                symbols[sid]["signatures"] += 1
                continue
            symbols[sid] = {
                "id": sid,
                "name": name,
                "kind": "op",
                "module": outer.rsplit(".", 1)[0],
                "url": url,
                "class": fqcn,
                "signatures": 1,
                "dois": dois(op.get("description")),
            }
    return version, where, list(symbols.values())
