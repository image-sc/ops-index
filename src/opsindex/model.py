"""Load and validate the curated index: tasks, algorithms, toolkits, evidence."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "index"
HARVEST = ROOT / "harvest"

# A variant section in an algorithm's prose: "## Title {#variant-id}".
# Reference roles that do not identify an algorithm, and so never drive matching.
NON_DEFINING = {"survey", "background"}

VARIANT_HEADING = re.compile(r"^(#{2,6})\s+(.*?)\s*\{#([a-z0-9-]+)\}\s*$", re.MULTILINE)


@dataclass
class Contract:
    id: str
    shape: str


@dataclass
class Task:
    id: str
    title: str
    summary: str
    namespace: str
    parent: str | None = None
    contracts: list[Contract] = field(default_factory=list)


@dataclass
class Reference:
    cite: str
    doi: str | None = None
    role: str | None = None


@dataclass
class Variant:
    id: str
    title: str
    op: str
    match: list[str] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)


@dataclass
class Step:
    role: str
    task: str
    default: str | None = None


@dataclass
class Algorithm:
    id: str
    title: str
    task: str
    op: str
    body: str
    aliases: list[str] = field(default_factory=list)
    match: list[str] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)
    variants: list[Variant] = field(default_factory=list)
    related: list[dict] = field(default_factory=list)
    steps: list[Step] = field(default_factory=list)

    def variant(self, vid: str) -> Variant:
        for v in self.variants:
            if v.id == vid:
                return v
        raise KeyError(f"{self.id} has no variant {vid!r}")

    def defining(self) -> list[tuple[Reference, str | None]]:
        """References that define this algorithm or a variant, with the variant's ID.

        Surveys and background reading are cited by many algorithms, so citing
        one says nothing about which algorithm a symbol implements.
        """
        refs = [(r, None) for r in self.references]
        refs += [(r, v.id) for v in self.variants for r in v.references]
        return [(r, vid) for r, vid in refs if r.role not in NON_DEFINING]

    def dois(self) -> dict[str, str | None]:
        """Each defining DOI, mapped to the variant citing it (None: the algorithm)."""
        return {r.doi.lower(): vid for r, vid in self.defining() if r.doi}


@dataclass
class Toolkit:
    id: str
    name: str
    language: str
    license: str
    url: str
    paradigm: list[str]
    open_source: bool
    adapter: str | None
    hints: dict
    notes: str = ""
    source: str | None = None
    binds: str | None = None


@dataclass
class Index:
    tasks: dict[str, Task]
    algorithms: dict[str, Algorithm]
    toolkits: dict[str, Toolkit]
    evidence: list[dict]
    # Every address a link may use, mapped to (algorithm id, variant id or None).
    addresses: dict[str, tuple[str, str | None]]

    def resolve(self, address: str) -> tuple[str, str | None]:
        """Resolve an algorithm ID, alias, op name or 'algo#variant' address."""
        key = address.strip().lower()
        if key in self.addresses:
            return self.addresses[key]
        raise KeyError(f"unknown algorithm address {address!r}")

    def task_algorithms(self, task_id: str) -> list[Algorithm]:
        return [a for a in self.algorithms.values() if a.task == task_id]

    def subtasks(self, task_id: str | None) -> list[Task]:
        return [t for t in self.tasks.values() if t.parent == task_id]


def _refs(items) -> list[Reference]:
    return [Reference(**r) for r in items or []]


def load_algorithm(path: Path) -> Algorithm:
    text = path.read_text()
    if not text.startswith("---\n"):
        raise ValueError(f"{path.name}: missing front matter")
    _, front, body = text.split("---\n", 2)
    meta = yaml.safe_load(front)
    variants = [
        Variant(
            id=v["id"],
            title=v["title"],
            op=v["op"],
            match=v.get("match", []),
            references=_refs(v.get("references")),
        )
        for v in meta.get("variants", [])
    ]
    return Algorithm(
        id=meta["id"],
        title=meta["title"],
        task=meta["task"],
        op=meta["op"],
        body=body.strip() + "\n",
        aliases=meta.get("aliases", []),
        match=meta.get("match", []),
        references=_refs(meta.get("references")),
        variants=variants,
        related=meta.get("related", []),
        steps=[Step(**s) for s in meta.get("steps", [])],
    )


def load(root: Path = INDEX) -> Index:
    tasks = {}
    for t in yaml.safe_load((root / "tasks.yaml").read_text()):
        contracts = [Contract(**c) for c in t.pop("contracts", [])]
        tasks[t["id"]] = Task(contracts=contracts, **t)

    algorithms = {}
    for path in sorted((root / "algorithms").glob("*.md")):
        a = load_algorithm(path)
        if a.id != path.stem:
            raise ValueError(f"{path.name}: id {a.id!r} does not match file name")
        algorithms[a.id] = a

    toolkits = {}
    for path in sorted((root / "toolkits").glob("*.yaml")):
        meta = yaml.safe_load(path.read_text())
        meta.setdefault("hints", {})
        meta["open_source"] = meta.pop("open", True)
        toolkits[meta["id"]] = Toolkit(**meta)

    evidence = []
    for path in sorted((root / "evidence").glob("*.yaml")):
        evidence.extend(yaml.safe_load(path.read_text()) or [])

    addresses = _addresses(algorithms)
    index = Index(tasks, algorithms, toolkits, evidence, addresses)
    problems = validate(index)
    if problems:
        raise ValueError("invalid index:\n  " + "\n  ".join(problems))
    return index


def _addresses(algorithms: dict[str, Algorithm]) -> dict[str, tuple[str, str | None]]:
    addresses: dict[str, tuple[str, str | None]] = {}

    def add(key: str, target: tuple[str, str | None]) -> None:
        key = key.lower()
        if key in addresses and addresses[key] != target:
            raise ValueError(f"address {key!r} is claimed by {addresses[key]} and {target}")
        addresses[key] = target

    for a in algorithms.values():
        add(a.id, (a.id, None))
        add(a.op, (a.id, None))
        for alias in a.aliases:
            add(alias, (a.id, None))
        for v in a.variants:
            add(f"{a.id}#{v.id}", (a.id, v.id))
            add(v.op, (a.id, v.id))
    return addresses


def validate(index: Index) -> list[str]:
    problems = []
    for t in index.tasks.values():
        if t.parent and t.parent not in index.tasks:
            problems.append(f"task {t.id}: unknown parent {t.parent}")
    for a in index.algorithms.values():
        if a.task not in index.tasks:
            problems.append(f"{a.id}: unknown task {a.task}")
        anchors = {m.group(3) for m in VARIANT_HEADING.finditer(a.body)}
        for v in a.variants:
            if v.id not in anchors:
                problems.append(f"{a.id}: variant {v.id} has no '{{#{v.id}}}' section")
        for vid in anchors - {v.id for v in a.variants}:
            problems.append(f"{a.id}: section {{#{vid}}} is not a declared variant")
        for r in a.related:
            if r["algorithm"] not in index.algorithms:
                problems.append(f"{a.id}: related to unknown {r['algorithm']}")
        for s in a.steps:
            if s.task not in index.tasks:
                problems.append(f"{a.id}: step {s.role} has unknown task {s.task}")
            if s.default and s.default not in index.algorithms:
                problems.append(f"{a.id}: step {s.role} defaults to unknown {s.default}")
        namespace = index.tasks[a.task].namespace if a.task in index.tasks else None
        if namespace and not a.op.startswith(namespace + "."):
            problems.append(f"{a.id}: op {a.op} is outside namespace {namespace}")
    for e in index.evidence:
        try:
            index.resolve(e["algorithm"])
        except KeyError:
            problems.append(f"evidence: unknown algorithm {e['algorithm']}")
        if e.get("relation") not in ("same", "differs", "fixes", "not-compared"):
            problems.append(f"evidence {e.get('subject')}: bad relation {e.get('relation')}")
        if e.get("kind") not in ("test", "observed", "manual"):
            problems.append(f"evidence {e.get('subject')}: bad kind {e.get('kind')}")
        if e.get("kind") == "manual" and not (e.get("by") and e.get("checked")):
            problems.append(f"evidence {e.get('subject')}: manual evidence needs 'by' and 'checked'")
    return problems
