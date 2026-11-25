---
id: huang
title: Huang's fuzzy thresholding method
task: threshold.global
op: threshold.huang
aliases: [huang-wang, fuzzy-entropy-threshold]
match: [huang]
references:
  - doi: 10.1016/0031-3203(94)E0043-K
    cite: >-
      L.-K. Huang and M.-J. J. Wang, "Image thresholding by minimizing the
      measures of fuzziness", Pattern Recognition 28(1):41–51, 1995.
    role: original
variants:
  - id: huang2
    title: Huang2
    op: threshold.huang.huang2
    match: [huang2]
---

Huang's method treats each pixel's membership in its class as fuzzy. For a
candidate threshold, a pixel with grey value *g* in a class of mean *μ* has
membership

$$m(g) = \frac{1}{1 + |g - \mu| / C},$$

where *C* is the grey-level range. The threshold is the one that minimizes the
total fuzziness, measured by Shannon's entropy of the memberships (Huang and
Wang also give Yager's measure as an alternative).

## Huang2 {#huang2}

Fiji's Auto Threshold has a second implementation, "Huang2", written by
Johannes Schindelin to handle 16-bit histograms efficiently. It computes the
same criterion with cumulative sums, restricted to the non-empty part of the
histogram. Its result can differ from "Huang" by a few grey levels.
