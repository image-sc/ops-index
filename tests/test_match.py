"""Tests for matching symbols to algorithms, on a small hand-made index."""

import pytest

from opsindex import model
from opsindex.adapters import dois, tokens
from opsindex.match import glob, name_candidates


@pytest.fixture(scope="module")
def index():
    return model.load()


def test_tokens_split_every_naming_style():
    assert tokens("OtsuMultipleThresholdsImageFilter") == ["otsu", "multiple", "thresholds", "image", "filter"]
    assert tokens("skimage.filters.threshold_li") == ["skimage", "filters", "threshold", "li"]
    assert tokens("IIRGaussian") == ["iir", "gaussian"]


def test_dois_are_normalized_and_keep_balanced_parentheses():
    text = "See https://doi.org/10.1016/0031-3203(93)90115-D. Also DOI:10.1109/TSMC.1979.4310076."
    assert dois(text) == ["10.1016/0031-3203(93)90115-d", "10.1109/tsmc.1979.4310076"]


def test_glob_treats_brackets_literally():
    assert glob("threshold[*]", "threshold[THRESH_OTSU]")
    assert not glob("threshold[*]", "thresholdX")
    assert glob(r"re:Hist\.[A-Z]\w*", "Hist.Otsu")
    assert not glob(r"re:Hist\.[A-Z]\w*", "Hist.Otsu()")


def test_addresses_resolve_aliases_ops_and_variants(index):
    assert index.resolve("ridler-calvard") == ("isodata", None)
    assert index.resolve("threshold.otsu") == ("otsu", None)
    assert index.resolve("kuwahara#linear") == ("kuwahara", "linear")
    assert index.resolve("smooth.kuwahara.linear") == ("kuwahara", "linear")
    with pytest.raises(KeyError):
        index.resolve("no-such-algorithm")


def test_name_match_must_explain_every_word(index):
    boilerplate = {"image", "filter", "threshold", "thresholds", "smoothing"}

    def names(name):
        return name_candidates(index, {"id": name, "name": name}, boilerplate)

    assert names("OtsuThresholdImageFilter") == [("otsu", None)]
    assert names("OtsuMultipleThresholdsImageFilter") == [("otsu", "multilevel")]
    assert names("SmoothingRecursiveGaussianImageFilter") == [("gaussian-blur", "recursive")]
    # Words left over mean it is something else that happens to share a name.
    assert names("AdditiveGaussianNoiseImageFilter") == []
    assert names("GradientRecursiveGaussianImageFilter") == []


def test_surveys_do_not_drive_matching(index):
    otsu = index.algorithms["otsu"]
    survey = next(r for r in otsu.references if r.role == "survey")
    assert survey.doi.lower() not in otsu.dois()
