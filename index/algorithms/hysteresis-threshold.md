---
id: hysteresis-threshold
title: Hysteresis thresholding
task: threshold.hysteresis
op: threshold.hysteresis
aliases: [double-threshold, hysteresis]
match: [hysteresis]
references:
  - doi: 10.1109/TPAMI.1986.4767851
    cite: >-
      J. Canny, "A Computational Approach to Edge Detection", IEEE
      Transactions on Pattern Analysis and Machine Intelligence 8(6):679–698,
      1986.
    role: original
related:
  - algorithm: canny
    relation: step of
---

Hysteresis thresholding uses two thresholds. A pixel at or above the high
threshold is foreground. A pixel at or above the low threshold is foreground
too, but only if it is connected to a high pixel through pixels that are all at
or above the low threshold. The result is every connected component of the
low-threshold mask that contains at least one high pixel.

Canny introduced it to link edge fragments: a weak edge pixel is kept only if
it continues a strong edge. It is just as useful on its own, for example to
segment objects that are bright in the middle and faint at the edges.

## Where implementations differ

- **Connectivity.** 4- or 8-connected in 2D, or 6-, 18- or 26-connected in 3D.
- **Comparison.** "At or above" or "strictly above" each threshold.
- **Dimensions.** Some implementations work only in 2D.
