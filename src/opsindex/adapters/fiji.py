"""Fiji plugins: commands from each plugin's plugins.config.

A plugin that chooses among methods by name, as Auto Threshold does, is
expanded into one flag symbol per method, read from the plugin's source.
"""

import re

from . import github_tree


def harvest(toolkit):
    symbols = []
    refs = []
    for plugin in toolkit.hints["plugins"]:
        repo, ref = plugin["repo"], plugin["ref"]
        refs.append(f"{repo}@{ref}")
        files = github_tree(repo, ref)
        base = f"https://github.com/{repo}/blob/{ref}/"
        config = next(p for p in files if p.endswith("plugins.config"))
        for line in files[config].decode().splitlines():
            m = re.match(r'\s*([^#][^,]*),\s*"([^"]+)",\s*([\w.$]+)', line)
            if not m:
                continue
            menu, label, cls = m.groups()
            path = next((p for p in files if p.endswith(cls.replace(".", "/") + ".java")), config)
            symbols.append(
                {
                    "id": label,
                    "name": f"{menu.strip()} › {label}",
                    "kind": "command",
                    "module": repo,
                    "url": base + path,
                }
            )
            text = files[path].decode(errors="replace") if path.endswith(".java") else ""
            m = re.search(r"String\s*\[\]\s*methods\s*=\s*\{([^}]*)\}", text)
            for method in re.findall(r'"([^"]+)"', m.group(1)) if m else []:
                if method.lower().startswith("try all"):
                    continue
                symbols.append(
                    {
                        "id": f"{label}[{method}]",
                        "name": f"{label} (method={method})",
                        "kind": "flag",
                        "module": repo,
                        "url": base + path,
                        "binding": {"method": method},
                    }
                )
    return ", ".join(refs), "plugin sources on GitHub", symbols
