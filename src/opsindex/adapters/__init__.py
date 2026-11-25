"""Adapters: turn what a toolkit publishes about itself into symbols.

Each adapter module defines ``harvest(toolkit) -> (version, source, symbols)``.
A symbol is a plain dict:

- ``id``: unique within the toolkit, and what hints refer to;
- ``name``: what a user types or clicks, if different from ``id``;
- ``kind``: function, class, flag, command, op, type;
- ``module``: the module, package, category or menu holding it;
- ``url``: where its documentation or source is;
- ``dois``: DOIs found in its documentation;
- ``binding``: fixed arguments, for a symbol that is a function plus a flag.

Adapters keep facts only (names, links, citations), never documentation prose.
"""

from __future__ import annotations

import datetime
import importlib
import io
import json
import re
import subprocess
import tarfile
import time
import urllib.request
import zipfile
from pathlib import Path

from ..model import HARVEST, Toolkit

DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>{}|\\^`\]\[,;]+)", re.IGNORECASE)
CACHE = HARVEST / ".cache"


def dois(text: str | None) -> list[str]:
    """DOIs cited in a piece of documentation, normalized to lower case."""
    found = []
    for m in DOI.finditer(text or ""):
        doi = m.group(1).rstrip(".)").lower()
        if doi.count("(") > doi.count(")"):
            doi += ")"
        if doi not in found:
            found.append(doi)
    return found


def tokens(name: str) -> list[str]:
    """Split an identifier into lower-case words: camelCase, snake_case, dotted."""
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", name)
    return [t for t in re.split(r"[^A-Za-z0-9]+", name.lower()) if t]


def fetch(url: str, cache: bool = True, client: str = "urllib") -> bytes:
    """Download a URL, caching it under harvest/.cache so reruns are cheap.

    ``client="curl"`` downloads with the curl program, identifying as curl,
    for sites that refuse other clients.
    """
    path = CACHE / re.sub(r"[^A-Za-z0-9._-]+", "_", url)[-200:]
    if cache and path.exists():
        return path.read_bytes()
    if client == "curl":
        data = subprocess.run(["curl", "-sSfL", "--max-time", "60", url], check=True, capture_output=True).stdout
        time.sleep(1)  # Note: Be gentle; one page per second at most.
    else:
        request = urllib.request.Request(url, headers={"User-Agent": "opsindex-harvester"})
        with urllib.request.urlopen(request, timeout=60) as response:
            data = response.read()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


def github_tree(repo: str, ref: str) -> dict[str, bytes]:
    """Every file of a GitHub repository at a ref, keyed by path within it."""
    data = fetch(f"https://codeload.github.com/{repo}/tar.gz/{ref}")
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for member in tar.getmembers():
            if member.isfile():
                path = member.name.split("/", 1)[1]
                files[path] = tar.extractfile(member).read()
    return files


def jar_entry(data: bytes, name: str) -> bytes:
    with zipfile.ZipFile(io.BytesIO(data)) as jar:
        return jar.read(name)


def harvest(toolkit: Toolkit, source: str | None = None) -> Path:
    """Run a toolkit's adapter, writing harvest/<toolkit>.json.

    ``source`` overrides where the adapter reads from, such as a local build
    in place of the latest release; adapters that take no source ignore it.
    """
    module = importlib.import_module(f"{__name__}.{toolkit.adapter}")
    if source is not None:
        version, source, symbols = module.harvest(toolkit, source=source)
    else:
        version, source, symbols = module.harvest(toolkit)
    seen = set()
    for s in symbols:
        if s["id"] in seen:
            raise ValueError(f"{toolkit.id}: duplicate symbol {s['id']}")
        seen.add(s["id"])
        s.setdefault("name", s["id"])
        s.setdefault("dois", [])
    out = HARVEST / f"{toolkit.id}.json"
    out.write_text(
        json.dumps(
            {
                "toolkit": toolkit.id,
                "version": version,
                "source": source,
                "harvested": datetime.date.today().isoformat(),
                "symbols": sorted(symbols, key=lambda s: s["id"]),
            },
            indent=1,
            ensure_ascii=False,
        )
        + "\n"
    )
    return out


def load_harvest(toolkit_id: str) -> dict | None:
    path = HARVEST / f"{toolkit_id}.json"
    return json.loads(path.read_text()) if path.exists() else None
