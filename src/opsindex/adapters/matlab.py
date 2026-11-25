"""MATLAB Image Processing Toolbox: MathWorks' published function list.

referencelist_function_cat.xml lists every function with its category. For
functions in scope, the function's page is fetched for the citations in its
References section. Only facts are kept: names, links, categories and
citations. No documentation text is stored, since MathWorks does not allow
its documentation to be republished.

MathWorks refuses requests from clients it does not recognize, so pages are
fetched with curl, at most one per second.
"""

import html
import re
import xml.etree.ElementTree as ET

from ..match import glob
from . import dois, fetch

BASE = "https://www.mathworks.com/help/images/"
NS = "{https://www.mathworks.com/help/ref/data}"


def _walk(node, path, out):
    title = node.find(f"{NS}title")
    here = path + ([title.text] if title is not None and title.text else [])
    for child in node:
        if child.tag == f"{NS}ref":
            out.append((child, here))
        elif child.tag in (f"{NS}cat", f"{NS}sub"):
            _walk(child, here, out)


def _citations(page: str) -> list[str]:
    m = re.search(
        r'id="(?:references|bibliography)[^"]*".*?</h\d>(.*?)(?:<h\d|<div class="ref_sect")',
        page,
        re.DOTALL | re.IGNORECASE,
    )
    if not m:
        return []
    items = re.findall(r"<p[^>]*>(.*?)</p>", m.group(1), re.DOTALL)
    text = [html.unescape(re.sub(r"<[^>]+>|\s+", " ", i)).strip() for i in items]
    return [t for t in text if len(t) > 20]


def harvest(toolkit):
    xml = fetch(BASE + "referencelist_function_cat.xml", client="curl")
    root = ET.fromstring(xml)
    found = []
    _walk(root, [], found)
    scope = toolkit.hints.get("scope", [])
    symbols = {}
    for ref, path in found:
        name = ref.get("name")
        if name in symbols:
            continue
        url = BASE + ref.get("target")
        symbol = {
            "id": name,
            "name": name,
            "kind": "function",
            "module": " › ".join(path[1:]) or path[0],
            "url": url.replace("/images/../", "/"),
        }
        if any(glob(p, name) for p in scope):
            page = fetch(symbol["url"], client="curl").decode(errors="replace")
            symbol["cites"] = _citations(page)
            symbol["dois"] = dois(" ".join(symbol["cites"]))
        symbols[name] = symbol
    release = re.search(rb"/help/releases/(R\d{4}[ab])/", fetch(BASE + "ref/graythresh.html", client="curl"))
    version = release.group(1).decode() if release else "current"
    return version, BASE + "referencelist_function_cat.xml", list(symbols.values())
