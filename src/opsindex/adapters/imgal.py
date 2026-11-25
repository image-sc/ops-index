"""imgal: public functions of the Rust crate, with the DOIs their docs cite."""

import re

from . import dois, github_tree

FN = re.compile(r"((?:^[ \t]*///.*\n)+)(?:^[ \t]*#\[.*\]\n)*^pub fn (\w+)", re.MULTILINE)


def harvest(toolkit):
    ref = toolkit.hints["ref"]
    files = github_tree("imgal-sc/imgal", ref)
    symbols = []
    prefix = "crates/imgal/src/"
    for path, data in sorted(files.items()):
        if not (path.startswith(prefix) and path.endswith(".rs")):
            continue
        module = path[len(prefix) :].split("/")[0].removesuffix(".rs")
        text = data.decode(errors="replace")
        for m in FN.finditer(text):
            line = text[: m.start(2)].count("\n") + 1
            name = m.group(2)
            symbols.append(
                {
                    "id": f"imgal::{module}::{name}",
                    "name": f"{module}::{name}",
                    "kind": "function",
                    "module": f"imgal::{module}",
                    "url": f"https://github.com/imgal-sc/imgal/blob/{ref}/{path}#L{line}",
                    "dois": dois(m.group(1)),
                }
            )
    return ref, f"https://github.com/imgal-sc/imgal/tree/{ref}", symbols
