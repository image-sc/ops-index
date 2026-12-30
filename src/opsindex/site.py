"""Generate the site: Markdown pages from the index, then HTML with Sphinx."""

from __future__ import annotations

import shutil
import subprocess
import sys
from collections import defaultdict

from . import model
from .check import runs_examples
from .match import Implementation, Result, match_all

SRC = model.ROOT / "build" / "src"
HTML = model.ROOT / "build" / "html"
CONF = model.ROOT / "site" / "conf.py"

RELATION = {"same": "✅ same", "differs": "⚠️ differs", "fixes": "🔧 fixes", "not-compared": "— not compared"}
PARADIGM = {
    "function": "one function per algorithm",
    "flag": "one function, algorithm chosen by a flag",
    "dispatch": "algorithm as a value, chosen by multiple dispatch",
    "pipeline": "filter objects in a pipeline",
    "matcher": "called by name; a matcher picks the implementation",
    "registry": "explicit implementation registry",
    "command": "menu commands and macros",
}


def _cell(text) -> str:
    return str(text if text is not None else "").replace("|", "\\|").replace("\n", " ")


def _table(header: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(_cell(c) for c in row) + " |" for row in rows]
    return "\n".join(out) + "\n"


def _ref(r: model.Reference) -> str:
    return r.cite + (f" [doi:{r.doi}](https://doi.org/{r.doi})" if r.doi else "")


def _algo_link(index: model.Index, address: str, prefix: str = "../algorithms/") -> str:
    aid, vid = index.resolve(address)
    a = index.algorithms[aid]
    title = a.variant(vid).title if vid else a.title
    return f"[{title}]({prefix}{aid}.md{'#' + vid if vid else ''})"


def _call(i: Implementation) -> str:
    return f"[`{i.name}`]({i.url})" if i.url else f"`{i.name}`"


def _variant_sections(a: model.Algorithm) -> str:
    """Give each "## Title {#id}" heading an anchor that matches its address."""

    def heading(m):
        level, title, vid = m.groups()
        op = a.variant(vid).op
        return f'<a id="{vid}"></a>\n\n({a.id}-{vid})=\n{level} {title}\n\n*Address* `{a.id}#{vid}` · *op name* `{op}`'

    return model.VARIANT_HEADING.sub(heading, a.body)


def _evidence_rows(index, records, keys_to_impl):
    rows = []
    for e in records:

        def label(key):
            impl = keys_to_impl.get(key)
            tk = key.split(":", 1)[0]
            name = index.toolkits[tk].name if tk in index.toolkits else tk
            return f"{name}: {_call(impl) if impl else '`' + key.split(':', 1)[1] + '`'}"

        detail = []
        if "value" in e:
            detail.append(f"{e['value']}" + (f" vs {e['reference_value']}" if "reference_value" in e else ""))
        if e.get("pixels_differing"):
            detail.append(f"{100 * e['pixels_differing']:.2f}% of pixels differ")
        if e.get("value_with_border") is not None:
            detail.append(f"{e['value_with_border']} with borders")
        if e.get("notes"):
            detail.append(e["notes"])
        source = f"[test]({e['source']})" if e.get("source") else e["kind"]
        rows.append(
            [
                label(e["subject"]),
                label(e["reference"]),
                RELATION[e["relation"]],
                e.get("metric", "") + (f" ({e['image']})" if e.get("image") else ""),
                "; ".join(detail),
                source,
                e.get("checked", ""),
            ]
        )
    return rows


def algorithm_page(index: model.Index, a: model.Algorithm, impls: list[Implementation], keys_to_impl) -> str:
    task = index.tasks[a.task]
    lines = [f"# {a.title}\n"]
    meta = [f"**Task** [{task.title}](../tasks/{task.id}.md)", f"**Op name** `{a.op}`"]
    if a.aliases:
        meta.append("**Also known as** " + ", ".join(f"`{x}`" for x in a.aliases))
    lines.append(" · ".join(meta) + "\n")
    lines.append(_variant_sections(a))

    if a.steps:
        lines.append("## Steps\n")
        lines.append(
            "Each step is a task of its own, and any of its algorithms can fill it. "
            "The table gives the usual choice; each implementation's own choice is in its notes.\n"
        )
        rows = [
            [
                s.role,
                f"[{index.tasks[s.task].title}](../tasks/{s.task}.md)",
                _algo_link(index, s.default) if s.default else "",
            ]
            for s in a.steps
        ]
        lines.append(_table(["Role", "Task", "Usual algorithm"], rows))

    lines.append("## Implementations\n")
    if impls:
        contracts = {c.id: c.shape for c in task.contracts}
        rows = []
        for i in sorted(impls, key=lambda i: (index.toolkits[i.toolkit].name.lower(), i.variant or "", i.name)):
            tk = index.toolkits[i.toolkit]
            variant = a.variant(i.variant).title if i.variant else ""
            notes = i.notes
            if i.steps:
                notes += (" " if notes else "") + "Steps: " + ", ".join(f"{k}: {v}" for k, v in i.steps.items()) + "."
            rows.append(
                [
                    f"[{tk.name}](../toolkits/{tk.id}.md)" + ("" if tk.open_source else " 🔒"),
                    _call(i),
                    variant,
                    f"{i.contract}" + (f" ({contracts[i.contract]})" if i.contract in contracts else ""),
                    notes,
                ]
            )
        lines.append(_table(["Toolkit", "Call", "Variant", "Contract", "Notes"], rows))
        lines.append("🔒 closed source.\n")
    missing = sorted(tk.name for tk in index.toolkits.values() if tk.id not in {i.toolkit for i in impls})
    if missing:
        lines.append(f"Not found in: {', '.join(missing)}.\n")

    records = [e for e in index.evidence if index.resolve(e["algorithm"])[0] == a.id]
    if records:
        lines.append("## Evidence\n")
        lines.append(
            "Every claim about behavior cites where it comes from: a test in the toolkit's own "
            "repository, a run of this index's comparison runner (*observed*), or a person (*manual*).\n"
        )
        for kind, title in [
            ("test", "From tests"),
            ("observed", "Observed on reference images"),
            ("manual", "Entered by hand"),
        ]:
            group = [e for e in records if e["kind"] == kind]
            if group:
                lines.append(f"### {title}\n")
                lines.append(
                    _table(
                        ["Implementation", "Compared with", "Result", "Metric", "Values", "Source", "Checked"],
                        _evidence_rows(index, group, keys_to_impl),
                    )
                )

    examples = [i for i in impls if i.example]
    if examples:
        lines.append("## Examples\n")
        for i in examples:
            tk = index.toolkits[i.toolkit]
            lang = {"Python": "python", "MATLAB": "matlab"}.get(tk.language.split()[0], "")
            if "#@" in i.example:
                lang = "text"  # Note: script parameters (#@) are not valid Groovy, so do not highlight.
            elif "macro" in i.example.splitlines()[0]:
                lang = "javascript"
            ran = "" if runs_examples(tk) else " · *not run by CI*"
            lines.append(f"**{tk.name}** · {_call(i)}{ran}\n\n```{lang}\n{i.example}\n```\n")

    if a.related:
        lines.append("## Related\n")
        for r in a.related:
            lines.append(f"- {_algo_link(index, r['algorithm'], '')} ({r['relation']})")
        lines.append("")

    lines.append("## References\n")
    for r in a.references:
        lines.append(f"- {_ref(r)}" + (f" *({r.role})*" if r.role else ""))
    for v in a.variants:
        for r in v.references:
            lines.append(f"- {_ref(r)} *({v.title}{', ' + r.role if r.role else ''})*")
    lines.append(
        f"\n```{{admonition}} Edit this page\nThe text above is `index/algorithms/{a.id}.md`; "
        "implementations come from each toolkit's harvest and hints.\n```\n"
    )
    return "\n".join(lines)


def task_page(index: model.Index, t: model.Task) -> str:
    lines = [f"# {t.title}\n", t.summary + "\n", f"**Op-name namespace** `{t.namespace}`\n"]
    if t.parent:
        p = index.tasks[t.parent]
        lines.append(f"Part of [{p.title}]({p.id}.md).\n")
    if t.contracts:
        lines.append("## Contracts\n")
        lines.append(_table(["Contract", "Shape"], [[f"`{c.id}`", c.shape] for c in t.contracts]))
    subs = index.subtasks(t.id)
    if subs:
        lines.append("## Subtasks\n")
        lines += [f"- [{s.title}]({s.id}.md): {s.summary}" for s in subs] + [""]
    algos = index.task_algorithms(t.id)
    if algos:
        lines.append("## Algorithms\n")
        lines += [f"- [{a.title}](../algorithms/{a.id}.md) `{a.op}`" for a in algos] + [""]
    users = [a for a in index.algorithms.values() for s in a.steps if s.task == t.id]
    if users:
        lines.append("## Used as a step by\n")
        lines += [f"- [{a.title}](../algorithms/{a.id}.md)" for a in users] + [""]
    return "\n".join(lines)


def toolkit_page(index: model.Index, r: Result) -> str:
    tk = r.toolkit
    lines = [f"# {tk.name}\n"]
    facts = [
        ["Language", tk.language],
        ["License", tk.license + ("" if tk.open_source else " (closed source)")],
        ["Website", f"<{tk.url}>"],
        ["Source", f"<{tk.source}>" if tk.source else "not public"],
        ["How algorithms are called", "; ".join(PARADIGM.get(p, p) for p in tk.paradigm)],
        ["Harvested", f"{r.version or 'not yet'}" + (f", on {r.harvested}" if r.harvested else "")],
        ["Adapter", f"`opsindex.adapters.{tk.adapter}`" if tk.adapter else "none"],
    ]
    lines.append(_table(["", ""], facts))
    if tk.notes:
        lines.append(tk.notes.strip() + "\n")
    lines.append(
        f"Of {r.total} symbols harvested, {r.in_scope} are in the scope this index covers so far: "
        f"{len(r.implementations)} implementations are mapped, {len(r.unmapped)} symbols wait in the queue, "
        f"and {len(r.excluded)} are excluded.\n"
    )
    if r.implementations:
        lines.append("## Implementations\n")
        rows = [
            [_call(i), _algo_link(index, i.address), i.contract or "", i.matched_by]
            for i in sorted(r.implementations, key=lambda i: (i.algorithm, i.variant or "", i.name))
        ]
        lines.append(_table(["Call", "Algorithm", "Contract", "Mapped by"], rows))
        lines.append(
            "*Mapped by*: **override** and **rule** are this toolkit's hints; **citation** means the "
            "symbol's documentation cites a paper that defines the algorithm; **name** means the "
            "algorithm's terms account for every word of the symbol's name.\n"
        )
    if r.unmapped:
        lines.append("## Queue\n")
        lines.append(
            "Symbols in scope that nothing maps yet. Most need an algorithm page; "
            "`opsindex suggest " + tk.id + "` drafts hints for them.\n"
        )
        rows = [
            [f"[`{u.name}`]({u.url})" if u.url else f"`{u.name}`", u.why, ", ".join(u.candidates)] for u in r.unmapped
        ]
        lines.append(_table(["Symbol", "Why", "Candidates"], rows))
    if r.excluded:
        lines.append("## Excluded\n")
        lines.append(_table(["Symbol", "Reason"], [[f"`{s}`", why] for s, why in r.excluded]))
    return "\n".join(lines)


def coverage_page(index: model.Index, results: dict[str, Result]) -> str:
    toolkits = sorted(index.toolkits.values(), key=lambda t: t.name.lower())
    found = defaultdict(set)
    for r in results.values():
        for i in r.implementations:
            found[(i.address, i.toolkit)].add(i.contract or "?")
    rows = []
    for a in index.algorithms.values():
        for address, title in [(a.id, a.title)] + [(f"{a.id}#{v.id}", f"↳ {v.title}") for v in a.variants]:
            link = f"[{title}](algorithms/{a.id}.md{'#' + address.split('#')[1] if '#' in address else ''})"
            rows.append([link] + ["●" if found[(address, t.id)] else "" for t in toolkits])
    lines = ["# Coverage\n", "Which toolkits implement which algorithms, among those indexed so far.\n"]
    lines.append(_table(["Algorithm"] + [f"[{t.name}](toolkits/{t.id}.md)" for t in toolkits], rows))
    return "\n".join(lines)


def names_page(index: model.Index) -> str:
    rows = []
    for a in index.algorithms.values():
        rows.append([f"`{a.op}`", _algo_link(index, a.id, "algorithms/"), ", ".join(f"`{x}`" for x in a.aliases)])
        for v in a.variants:
            rows.append([f"`{v.op}`", _algo_link(index, f"{a.id}#{v.id}", "algorithms/"), f"`{a.id}#{v.id}`"])
    lines = [
        "# Op names\n",
        (
            "The index's own vocabulary. An op name means *any implementation of this algorithm*; each "
            "toolkit's names map onto these, and none is asked to rename anything. Other names, listed as "
            "aliases, redirect to the page, as on Wikipedia.\n"
        ),
    ]
    lines.append(_table(["Op name", "Algorithm", "Aliases and addresses"], sorted(rows)))
    return "\n".join(lines)


def redirect_page(index: model.Index, alias: str, target: str) -> str:
    return (
        f"---\norphan: true\n---\n\n# {alias}\n\n"
        f'<meta http-equiv="refresh" content="0; url={target}.html">\n\n'
        f"`{alias}` is another name for {_algo_link(index, target, '')}.\n"
    )


def home_page(index: model.Index, results: dict[str, Result]) -> str:
    n_impl = sum(len(r.implementations) for r in results.values())
    lines = [
        "# ops.image.sc\n",
        (
            "```{warning}\n"
            "**Experimental prototype.** This is an early, incomplete draft. It has gaps and may have "
            "mistakes, and anything here can change without notice. Please do not rely on it as a "
            "reference yet.\n"
            "```\n"
        ),
        (
            "An experiment toward a shared, toolkit-neutral index of image-processing algorithms. Each "
            "algorithm has one page: what it does, the papers that define it, and the implementations "
            "mapped so far, with any evidence gathered about how they behave.\n"
        ),
        (
            f"This draft covers {len(index.algorithms)} algorithms and {n_impl} implementations in "
            f"{len(index.toolkits)} toolkits.\n"
        ),
        "## Tasks and algorithms\n",
    ]

    def tree(parent, depth):
        for t in index.subtasks(parent):
            lines.append("  " * depth + f"- [{t.title}](tasks/{t.id}.md)")
            for a in index.task_algorithms(t.id):
                lines.append("  " * (depth + 1) + f"- [{a.title}](algorithms/{a.id}.md)")
            tree(t.id, depth + 1)

    tree(None, 0)
    lines += ["", "## Toolkits\n"]
    lines += [
        f"- [{t.name}](toolkits/{t.id}.md) ({t.language})"
        for t in sorted(index.toolkits.values(), key=lambda t: t.name.lower())
    ]
    lines += [
        "",
        "```{toctree}",
        ":hidden:",
        ":maxdepth: 1",
        ":caption: Index",
        "",
        "coverage",
        "names",
        "design",
        "```",
        "",
        "```{toctree}",
        ":hidden:",
        ":glob:",
        ":caption: Tasks",
        "",
        "tasks/*",
        "```",
        "",
        "```{toctree}",
        ":hidden:",
        ":glob:",
        ":caption: Algorithms",
        "",
        "algorithms/*",
        "```",
        "",
        "```{toctree}",
        ":hidden:",
        ":glob:",
        ":caption: Toolkits",
        "",
        "toolkits/*",
        "```",
        "",
    ]
    return "\n".join(lines)


def build(html: bool = True) -> int:
    index = model.load()
    results = match_all(index)
    by_algo = defaultdict(list)
    keys_to_impl = {}
    for r in results.values():
        for i in r.implementations:
            by_algo[i.algorithm].append(i)
            keys_to_impl[i.key] = i

    if SRC.exists():
        shutil.rmtree(SRC)
    for sub in ("algorithms", "tasks", "toolkits"):
        (SRC / sub).mkdir(parents=True)
    shutil.copy(CONF, SRC / "conf.py")
    (SRC / "index.md").write_text(home_page(index, results))
    (SRC / "coverage.md").write_text(coverage_page(index, results))
    (SRC / "names.md").write_text(names_page(index))
    (SRC / "design.md").write_text((model.ROOT / "docs" / "design" / "0001-algorithm-index.md").read_text())
    for a in index.algorithms.values():
        (SRC / "algorithms" / f"{a.id}.md").write_text(algorithm_page(index, a, by_algo[a.id], keys_to_impl))
        for alias in a.aliases:
            (SRC / "algorithms" / f"{alias}.md").write_text(redirect_page(index, alias, a.id))
    for t in index.tasks.values():
        (SRC / "tasks" / f"{t.id}.md").write_text(task_page(index, t))
    for r in results.values():
        (SRC / "toolkits" / f"{r.toolkit.id}.md").write_text(toolkit_page(index, r))
    print(f"wrote Markdown to {SRC.relative_to(model.ROOT)}")
    if not html:
        return 0
    cmd = [sys.executable, "-m", "sphinx", "-q", "-b", "html", str(SRC), str(HTML)]
    done = subprocess.run(cmd, check=False)
    if done.returncode == 0:
        print(f"wrote HTML to {HTML.relative_to(model.ROOT)}")
    return done.returncode
