---
id: triangle
title: Triangle method
task: threshold.global
op: threshold.triangle
aliases: [zack-triangle, triangle-threshold]
match: [triangle]
references:
  - doi: 10.1177/25.7.70454
    cite: >-
      G. W. Zack, W. E. Rogers and S. A. Latt, "Automatic measurement of
      sister chromatid exchange frequency", Journal of Histochemistry and
      Cytochemistry 25(7):741–753, 1977.
    role: original
related:
  - algorithm: otsu
    relation: alternative
---

The triangle method suits histograms with one dominant peak and a long tail,
such as a bright sparse foreground on a large dark background. A line is drawn
from the top of the peak to the far end of the longer tail. The threshold is
the bin where the histogram lies farthest below that line.

It was introduced as one step in a cytogenetics paper, not as a thresholding
method in its own right, which is why it is often cited from secondary sources.

## Where implementations differ

- **Which tail.** Most implementations take the longer tail. Some always take
  the bright side.
- **Offset.** Some implementations shift the result by one bin away from the
  peak, as Zack et al. did, and some do not.
- **End of the tail.** The line may end at the last non-empty bin or at the
  last bin of the histogram.
