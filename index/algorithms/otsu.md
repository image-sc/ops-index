---
id: otsu
title: Otsu's method
task: threshold.global
op: threshold.otsu
aliases: [otsu-threshold, between-class-variance]
match: [otsu]
references:
  - doi: 10.1109/TSMC.1979.4310076
    cite: >-
      N. Otsu, "A Threshold Selection Method from Gray-Level Histograms",
      IEEE Transactions on Systems, Man, and Cybernetics 9(1):62–66, 1979.
    role: original
  - doi: 10.1117/1.1631315
    cite: >-
      M. Sezgin and B. Sankur, "Survey over image thresholding techniques and
      quantitative performance evaluation", Journal of Electronic Imaging
      13(1):146–165, 2004.
    role: survey
variants:
  - id: multilevel
    title: Multilevel Otsu
    op: threshold.otsu.multilevel
    match: [multiotsu, multithresh, multilevel, multiple]
    references:
      - cite: >-
          P.-S. Liao, T.-S. Chen and P.-C. Chung, "A Fast Algorithm for
          Multilevel Thresholding", Journal of Information Science and
          Engineering 17(5):713–727, 2001.
        role: fast algorithm
related:
  - algorithm: li
    relation: alternative
  - algorithm: isodata
    relation: alternative
---

Otsu's method treats the histogram as a mixture of two classes and picks the
threshold that best separates them. For each candidate threshold *t* it splits
the histogram into the bins at or below *t* and the bins above, and computes
the between-class variance

$$\sigma_B^2(t) = \omega_0(t)\,\omega_1(t)\,\bigl(\mu_0(t) - \mu_1(t)\bigr)^2,$$

where $\omega_i$ is the fraction of pixels in class *i* and $\mu_i$ its mean.
The threshold is the *t* that maximizes $\sigma_B^2$. Since the total variance
is fixed, this is the same as minimizing the variance within the classes.

The method needs only the histogram, works in one pass over it, and does well
when the histogram has two clear peaks. It does badly when one class is much
smaller than the other, because a small class contributes little to
$\sigma_B^2$.

## Where implementations differ

- **Histogram.** How many bins are used, and how the image range is mapped onto
  them. Toolkits that work on 8-bit images use 256 bins of width one. For other
  types the choice varies, and it moves the threshold.
- **What is returned.** The threshold may be a bin index, the value at the bin's
  lower edge, or its centre. MATLAB's `graythresh` scales it to [0, 1].
- **Which side is foreground.** Some toolkits put pixels equal to the threshold
  in the foreground and others in the background.
- **Ties.** If several thresholds give the same maximum, an implementation may
  take the first, the last or their mean.

## Multilevel Otsu {#multilevel}

The same criterion generalizes to *k* classes separated by *k* − 1 thresholds,
by maximizing the summed between-class variance. An exhaustive search grows
quickly with *k*. Liao, Chen and Chung give lookup tables that make three to
five classes practical on 8-bit histograms.
