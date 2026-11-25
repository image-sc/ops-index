# ops.image.sc

An index of image-processing algorithms. Each algorithm has one page: what it
does, the papers that define it, and every known implementation of it, in any
toolkit, open or closed. Each implementation is listed with what is known
about how it behaves, and where that knowledge comes from.

This is a draft. It covers nine algorithms in thirteen toolkits; the design,
and what building the draft taught, are in
[docs/design/0001-algorithm-index.md](docs/design/0001-algorithm-index.md).

## Layout

```
index/tasks.yaml            the tasks: what is achieved
index/algorithms/<id>.md    the algorithms: how. Prose, papers, variants. Written by people.
index/toolkits/<id>.yaml    each toolkit, and short hints for mapping its symbols
index/evidence/*.yaml       claims about behavior, each with its source
harvest/<toolkit>.json      what each toolkit's adapter found. Generated; committed.
src/opsindex/adapters/      one adapter per toolkit
src/opsindex/match.py       joins harvested symbols to algorithms
src/opsindex/observe.py     runs implementations on reference images
src/opsindex/site.py        writes the site
```

## Use

```sh
uv run opsindex status -v            # how each toolkit's symbols map, and what is queued
uv run opsindex suggest itk          # draft hints for a toolkit's queue
make test                            # consistency checks and unit tests
make site                            # build/html
make harvest                         # rerun every adapter (network; installs toolkits)
make observe                         # rerun the comparison runner
uv run --group harvest opsindex check --dois --examples
```

The SciJava Ops harvest in this draft was made from a local build of an
unmerged branch:

```sh
uv run opsindex harvest scijava-ops --source ~/code/scijava/scijava/scijava-ops-image/target/classes/ops.yaml
```

## Contributing

- **Describe an algorithm:** add `index/algorithms/<id>.md`. The front matter
  holds facts (task, op name, aliases, papers, variants); the body is prose.
  A variant is a `## Title {#variant-id}` section, and its address,
  `<id>#<variant-id>`, must never change.
- **Map a toolkit's symbols:** extend its `hints` in `index/toolkits/`. Rules
  and citations do most of the work; an override is for what they cannot
  find, or for notes and an example.
- **Report behavior:** add a record to `index/evidence/`, citing a test, or
  saying who checked it, when, and against which version.
