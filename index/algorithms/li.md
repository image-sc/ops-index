---
id: li
title: Li's minimum cross entropy method
task: threshold.global
op: threshold.li
aliases: [minimum-cross-entropy, li-threshold]
match: [li]
references:
  - doi: 10.1016/0031-3203(93)90115-D
    cite: >-
      C. H. Li and C. K. Lee, "Minimum Cross Entropy Thresholding", Pattern
      Recognition 26(4):617–625, 1993.
    role: original
  - doi: 10.1016/S0167-8655(98)00057-9
    cite: >-
      C. H. Li and P. K. S. Tam, "An Iterative Algorithm for Minimum Cross
      Entropy Thresholding", Pattern Recognition Letters 18(8):771–776, 1998.
    role: iterative algorithm
related:
  - algorithm: otsu
    relation: alternative
---

Li's method chooses the threshold that minimizes the cross entropy between the
image and its two-level version, in which each pixel is replaced by the mean
of its class. Unlike Otsu's method it does not assume both classes have the
same spread, and it is often better when the foreground is small.

Li and Lee search every threshold. Li and Tam's later paper sets the derivative
of the cross entropy to zero, which gives the fixed-point update

$$t_{n+1} = \frac{\mu_1(t_n) - \mu_0(t_n)}{\ln \mu_1(t_n) - \ln \mu_0(t_n)},$$

iterated until $t$ stops changing.

## Where implementations differ

- **Search or iteration.** The iteration converges to a local minimum, which
  depends on the starting guess when the cross entropy has more than one.
  scikit-image starts at the image mean by default and lets the caller choose
  another guess.
- **Stopping.** The tolerance and whether $t$ is rounded to a bin each step both
  change the result by a fraction of a grey level, and occasionally by more.
- **Logarithms of zero.** Implementations differ in how they treat a class mean
  of zero, which happens on images with a large zero background.
