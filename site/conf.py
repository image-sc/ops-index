"""Sphinx configuration for ops.image.sc. Copied into build/src by `opsindex build`."""

project = "ops.image.sc"
html_title = "ops.image.sc"
extensions = ["myst_parser"]
myst_enable_extensions = ["dollarmath", "colon_fence"]
myst_heading_anchors = 3
html_theme = "furo"
exclude_patterns = ["_build"]
# Note: Variant anchors are raw HTML, and myst cannot check links to them.
suppress_warnings = ["myst.xref_missing"]
