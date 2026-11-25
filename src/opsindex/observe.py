"""Run the implementations that install from PyPI on shared reference images.

Writes index/evidence/observed.yaml. Each record compares one implementation
with a reference implementation on one image. The reference is scikit-image
for thresholds and scipy.ndimage for the Gaussian, chosen because they are
the most widely used, not because they are right.

Needs the harvest dependency group: uv run --group harvest opsindex observe.
"""

from __future__ import annotations

import contextlib
import datetime

import numpy as np
import yaml

from .model import INDEX

THRESHOLDS = {
    # algorithm: (scikit-image, OpenCV flag, SimpleITK filter, clEsperanto)
    "otsu": ("threshold_otsu", "THRESH_OTSU", "OtsuThresholdImageFilter", "threshold_otsu"),
    "li": ("threshold_li", None, "LiThresholdImageFilter", "threshold_li"),
    "triangle": ("threshold_triangle", "THRESH_TRIANGLE", "TriangleThresholdImageFilter", "threshold_triangle"),
    "isodata": ("threshold_isodata", None, "IsoDataThresholdImageFilter", "threshold_isodata"),
    "huang": (None, None, "HuangThresholdImageFilter", None),
}


def _images():
    from skimage import data

    return {"camera (8-bit)": data.camera(), "coins (8-bit)": data.coins()}


def _versions():
    import cv2
    import scipy
    import SimpleITK as sitk
    import skimage

    v = {
        "scikit-image": skimage.__version__,
        "scipy": scipy.__version__,
        "opencv": cv2.__version__,
        "itk": f"SimpleITK {sitk.Version_VersionString()}",
    }
    with contextlib.suppress(ImportError):
        import pyclesperanto as cle

        v["clesperanto"] = cle.__version__
    return v


def _cle():
    """clEsperanto, if an OpenCL device is available here; else None."""
    try:
        import pyclesperanto as cle

        cle.select_device()
        cle.push(np.zeros((2, 2), np.float32))
        return cle
    except Exception:  # noqa: BLE001 -- Note: no OpenCL device fails in many ways; all mean "skip".
        return None


def _thresholds(images) -> list[dict]:
    import cv2
    import SimpleITK as sitk
    from skimage import filters

    cle = _cle()
    records = []
    for algorithm, (sk, cv, itk, cl) in THRESHOLDS.items():
        for image_name, image in images.items():
            values = {}
            if sk:
                values[f"scikit-image:skimage.filters.{sk}"] = float(getattr(filters, sk)(image))
            if cv:
                t, _ = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY | getattr(cv2, cv))
                values[f"opencv:threshold[{cv}]"] = float(t)
            notes = {}
            if itk:
                f = getattr(sitk, itk)()
                f.Execute(sitk.GetImageFromArray(image))
                values[f"itk:itk::{itk}"] = float(f.GetThreshold())
                if f.GetNumberOfHistogramBins() != 256:
                    # Note: ITK's default bin count differs; record whether it explains the result.
                    g = getattr(sitk, itk)()
                    g.SetNumberOfHistogramBins(256)
                    g.Execute(sitk.GetImageFromArray(image))
                    notes[f"itk:itk::{itk}"] = (
                        f"Uses {f.GetNumberOfHistogramBins()} histogram bins by default; "
                        f"with 256 bins the threshold is {g.GetThreshold():g}."
                    )
            masks = {}
            if cle and cl:
                masks[f"clesperanto:pyclesperanto.{cl}"] = np.asarray(cle.pull(getattr(cle, cl)(image))) > 0
            ref_key = next(iter(values))
            ref = values[ref_key]
            ref_mask = image > ref
            for key, value in values.items():
                if key == ref_key:
                    continue
                differ = float(np.mean((image > value) != ref_mask))
                records.append(
                    {
                        "algorithm": algorithm,
                        "subject": key,
                        "reference": ref_key,
                        "relation": "same" if value == ref else "differs",
                        "metric": "threshold value",
                        "image": image_name,
                        "value": round(value, 4),
                        "reference_value": round(ref, 4),
                        "pixels_differing": round(differ, 6),
                        "tolerance": 0,
                        "kind": "observed",
                        **({"notes": notes[key]} if key in notes else {}),
                    }
                )
            for key, mask in masks.items():
                differ = float(np.mean(mask != ref_mask))
                records.append(
                    {
                        "algorithm": algorithm,
                        "subject": key,
                        "reference": ref_key,
                        "relation": "same" if differ == 0 else "differs",
                        "metric": "mask, as image > threshold",
                        "image": image_name,
                        "pixels_differing": round(differ, 6),
                        "tolerance": 0,
                        "kind": "observed",
                    }
                )
    return records


def _gaussian(images, sigma: float = 2.0) -> list[dict]:
    import cv2
    import SimpleITK as sitk
    from scipy import ndimage
    from skimage import filters

    cle = _cle()

    def itk(fn, image):
        out = fn(sitk.GetImageFromArray(image))
        return sitk.GetArrayFromImage(out)

    runs = {
        "scikit-image:skimage.filters.gaussian": lambda im: filters.gaussian(
            im, sigma=sigma, mode="reflect", preserve_range=True
        ),
        "opencv:GaussianBlur": lambda im: cv2.GaussianBlur(im, (0, 0), sigma),
        "itk:itk::DiscreteGaussianImageFilter": lambda im: itk(
            lambda x: sitk.DiscreteGaussian(x, variance=sigma**2), im
        ),
        "itk:itk::SmoothingRecursiveGaussianImageFilter": lambda im: itk(
            lambda x: sitk.SmoothingRecursiveGaussian(x, sigma), im
        ),
    }
    if cle:
        runs["clesperanto:pyclesperanto.gaussian_blur"] = lambda im: np.asarray(
            cle.pull(cle.gaussian_blur(im, sigma_x=sigma, sigma_y=sigma))
        )
    ref_key = "scipy:scipy.ndimage.gaussian_filter"
    records = []
    margin = int(4 * sigma) + 1
    for image_name, image in images.items():
        im = image.astype(np.float32)
        ref = ndimage.gaussian_filter(im, sigma)
        for key, run in runs.items():
            out = run(im).astype(np.float32)
            inner = np.abs(out - ref)[margin:-margin, margin:-margin].max()
            whole = np.abs(out - ref).max()
            records.append(
                {
                    "algorithm": "gaussian-blur",
                    "subject": key,
                    "reference": ref_key,
                    "relation": "same" if inner <= 0.5 else "differs",
                    "metric": f"largest difference in grey levels, σ = {sigma}, float32 input",
                    "image": image_name,
                    "value": round(float(inner), 3),
                    "value_with_border": round(float(whole), 3),
                    "tolerance": 0.5,
                    "kind": "observed",
                }
            )
    return records


def observe() -> int:
    images = _images()
    versions = _versions()
    records = _thresholds(images) + _gaussian(images)
    for r in records:
        toolkits = {r["subject"].split(":")[0], r["reference"].split(":")[0]}
        r["checked"] = ", ".join(f"{t} {versions[t]}" for t in sorted(toolkits) if t in versions)
    header = (
        "# Generated by `opsindex observe` on "
        f"{datetime.date.today().isoformat()}. Do not edit by hand.\n"
        "# References: scikit-image for thresholds, scipy.ndimage for the Gaussian.\n"
    )
    out = INDEX / "evidence" / "observed.yaml"
    out.write_text(header + yaml.safe_dump(records, sort_keys=False, allow_unicode=True))
    print(f"wrote {len(records)} observations to {out.relative_to(INDEX.parent)}")
    return 0
