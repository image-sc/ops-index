---
id: isodata
title: IsoData method
task: threshold.global
op: threshold.isodata
aliases: [ridler-calvard, intermeans, iterative-intermeans, iterative-selection]
match: [isodata, iso_data, ridler, intermeans]
references:
  - doi: 10.1109/TSMC.1978.4310039
    cite: >-
      T. W. Ridler and S. Calvard, "Picture Thresholding Using an Iterative
      Selection Method", IEEE Transactions on Systems, Man, and Cybernetics
      8(8):630–632, 1978.
    role: original
  - doi: 10.1109/TSMC.1980.4308400
    cite: >-
      F. R. D. Velasco, "Thresholding Using the ISODATA Clustering Algorithm",
      IEEE Transactions on Systems, Man, and Cybernetics 10(11):771–774, 1980.
    role: relation to clustering
variants:
  - id: imagej-default
    title: ImageJ's "Default" method
    op: threshold.isodata.imagej
    match: [default, ij_isodata, ijdefault]
related:
  - algorithm: otsu
    relation: alternative
---

Ridler and Calvard's method starts from a guess, splits the histogram there,
and moves the threshold to the midpoint of the two class means:

$$t_{n+1} = \frac{\mu_0(t_n) + \mu_1(t_n)}{2}.$$

It repeats until the threshold stops moving. Velasco showed that this is the
ISODATA clustering algorithm, which is two-class *k*-means, applied to grey
values, and that is where the usual name comes from.

The method goes by many names: IsoData, Ridler–Calvard, intermeans, iterative
selection. Toolkits do not agree on which name refers to which variant, so this
page lists what each one actually computes.

## Where implementations differ

- **Starting point.** The mean of the image, the middle of the range, or a
  sweep upward from the lowest bin. Each can stop at a different fixed point.
- **Rounding.** Whether *t* is a bin index or a real value during iteration.
- **Which fixed point.** scikit-image returns every threshold that satisfies
  the fixed-point condition if asked, and the lowest one by default.

## ImageJ's "Default" method {#imagej-default}

ImageJ's original automatic threshold, still its default, is a variant of
IsoData. It does not iterate from a guess. It sweeps the candidate upward from
the lowest non-empty bin and stops at the first bin at or above the midpoint of
the two class means. Fiji's Auto Threshold calls it "Default" and keeps
"IsoData" for a different variant. On ImageJ's legacy `ISODATA2` code path in
`ImageProcessor`, the largest histogram bin is first clipped to 1.5 times the
second largest, if it is more than twice as large, so results there can differ
again.
