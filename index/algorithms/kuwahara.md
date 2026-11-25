---
id: kuwahara
title: Kuwahara filter
task: smooth
op: smooth.kuwahara
aliases: [kuwahara-filter]
match: [kuwahara]
references:
  - doi: 10.1007/978-1-4684-0769-3_13
    cite: >-
      M. Kuwahara, K. Hachimura, S. Eiho and M. Kinoshita, "Processing of
      RI-angiocardiographic images", in K. Preston and M. Onoe (eds.), Digital
      Processing of Biomedical Images, Plenum Press, pp. 187–202, 1976.
    role: original
variants:
  - id: linear
    title: Linear Kuwahara
    op: smooth.kuwahara.linear
    match: [linear]
    references:
      - doi: 10.1109/CVPR.1999.786971
        cite: >-
          P. Bakker, L. J. van Vliet and P. W. Verbeek, "Edge preserving
          orientation adaptive filtering", Proceedings of the IEEE Conference
          on Computer Vision and Pattern Recognition, pp. 535–540, 1999.
        role: original
related:
  - algorithm: gaussian-blur
    relation: alternative
---

The Kuwahara filter smooths without blurring edges. The window around each
pixel is split into overlapping sub-windows that each have the pixel as a
corner: four quadrants in 2D, eight octants in 3D. The pixel takes the mean of
whichever sub-window has the lowest variance. Inside a region all sub-windows
look alike and the result is a local mean. On an edge, the sub-window lying
wholly on one side wins, so the average never crosses the boundary.

Edges are not only preserved but sharpened, and smooth gradients turn into
flat patches. That helps before thresholding and hurts before measuring
intensities.

## Where implementations differ

- **Window size.** Given as the whole window, as the sub-window, or as a
  radius.
- **Ties.** Which sub-window wins when two have the same variance.
- **Borders.** How sub-windows that leave the image are treated.
- **Dimensions.** Many implementations are 2D only.

## Linear Kuwahara {#linear}

The linear variant replaces the square sub-windows with line segments through
the pixel, at a set of orientations. The pixel takes the mean of the
segment with the lowest variance. Thin oriented structures such as fibres and
membranes are smoothed along their length without being blurred across. Bakker,
van Vliet and Verbeek describe it as one case of orientation-adaptive
filtering.

The generalized and anisotropic Kuwahara filters (Papari et al. 2007;
Kyprianidis et al. 2009) are related but are not yet indexed.
