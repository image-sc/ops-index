"""Join harvested symbols to algorithms, using a toolkit's hints.

Matching tries, in order: overrides, exclusions, rules, DOIs, then names.
Only symbols inside the toolkit's declared scope are considered at all; a
symbol in scope that nothing maps is reported as unmapped, and that list is
the queue of work for contributors.
"""

from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field

from .adapters import load_harvest, tokens
from .model import Index, Toolkit


@dataclass
class Implementation:
    toolkit: str
    symbol: str
    name: str
    algorithm: str
    variant: str | None
    contract: str | None
    url: str | None
    matched_by: str
    binding: dict = field(default_factory=dict)
    bound: dict = field(default_factory=dict)  # Arguments fixed by an override, beyond the symbol's own.
    notes: str = ""
    example: str = ""
    steps: dict = field(default_factory=dict)

    @property
    def key(self) -> str:
        """The address evidence uses: toolkit:symbol, plus any arguments an override fixed."""
        suffix = ""
        if self.bound:
            suffix = "[" + ",".join(f"{k}={v}" for k, v in self.bound.items()) + "]"
        return f"{self.toolkit}:{self.symbol}{suffix}"

    @property
    def address(self) -> str:
        return self.algorithm + (f"#{self.variant}" if self.variant else "")


@dataclass
class Unmapped:
    symbol: str
    name: str
    url: str | None
    why: str
    candidates: list[str] = field(default_factory=list)


@dataclass
class Result:
    toolkit: Toolkit
    version: str | None
    harvested: str | None
    implementations: list[Implementation]
    unmapped: list[Unmapped]
    excluded: list[tuple[str, str]]
    total: int
    in_scope: int


def glob(pattern: str, symbol_id: str) -> bool:
    """Match a hint pattern: * and ? as wildcards, brackets literal; "re:" for a regex.

    Brackets are literal because symbol IDs use them for flags, as in
    threshold[THRESH_OTSU].
    """
    if pattern.startswith("re:"):
        return re.fullmatch(pattern[3:], symbol_id) is not None
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern)
    return re.fullmatch(regex, symbol_id) is not None


def _in_scope(symbol_id: str, scope: list[str]) -> bool:
    return any(glob(pattern, symbol_id) for pattern in scope)


def _words(symbol: dict, boilerplate: set[str]) -> list[str]:
    """The words of a symbol's name that say something, minus the toolkit's boilerplate."""
    words = tokens(symbol["name"])
    for v in (symbol.get("binding") or {}).values():
        words += tokens(str(v))
    return [w for w in dict.fromkeys(words) if w not in boilerplate]


def _explained(words: list[str], terms: set[str]) -> set[str]:
    """The words that the terms account for, singly or as adjacent pairs."""
    covered = {w for w in words if w in terms}
    for a, b in itertools.pairwise(words):
        if a + b in terms:
            covered |= {a, b}
    return covered


def name_candidates(index: Index, symbol: dict, boilerplate: set[str]) -> list[tuple[str, str | None]]:
    """Algorithms whose match terms account for every meaningful word of the name.

    Requiring every word stops AdditiveGaussianNoiseImageFilter from passing
    for a Gaussian blur: "additive" and "noise" are left over.
    """
    words = _words(symbol, boilerplate)
    if not words:
        return []
    found = []
    for a in index.algorithms.values():
        base = _explained(words, set(a.match))
        for v in a.variants:
            extra = _explained(words, set(v.match))
            if extra and base | extra == set(words):
                found.append((a.id, v.id))
                break
        else:
            if base == set(words):
                found.append((a.id, None))
    return found


def loose_candidates(index: Index, symbol: dict) -> list[str]:
    """Algorithms sharing any word with the name: suggestions only, never a match."""
    words = set(_words(symbol, set()))
    return [a.id for a in index.algorithms.values() if words & set(a.match)]


def _plain(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def _titles(algorithm) -> dict[str, str | None]:
    """The quoted title of each reference, normalized, mapped to its variant."""
    out = {}
    for r, vid in algorithm.defining():
        m = re.search(r'"([^"]{12,})"', r.cite)
        if m:
            out[_plain(m.group(1))] = vid
    return out


def doi_candidates(index: Index, symbol: dict) -> list[tuple[str, str | None]]:
    """Algorithms whose references the symbol cites, by DOI or by exact title."""
    cited = set(symbol.get("dois") or [])
    cites = " | ".join(_plain(c) for c in symbol.get("cites") or [])
    found = []
    for a in index.algorithms.values():
        hits = {vid for doi, vid in a.dois().items() if doi in cited}
        hits |= {vid for title, vid in _titles(a).items() if cites and title in cites}
        if hits:
            variant = next((v for v in hits if v), None)
            found.append((a.id, variant))
    return found


def _contract(index: Index, toolkit: Toolkit, algorithm: str, given: str | None) -> str | None:
    if given:
        return given
    task = index.tasks[index.algorithms[algorithm].task]
    default = (toolkit.hints.get("contracts") or {}).get(task.id)
    if default:
        return default
    return task.contracts[0].id if len(task.contracts) == 1 else None


def match(index: Index, toolkit: Toolkit) -> Result:
    data = load_harvest(toolkit.id) or {"symbols": []}
    symbols = {s["id"]: s for s in data["symbols"]}
    hints = toolkit.hints
    scope = hints.get("scope", [])
    overrides = hints.get("overrides", [])
    rules = hints.get("rules", [])
    exclude = hints.get("exclude", [])
    boilerplate = set(hints.get("boilerplate", []))

    impls: list[Implementation] = []
    unmapped: list[Unmapped] = []
    excluded: list[tuple[str, str]] = []

    def make(symbol: dict, address: str, how: str, spec: dict) -> Implementation:
        algorithm, variant = index.resolve(address)
        return Implementation(
            toolkit=toolkit.id,
            symbol=symbol["id"],
            name=spec.get("name") or symbol["name"],
            algorithm=algorithm,
            variant=variant,
            contract=_contract(index, toolkit, algorithm, spec.get("contract")),
            url=spec.get("url") or symbol.get("url"),
            matched_by=how,
            binding={**(symbol.get("binding") or {}), **(spec.get("binding") or {})},
            bound=dict(spec.get("binding") or {}),
            notes=(spec.get("notes") or "").strip(),
            example=(spec.get("example") or "").strip(),
            steps=dict(spec.get("steps") or {}),
        )

    def automatic(symbol: dict) -> tuple[str, str, dict] | Unmapped:
        """Map a symbol by rule, citation or name; or say why it cannot be."""
        sid = symbol["id"]
        # A rule whose pattern fits but whose algorithm is unknown still says
        # what contract the symbol meets; citations or names may find the rest.
        inherited = {}
        for rule in rules:
            m = re.fullmatch(rule["pattern"], sid)
            if m:
                address = rule["algorithm"].format(**m.groupdict())
                try:
                    index.resolve(address)
                except KeyError:
                    inherited = inherited or {k: v for k, v in rule.items() if k == "contract"}
                    continue
                return address, "rule", rule
        by_doi = doi_candidates(index, symbol)
        by_name = name_candidates(index, symbol, boilerplate)
        if len(by_doi) > 1 and by_name:
            # Shared citations (Canny's paper also defines hysteresis): let the name decide.
            by_doi = [c for c in by_doi if c[0] in {a for a, _ in by_name}]
        if len(by_doi) == 1:
            algorithm, variant = by_doi[0]
            variant = variant or next((v for a, v in by_name if a == algorithm and v), None)
            return algorithm + (f"#{variant}" if variant else ""), "citation", inherited
        if len(by_name) == 1 and not by_doi:
            algorithm, variant = by_name[0]
            return algorithm + (f"#{variant}" if variant else ""), "name", inherited
        candidates = sorted({a + (f"#{v}" if v else "") for a, v in by_doi + by_name})
        if candidates:
            return Unmapped(sid, symbol["name"], symbol.get("url"), "ambiguous", candidates)
        loose = loose_candidates(index, symbol)
        why = "partly matches" if loose else "no algorithm page matches"
        return Unmapped(sid, symbol["name"], symbol.get("url"), why, loose)

    # Overrides may name symbols outside the scope, or several bindings of one.
    # An override without an algorithm only annotates the automatic match.
    overridden = set()
    for spec in overrides:
        symbol = symbols.get(spec["symbol"])
        if symbol is None:
            unmapped.append(Unmapped(spec["symbol"], spec["symbol"], None, "override names a symbol the harvest lacks"))
            continue
        overridden.add(symbol["id"])
        if spec.get("algorithm"):
            impls.append(make(symbol, spec["algorithm"], "override", spec))
            continue
        auto = automatic(symbol)
        if isinstance(auto, Unmapped):
            auto.why += " (and its override gives no algorithm)"
            unmapped.append(auto)
        else:
            address, how, rule = auto
            impls.append(make(symbol, address, how, {**rule, **spec}))

    in_scope = [s for s in symbols.values() if _in_scope(s["id"], scope)]
    for symbol in in_scope:
        sid = symbol["id"]
        if sid in overridden:
            continue
        reason = next((e["reason"] for e in exclude if glob(e["symbol"], sid)), None)
        if reason:
            excluded.append((sid, reason))
            continue

        auto = automatic(symbol)
        if isinstance(auto, Unmapped):
            unmapped.append(auto)
        else:
            address, how, rule = auto
            impls.append(make(symbol, address, how, rule))

    return Result(
        toolkit=toolkit,
        version=data.get("version"),
        harvested=data.get("harvested"),
        implementations=impls,
        unmapped=unmapped,
        excluded=excluded,
        total=len(symbols),
        in_scope=len(in_scope),
    )


def match_all(index: Index) -> dict[str, Result]:
    return {tid: match(index, tk) for tid, tk in index.toolkits.items()}
