# Design 0001 — An index of image-processing algorithms

**Status:** draft. A first implementation covers nine algorithms and 109
implementations of them across thirteen toolkits. What building it taught is
folded into the sections below and summarized at the end.

## Purpose

ops.image.sc is a reference work about image-processing algorithms. Each
algorithm gets one page. A page says what the algorithm does, cites the papers
that define it, and lists every known implementation of it, in any toolkit,
open or closed. For each implementation it gives a link, the license, and the
facts we know about how it behaves.

The index is not owned by any one toolkit. SciJava Ops and scikit-ops both read
from it, and so can any other toolkit.

## What it is made of

| Entity | Says | Written by | Lives in |
|---|---|---|---|
| Task | *what* is achieved: "global thresholding" | people | `index/tasks.yaml` |
| Algorithm | *how*: "Otsu's method", with prose, papers and variants | people | `index/algorithms/<id>.md` |
| Op name | a toolkit-neutral name for calling an algorithm: `threshold.otsu` | people | the algorithm's front matter |
| Contract | the shape of a call: image → threshold value, image → mask | people | the task |
| Toolkit | a library or application, and how it is called | people | `index/toolkits/<id>.yaml` |
| Symbol | one callable thing a toolkit offers | an adapter | `harvest/<toolkit>.json` |
| Implementation | a symbol plus fixed arguments, implementing an algorithm under a contract | mostly derived | computed at build time |
| Evidence | a claim about how two implementations compare, with its source | tests, runs, people | `index/evidence/*.yaml` |

The split between people and adapters is the main design decision. People write
the parts that need judgment: what an algorithm is, which papers define it, and
how its variants differ. Adapters gather everything a toolkit can tell us
itself. The two are joined by rules, which are mostly automatic and corrected
by hand where they go wrong.

### Tasks and algorithms: the what and the how

A task names a goal, and its algorithms are the ways to reach it. Global
thresholding is a task, and Otsu, Li, Huang and IsoData are algorithms for it.
Tasks form a tree: `threshold.global` is part of `threshold`.

The same relationship is found inside algorithms. Canny smooths the image,
then finds gradients, then suppresses non-maxima, then applies a hysteresis
threshold. The smoothing and the thresholding are each a task with algorithms
of their own. An algorithm therefore lists its **steps**: a role, the task
that fills it, and the algorithm used by default.

```yaml
steps:
  - role: smoothing
    task: smooth
    default: gaussian-blur
  - role: edge-linking
    task: threshold.hysteresis
    default: hysteresis-threshold
```

This is how SciJava Ops already works: an `@OpDependency` is a step, and
choosing which op fills it is choosing among the task's algorithms. ImageJ
Ops' "apply threshold" plays the same role, taking any "compute threshold"
op. A step can be filled by any algorithm under its task. The index records
which one each implementation uses by default, and whether that choice can be
changed.

### One page, one algorithm

The rule follows Wikipedia's
[summary style](https://en.wikipedia.org/wiki/Wikipedia:Summary_style). A
variant starts as a section of its parent algorithm's page. If the section grows
large enough, or the variant turns out to be a different method, it is
[split](https://en.wikipedia.org/wiki/Wikipedia:Splitting) into a page of its
own. The parent keeps a short summary and a link.

Splitting must not break anything that points at the variant. So every
variant has a stable address from the moment it is written, such as
`kuwahara#linear`. When a section becomes a page, its old address becomes a
redirect. Implementations, op names and external links that used the old
address keep working. Merging two pages works the same way in reverse.

Redirects come in two kinds:
- **Alias:** another name for the same thing, such as `ridler-calvard` → `isodata`.
- **Moved:** an address that used to hold the content, such as a section that was split out.

Both are recorded in the target's front matter, so that one file holds
everything that resolves to it.

### Op names

Op names are a vocabulary of their own. No toolkit's names are adopted
wholesale, and no toolkit is asked to rename anything. Each task gives the
namespace its algorithms are named under, so the op name is
`<namespace>.<algorithm>`: `threshold.otsu`, `smooth.gaussian`,
`edges.canny`. A variant that behaves differently enough to call separately
is named `<op name>.<variant>`, as in `smooth.kuwahara.linear`.

An op name means "any implementation of this algorithm". Each toolkit maps its
own names onto these. SciJava's `threshold.otsu` and `filter.gauss` and
scikit-ops' `skop.ops.smooth:gaussian` are symbols that map to index names.
They are not names in the index. Other names for an index entry are listed as
aliases on its page, the way Wikipedia handles redirects.

### Contracts

The same algorithm can be called in different shapes. Otsu's method may take
an image or a histogram, and it may return a threshold value or a mask. The
task lists the shapes, and each implementation states which one it meets:

| Task | Contract | Shape |
|---|---|---|
| `threshold.global` | `value` | image → threshold value |
| | `value-from-histogram` | histogram → threshold value, or bin index |
| | `mask` | image → binary mask |
| `smooth` | `filter` | image → image |
| `edges` | `edge-map` | image → binary edge map |
| | `edge-strength` | image → edge strength |
| `threshold.hysteresis` | `mask` | image, low, high → binary mask |

A contract describes a shape, not types. Nothing says "a `RandomAccessibleInterval`" or "an `ndarray`". Each toolkit decides
what an image is.

## Toolkits and their paradigms

The first implementation covers thirteen toolkits, chosen to include every way
of calling an algorithm that a popular toolkit uses:

| Paradigm | How the algorithm is chosen | Toolkits |
|---|---|---|
| One function per algorithm | by function name | scikit-image, scipy.ndimage, MATLAB, imgal, clEsperanto |
| One function, algorithm as a flag | by an argument value | OpenCV `cv2.threshold(…, THRESH_OTSU)`, MATLAB `edge(I, "canny")`, ImageJ `setAutoThreshold("Otsu")` |
| Algorithm as a value, multiple dispatch | by an argument's type | JuliaImages `binarize(img, Otsu())` |
| Filter objects in a pipeline | by class | ITK, SimpleITK |
| Declared by name, chosen by a matcher | by name and argument types | SciJava Ops, ImageJ Ops |
| Explicit implementation registry | by fully qualified ID | scikit-ops |
| Menu commands and macros | by command name and option string | ImageJ, Fiji plugins |

Treating an implementation as a symbol plus fixed arguments covers all of
these. For OpenCV, the symbol `cv2.threshold` with
`{type: THRESH_BINARY | THRESH_OTSU}` is the Otsu implementation. For JuliaImages, it
is `binarize` with the second argument `Otsu()`. For ImageJ, it is the
`Threshold...` command with `method=Otsu`. For the remaining paradigms there
are no fixed arguments, only the symbol.

ImageJ2 has no algorithms of its own here; it calls ImageJ Ops. numpy offers
none of these algorithms either, only what they are built from, such as
`np.histogram`. Neither has a page in the first implementation, although both
will be needed once the index covers lower-level operations.

## Adapters

An adapter turns what a toolkit publishes about itself into **symbols**. It
writes `harvest/<toolkit>.json`, which is committed. This way the site builds
without installing every toolkit, and changes between harvests show up as
diffs. Each symbol has an ID, a kind, a URL, its module or category, and any
DOIs or citations found in its documentation.

Where possible, an adapter reads the toolkit's own metadata, and only falls
back to its documentation:

| Toolkit | Source of truth |
|---|---|
| scikit-image, scipy.ndimage, OpenCV, SimpleITK, clEsperanto | the installed package, introspected |
| SciJava Ops | the `ops.yaml` the indexer writes into each release jar |
| ImageJ Ops | the SciJava plugin index (`META-INF/json`) in the release jar |
| ImageJ | `AutoThresholder.java` and `IJ_Props.txt` in the source |
| Fiji plugins | each plugin's `plugins.config` and its source |
| JuliaImages | algorithm types declared in the packages' source |
| imgal | `pub fn` items, and the DOIs in their doc comments |
| scikit-ops | `@op` functions, parsed without importing them |
| MATLAB | MathWorks' published function list (`referencelist_function_cat.xml`), plus the References section of each function page in scope |

### Hints, not inventories

Each toolkit file has a short, hand-written `hints` section. It is not a
list of every function. It says:

- **scope:** which part of the toolkit the index currently covers, as globs or
  categories;
- **rules:** patterns that map symbols to algorithms, such as
  `skimage.filters.threshold_{name}` → `{name}`, used where names follow a
  convention;
- **overrides:** single mappings that no rule or DOI finds, with any fixed
  arguments, contract and notes;
- **exclude:** symbols in scope that are deliberately left out, each with a
  reason.

Hint patterns are globs in which `*` and `?` are wildcards and brackets are
literal, because symbol IDs use brackets for flags, as in
`threshold[THRESH_OTSU]`. A pattern starting with `re:` is a regular
expression instead.

Matching tries, in order: overrides, then rules, then citations, then names.
- **Overrides:** an override may give the algorithm, or only annotate the
  automatic match with notes, an example or a contract. This keeps
  hand-written lines to the facts no adapter can find.
- **Rules:** a rule whose pattern fits, but whose captured name is not yet an
  algorithm, still contributes its contract. Citations and names may then find
  the algorithm, as for SciJava's `threshold.huang2`, which reaches the Huang2
  variant this way.
- **Citations:** a symbol whose documentation cites a DOI, or the exact title,
  of a paper that defines an algorithm is a candidate for it. This is the
  strongest automatic signal. MATLAB's thresholding functions, scikit-image's
  Canny and hysteresis, and clEsperanto's Kuwahara all map this way, with no
  hints. Only defining references count. A survey or background reference is
  cited by many algorithms and says nothing about which one a symbol
  implements. In the prototype, scikit-image's Yen threshold mapped to Otsu
  through the Sezgin–Sankur survey until survey references were excluded.
- **Names:** the weakest signal, used only inside the declared scope. An
  algorithm matches only if its terms explain **every** word of the symbol's
  name, apart from words the toolkit declares as **boilerplate**, such as ITK's
  `image`, `filter` and `threshold`. Any looser rule turns out to be wrong
  often. It mapped ITK's `AdditiveGaussianNoiseImageFilter` to Gaussian blur
  and `CannySegmentationLevelSetImageFilter` to Canny. Symbols that match
  only partly go to the queue, with the partial match as a suggestion.

A symbol in scope that nothing maps becomes an entry in the toolkit's
**unmapped queue**. The site publishes that queue: it is the list of work
waiting for contributors. `opsindex suggest <toolkit>` prints draft hints for
the queue, so a new toolkit starts from generated hints rather than a blank
file.

### Closed-source toolkits

MATLAB is handled like any other toolkit, except in what is stored and in how
evidence is gathered. Two of its practical points:
- **Access:** MathWorks refuses HTTP clients it does not recognize, although
  `robots.txt` allows its help pages. The adapter therefore fetches with the
  `curl` program, which identifies as itself, at most one page per second. It
  does not pretend to be a browser. Before running this on a schedule, it
  would be good to ask MathWorks.
- **Citations:** its function pages cite papers by title and rarely give a
  DOI, which is why citation matching also compares titles. A harvest keeps only facts: names, URLs, categories and
the citations a page gives. It never copies documentation text. MathWorks
does not allow its documentation to be republished, and the index has no need
for it.

CI cannot run MATLAB, so evidence about MATLAB is entered by hand. It must
state the release and the date, and is labelled as entered by hand, never as
checked by CI.

## Evidence

Each statement about behavior is a record, and each record cites its source:

```yaml
- algorithm: otsu
  subject: scijava-ops:threshold.otsu
  reference: fiji:Auto_Threshold[method=Otsu]
  relation: same            # same | differs | fixes | not-compared
  metric: threshold value
  tolerance: 0
  source: https://github.com/scijava/scijava/blob/main/scijava-ops-image/src/test/...
  kind: test                # test | observed | manual
  checked: scijava-ops-image 2.0.0
```

The three kinds are:
- **test:** points at a test in the toolkit's own repository.
- **observed:** written by this index's own comparison runner, which runs every implementation it can install on the same reference images and records what each one returns.
- **manual:** a person ran it. The record must say who, when, and with which version.

Pages show the relation, the tolerance and a link to the source. They never
show a bare claim.

A claim backed by nothing goes wrong over time, as three statements on
SciJava's Fiji plugin page did before they were checked against the tests. A
claim that cites a test can be checked again whenever the test changes. 

The comparison runner also finds differences no toolkit documents. On
scikit-image's `camera` and `coins` images, the first run found:
- **Otsu:** on `camera`, ITK's threshold is 103 where the others give 102. ITK's Otsu uses
  128 histogram bins by default, and with 256 bins it agrees. The runner
  records that explanation alongside the result.
- **Triangle:** ITK and OpenCV agree with each other, and both are one grey
  level above scikit-image. That is the one-bin offset described on the
  algorithm page.
- **Li and IsoData:** ITK differs by one to two grey levels. These differences
  are not caused by the bin count, so they need a person to explain them.
- **Gaussian blur, σ = 2:**
  - scikit-image, OpenCV and clEsperanto agree with scipy, away from the
    borders.
  - ITK's discrete Gaussian differs by up to 3.3 grey levels and its
    recursive Gaussian by up to 0.9. Both are expected, since they are
    different variants.
  - At the borders every toolkit differs, by up to 21 grey levels.

## Examples

Each implementation can carry a short usage example in its override. The
examples for toolkits that install from PyPI are run by
`opsindex check --examples`. The
others are marked as not run, until a runner exists for their language. The
comparison runner and the examples use the same reference images, so the
values an example produces are the ones the evidence reports.

Rendering each example's output on its page, as scikit-image's gallery
does, is the next step. It is not part of the first implementation.

## How SciJava Ops and scikit-ops use the index

- **SciJava Ops:**
  - The indexer already writes `ops.yaml`. The planned addition is an
    `algorithm` key on the `@implNote op` tag, plus citations in a form a
    machine can read.
  - Until those exist, the index maps SciJava's op names with hints, as for
    any other toolkit.
  - The ops matcher may in future treat a scikit-ops op wrapped through
    Appose as one more implementation of the same index op name.
  - Reproducible matching already exists. `Ops.signature` and
    `OpEnvironment.opFromSignature` record a match and replay it.
- **scikit-ops:**
  - Calls stay explicit.
  - An optional resolver would take an index op name and a contract, and
    choose among the implementations that can run, by whether their
    environment can be built, whether hardware is present, and a stated
    preference such as "matches Fiji". It would always report its choice,
    and save that choice so it can be replayed, as SciJava's signatures do.
  - The evidence records are what make such a preference meaningful.
- **Shared op names:** two implementations should be offered under the same
  op name for automatic choice only if evidence says they agree within a
  stated tolerance. If they disagree, the difference is shown on the page and
  the caller has to choose.

## Scope of the first implementation

Nine algorithms, chosen to exercise each part of the model:

| Algorithm | What it tests |
|---|---|
| Otsu | the most-implemented threshold; multilevel Otsu as a variant section |
| Li | a fixed-point iteration whose result depends on where it starts |
| Triangle | a method whose papers are hard to cite |
| IsoData | the worst naming confusion: Ridler–Calvard, intermeans, and ImageJ's "Default" |
| Huang | a variant (Huang2) that exists in only two toolkits |
| Hysteresis threshold | a step of Canny, and a task with one algorithm |
| Gaussian blur | universal, with different truncation and sigma conventions |
| Kuwahara | sparse coverage and a linear variant |
| Canny | composition from steps |

These are spread over four tasks: `threshold.global`, `threshold.hysteresis`,
`smooth` and `edges`.

## What the first implementation taught

- **Every paradigm fits** "symbol plus fixed arguments". Each kind of
  toolkit needed only small adapter features:
  - OpenCV's flags became symbols of their own.
  - JuliaImages' `binarize` accepts any HistogramThresholding algorithm, so
    each such algorithm is also a mask implementation, as
    `binarize(img, Otsu())`.
  - The SciJava Ops harvest has one symbol per op name and declaring class.
    The level of the op name is too coarse, since `threshold.otsu` covers
    both the histogram contract and the mask contract.
- **The queue is the real output.** 345 symbols are in scope. 109
  implementations are mapped, and 148 symbols are queued. Almost all of the
  queue is global threshold methods without a page yet, such as Yen,
  Intermodes, Moments and the entropy methods. It shows which pages to write
  next more clearly than any plan could.
- **Mapping effort is small.** Of the 109 mappings:
  - 49 come from rules;
  - 30 from names;
  - 7 from citations;
  - 23 from overrides, most of which are there to add notes and examples,
    not to map.
- **The evidence depends on reference images.** The comparison runner was the
  cheapest way to find undocumented differences. It is worth adding
  16-bit and 3D images, since several toolkits are documented to behave
  differently on them.

## Open questions

- **Licenses.** I suggest CC BY 4.0 for the prose, CC0 for the data files,
  and BSD-2 for the code.
- **Runners in other languages.** Running SciJava Ops through
  scyjava would bring the Java toolkits into the comparison runner. The same
  is true of Julia through juliacall. Both are possible, but neither has been
  tried.
- **Who reviews contributions** to the algorithm pages, and whether image.sc
  forum threads should be linked from each page for discussion.
- **SciJava Ops source.** The draft harvests a local build of the
  `scijava-ops-image/fiji-plugin-ops` branch, so that its new ops appear, and
  links its sources and tests on that branch. Once it is merged, the
  harvest should read the released jar from Maven Central, as the adapter
  does by default.
- **Sites that refuse automated clients.** MathWorks is one, as described
  above. docs.opencv.org refused the link checker too, so the OpenCV
  documentation links are unverified.
- **Versions.** Today each harvest records one version of its toolkit. The
  site could also show when an implementation first appeared, or that its
  behavior changed between releases.
