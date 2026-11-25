---
id: gaussian-blur
title: Gaussian blur
task: smooth
op: smooth.gaussian
aliases: [gaussian-filter, gaussian-smoothing, gauss]
match: [gauss, gaussian]
references:
  - doi: 10.1007/978-1-4757-6465-9
    cite: >-
      T. Lindeberg, Scale-Space Theory in Computer Vision, Springer, 1994.
    role: background
variants:
  - id: recursive
    title: Recursive (IIR) Gaussian
    op: smooth.gaussian.recursive
    match: [recursive, iir]
    references:
      - doi: 10.1016/0165-1684(95)00020-E
        cite: >-
          I. T. Young and L. J. van Vliet, "Recursive implementation of the
          Gaussian filter", Signal Processing 44(2):139–151, 1995.
        role: original
      - cite: >-
          R. Deriche, "Recursively implementing the Gaussian and its
          derivatives", INRIA Research Report RR-1893, 1993.
        role: original
  - id: discrete
    title: Discrete Gaussian kernel
    op: smooth.gaussian.discrete
    match: [discrete]
    references:
      - doi: 10.1109/34.49051
        cite: >-
          T. Lindeberg, "Scale-Space for Discrete Signals", IEEE Transactions
          on Pattern Analysis and Machine Intelligence 12(3):234–254, 1990.
        role: original
---

A Gaussian blur convolves the image with a Gaussian of standard deviation
$\sigma$, chosen per axis. It is the standard linear smoothing filter: it
removes detail smaller than about $\sigma$, it does not create new extrema as
the blur increases, and it is separable, so an *n*-dimensional blur is *n*
one-dimensional ones.

The Gaussian has no single defining paper. Lindeberg's book covers why it is
the natural choice of smoothing kernel.

## Where implementations differ

Every toolkit computes "the" Gaussian blur, and few agree to the last digit.

- **Kernel size.** The kernel is cut off somewhere. scipy and scikit-image stop
  at 4$\sigma$ by default. MATLAB's `imgaussfilt` uses $2\lceil 2\sigma \rceil + 1$
  taps. OpenCV derives the size from $\sigma$ when it is not given. ImageJ
  extends the kernel until its values fall below a set accuracy, which depends
  on the pixel type.
- **Parameter.** Most toolkits take $\sigma$. ITK's discrete Gaussian takes the
  variance, $\sigma^2$, and by default measures it in physical units, not
  pixels.
- **Borders.** Mirroring, repeating the edge pixel, wrapping, or padding with a
  constant. Defaults differ between toolkits, and so does the meaning of
  "mirror".
- **Output type.** Integer inputs may be rounded back to their own type or
  promoted to floating point.

## Recursive (IIR) Gaussian {#recursive}

A recursive filter approximates the Gaussian with a few multiplications per
pixel, whatever $\sigma$ is. It is the fast choice for large $\sigma$ but is
less accurate for small $\sigma$, below about one pixel. Young and van Vliet's
and Deriche's are the two common designs.

## Discrete Gaussian kernel {#discrete}

Sampling the continuous Gaussian at integer positions does not give a kernel
with all the scale-space properties of the continuous one. Lindeberg's discrete
analogue, built from modified Bessel functions, does. It differs noticeably from
the sampled kernel only for small $\sigma$.
