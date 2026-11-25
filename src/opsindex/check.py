"""Checks for CI: the index is consistent, its DOIs resolve, its examples run."""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request

from . import model
from .adapters import load_harvest
from .match import match_all


def _doi_exists(doi: str) -> bool:
    # The handle API answers without following the redirect to the publisher.
    url = f"https://doi.org/api/handles/{doi}"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.load(r).get("responseCode") == 1
    except (OSError, ValueError):
        return False


def runs_examples(toolkit: model.Toolkit) -> bool:
    """Whether CI runs this toolkit's examples: those that install from PyPI."""
    return toolkit.language.startswith("Python") or toolkit.id in ("opencv", "itk", "clesperanto")


def check(dois: bool = False, examples: bool = False) -> int:
    problems = []
    index = model.load()  # Raises on structural problems.
    results = match_all(index)
    keys = {i.key for r in results.values() for i in r.implementations}

    for tk in index.toolkits.values():
        if tk.adapter and load_harvest(tk.id) is None:
            problems.append(f"{tk.id}: no harvest; run `opsindex harvest {tk.id}`")
    for r in results.values():
        for i in r.implementations:
            contracts = {c.id for c in index.tasks[index.algorithms[i.algorithm].task].contracts}
            if i.contract not in contracts:
                problems.append(f"{i.key}: contract {i.contract!r} is not one of {sorted(contracts)}")
        for u in r.unmapped:
            if u.why.startswith("override names"):
                problems.append(f"{r.toolkit.id}: override for {u.symbol!r}, which the harvest lacks")
    for e in index.evidence:
        for role in ("subject", "reference"):
            if e[role] not in keys:
                problems.append(f"evidence for {e['algorithm']}: {role} {e[role]!r} is no known implementation")

    if dois:
        for a in index.algorithms.values():
            refs = a.references + [r for v in a.variants for r in v.references]
            for r in refs:
                if r.doi and not _doi_exists(r.doi):
                    problems.append(f"{a.id}: DOI {r.doi} does not resolve")

    if examples:
        for r in results.values():
            if not runs_examples(r.toolkit):
                continue
            for i in r.implementations:
                if not i.example:
                    continue
                run = subprocess.run([sys.executable, "-c", i.example], capture_output=True, text=True, check=False)
                status = "ok" if run.returncode == 0 else "FAILED"
                print(f"example {i.key}: {status}")
                if run.returncode:
                    problems.append(f"example {i.key} failed:\n{run.stderr.strip()[-500:]}")

    for p in problems:
        print(f"problem: {p}")
    print(f"{len(problems)} problems")
    return 1 if problems else 0
