---
id: canny
title: Canny edge detector
task: edges
op: edges.canny
aliases: [canny-edge-detection]
match: [canny]
references:
  - doi: 10.1109/TPAMI.1986.4767851
    cite: >-
      J. Canny, "A Computational Approach to Edge Detection", IEEE
      Transactions on Pattern Analysis and Machine Intelligence 8(6):679–698,
      1986.
    role: original
steps:
  - role: smoothing
    task: smooth
    default: gaussian-blur
  - role: edge linking
    task: threshold.hysteresis
    default: hysteresis-threshold
variants:
  - id: deriche
    title: Canny–Deriche
    op: edges.canny.deriche
    match: [deriche]
    references:
      - doi: 10.1007/BF00123164
        cite: >-
          R. Deriche, "Using Canny's criteria to derive a recursively
          implemented optimal edge detector", International Journal of
          Computer Vision 1(2):167–187, 1987.
        role: original
---

Canny's detector finds thin, connected edges in four steps:

1. **Smoothing.** Blur the image, usually with a Gaussian, so that noise does
   not produce edges.
2. **Gradient.** Compute the gradient magnitude and direction.
3. **Non-maximum suppression.** Keep a pixel only if its gradient magnitude is
   a maximum along the gradient direction, which thins edges to one pixel.
4. **Hysteresis.** Keep strong edge pixels, and weak ones that connect to
   strong ones.

Canny derived the Gaussian derivative as a good approximation to the optimal
edge filter under his three criteria: good detection, good localization, and a
single response per edge.

## Where implementations differ

More than for most algorithms here, "Canny" names a recipe whose details vary.

- **Smoothing.** scikit-image and MATLAB smooth with a Gaussian whose $\sigma$
  is a parameter. OpenCV does no smoothing at all and expects the caller to
  blur first.
- **Gradient.** A Sobel operator of some size, or a derivative of Gaussian.
- **Thresholds.** Absolute gradient magnitudes, fractions of the maximum, or
  quantiles, and in some toolkits computed automatically.
- **Magnitude.** The L2 norm or the cheaper L1 norm.

## Canny–Deriche {#deriche}

Deriche derived a filter optimal under Canny's criteria for an infinitely long
filter, and implemented it recursively, so that its cost does not depend on its
width. The other steps are the same.
