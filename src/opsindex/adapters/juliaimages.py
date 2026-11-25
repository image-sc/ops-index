"""JuliaImages: algorithm types and functions declared in each package's source.

JuliaImages chooses an algorithm by passing a value of its type, as in
binarize(img, Otsu()), so the algorithm types are the symbols. A DOI in a
file that declares one algorithm type is credited to that type.
"""

import re

from . import dois, github_tree

STRUCT = re.compile(r"^\s*(?:@\w+(?:\.@\w+)?\s+)?(?:mutable\s+)?struct\s+(\w+)", re.MULTILINE)


def _structs(text: str) -> list[tuple[str, str]]:
    """(name, supertype) of each struct, allowing type parameters over many lines."""
    found = []
    for m in STRUCT.finditer(text):
        depth, i = 0, m.end()
        while i < len(text):
            c = text[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif depth == 0 and (c == "\n" or text.startswith("<:", i)):
                break
            i += 1
        sup = re.match(r"<:\s*([\w.]+)", text[i:])
        if sup:
            found.append((m.group(1), sup.group(1)))
    return found


FUNCTION = re.compile(r"^function\s+(\w+)\s*\(|^(\w+)\s*\([^)]*\)\s*=", re.MULTILINE)


def harvest(toolkit):
    symbols = {}
    refs = []
    for package in toolkit.hints["packages"]:
        repo, ref = package["repo"], package["ref"]
        name = repo.split("/")[1].removesuffix(".jl")
        refs.append(f"{name}@{ref}")
        files = github_tree(repo, ref)
        for path, data in files.items():
            if not (path.startswith("src/") and path.endswith(".jl")):
                continue
            text = data.decode(errors="replace")
            url = f"https://github.com/{repo}/blob/{ref}/{path}"
            structs = [(n, sup) for n, sup in _structs(text) if re.fullmatch(r"Abstract\w*Algorithm", sup)]
            for struct, sup in structs:
                sid = f"{name}.{struct}"
                symbols[sid] = {
                    "id": sid,
                    "name": f"{struct}()",
                    "kind": "type",
                    "module": f"{name} ({sup})",
                    "url": url,
                    "dois": dois(text) if len(structs) == 1 else [],
                }
            for m in FUNCTION.finditer(text):
                fname = m.group(1) or m.group(2)
                if fname.startswith("_"):
                    continue
                sid = f"{name}.{fname}()"
                symbols.setdefault(
                    sid,
                    {"id": sid, "name": f"{fname}(…)", "kind": "function", "module": name, "url": url},
                )
    # ImageBinarization's binarize accepts any of HistogramThresholding's
    # algorithms, which makes each of them a mask contract as well.
    binarize = symbols.get("ImageBinarization.binarize()")
    for s in list(symbols.values()):
        if binarize and s["kind"] == "type" and s["id"].startswith("HistogramThresholding."):
            algo = s["id"].split(".", 1)[1]
            sid = f"ImageBinarization.binarize[{algo}]"
            symbols[sid] = {
                "id": sid,
                "name": f"binarize(img, {algo}())",
                "kind": "flag",
                "module": "ImageBinarization",
                "url": binarize["url"],
                "binding": {"algorithm": f"{algo}()"},
                "dois": s["dois"],
            }
    return ", ".join(refs), "package sources on GitHub", list(symbols.values())
