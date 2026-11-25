"""Command-line entry point: opsindex <command>."""

from __future__ import annotations

import argparse
import sys

from . import model


def _harvest(args) -> int:
    from .adapters import harvest

    index = model.load()
    ids = args.toolkits or list(index.toolkits)
    failed = 0
    for tid in ids:
        toolkit = index.toolkits[tid]
        try:
            out = harvest(toolkit, source=args.source)
            print(f"{tid}: wrote {out.relative_to(model.ROOT)}")
        except Exception as e:  # noqa: BLE001 -- Note: one broken toolkit should not stop the rest.
            failed += 1
            print(f"{tid}: FAILED: {type(e).__name__}: {e}", file=sys.stderr)
    return 1 if failed else 0


def _status(args) -> int:
    from .match import match

    index = model.load()
    for tid in args.toolkits or list(index.toolkits):
        r = match(index, index.toolkits[tid])
        print(
            f"{tid} ({r.version}): {r.total} symbols, {r.in_scope} in scope, "
            f"{len(r.implementations)} mapped, {len(r.unmapped)} unmapped, {len(r.excluded)} excluded"
        )
        if args.verbose:
            for i in r.implementations:
                print(f"  {i.key:60} -> {i.address:28} {i.contract or '?':22} [{i.matched_by}]")
            for u in r.unmapped:
                print(f"  ? {u.symbol:58} {u.why} {u.candidates or ''}")
    return 0


def _suggest(args) -> int:
    """Print draft overrides for a toolkit's unmapped queue."""
    from .match import match

    index = model.load()
    r = match(index, index.toolkits[args.toolkit])
    print("  overrides:")
    for u in r.unmapped:
        target = u.candidates[0] if u.candidates else "TODO"
        print(f"    - symbol: '{u.symbol}'\n      algorithm: {target}  # {u.why}")
    return 0


def _check(args) -> int:
    from .check import check

    return check(dois=args.dois, examples=args.examples)


def _observe(args) -> int:
    from .observe import observe

    return observe()


def _build(args) -> int:
    from .site import build

    return build(html=not args.no_html)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="opsindex")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("harvest", help="run adapters, writing harvest/<toolkit>.json")
    p.add_argument("toolkits", nargs="*")
    p.add_argument("--source", help="read from here instead of the adapter's default (e.g. a local build)")
    p.set_defaults(func=_harvest)

    p = sub.add_parser("status", help="summarize how each toolkit's symbols map")
    p.add_argument("toolkits", nargs="*")
    p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(func=_status)

    p = sub.add_parser("suggest", help="print draft hints for a toolkit's unmapped symbols")
    p.add_argument("toolkit")
    p.set_defaults(func=_suggest)

    p = sub.add_parser("check", help="validate the index")
    p.add_argument("--dois", action="store_true", help="also resolve every DOI at doi.org")
    p.add_argument("--examples", action="store_true", help="also run the Python examples")
    p.set_defaults(func=_check)

    p = sub.add_parser("observe", help="run implementations on reference images, writing evidence")
    p.set_defaults(func=_observe)

    p = sub.add_parser("build", help="generate the site")
    p.add_argument("--no-html", action="store_true", help="write Markdown only")
    p.set_defaults(func=_build)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
