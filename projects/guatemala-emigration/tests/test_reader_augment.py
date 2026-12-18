"""Acceptance tests for src/reader_data.augment (M2 T-202, brief B-061). Synthetic crops only."""

import io

import numpy as np
import pytest
import yaml
from PIL import Image, ImageFilter

from src import reader_data as rd


def _crop(seed=0, h=33, w=70):
    rng = np.random.default_rng(seed)
    img = np.full((h, w), 250, dtype=np.uint8)
    img[8:25, 10 : w - 10] = rng.integers(0, 120, (17, w - 20), dtype=np.uint8)
    return img


def _expected(gray, seed):
    """The brief's algorithm, with the six draws taken from a twin generator in the stated order."""
    rng = np.random.default_rng(seed)
    sigma = float(rng.uniform(0.0, 1.2))
    bleed = bool(rng.random() < 0.3)
    angle = float(rng.uniform(-2.0, 2.0))
    quality = int(rng.integers(40, 96))
    left = int(rng.integers(0, 5))
    right = int(rng.integers(0, 5))
    img = Image.fromarray(gray, mode="L")
    if sigma > 0:
        img = img.filter(ImageFilter.GaussianBlur(radius=sigma))
    if bleed:
        img = img.filter(ImageFilter.MinFilter(3))
    img = img.rotate(angle, resample=Image.Resampling.BILINEAR, expand=False, fillcolor=255)
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    out = np.asarray(Image.open(buf).convert("L"), dtype=np.uint8)
    if out.shape[1] - left - right >= 8:
        out = out[:, left : out.shape[1] - right]
    return out, (sigma, bleed, angle, quality, left, right), rng


def test_constants_match_the_config():
    with open("config/reader.yaml", encoding="utf-8") as fh:
        aug = yaml.safe_load(fh)["augment"]
    assert list(rd.BLUR_SIGMA) == aug["blur_sigma"]
    assert aug["ink_bleed"] == rd.INK_BLEED
    assert aug["tilt_degrees"] == rd.TILT_DEGREES
    assert list(rd.JPEG_QUALITY) == aug["jpeg_quality"]
    assert aug["edge_cut_px"] == rd.EDGE_CUT_PX
    assert rd.MIN_KEEP_PX == 8


@pytest.mark.parametrize("seed", range(40))
def test_augment_follows_the_draw_order_exactly(seed):
    gray = _crop(seed)
    expected, _, twin = _expected(gray, seed)
    rng = np.random.default_rng(seed)
    out = rd.augment(gray, rng)
    np.testing.assert_array_equal(out, expected)
    assert out.dtype == np.uint8
    assert rng.random() == twin.random()  # exactly six draws were taken


def test_the_seeds_cover_every_branch():
    params = [_expected(_crop(s), s)[1] for s in range(40)]
    assert any(p[1] for p in params)
    assert not all(p[1] for p in params)
    assert {p[4] for p in params} == {0, 1, 2, 3, 4}
    assert min(p[3] for p in params) < 50
    assert max(p[3] for p in params) > 85


def test_augment_keeps_height_cuts_width_and_leaves_input_alone():
    gray = _crop(5)
    before = gray.copy()
    out = rd.augment(gray, np.random.default_rng(5))
    _, (_, _, _, _, left, right), _ = _expected(gray, 5)
    assert out.shape == (33, 70 - left - right)
    np.testing.assert_array_equal(gray, before)


def test_narrow_crops_are_not_cut():
    gray = np.full((33, 9), 255, dtype=np.uint8)
    for seed in range(20):
        _, (_, _, _, _, left, right), _ = _expected(gray, seed)
        out = rd.augment(gray, np.random.default_rng(seed))
        assert out.shape == ((33, 9) if 9 - left - right < 8 else (33, 9 - left - right))
    assert any(rd.augment(gray, np.random.default_rng(s)).shape[1] == 9 for s in range(20))


def test_augment_returns_a_writable_copy():
    out = rd.augment(_crop(1), np.random.default_rng(1))
    out[0, 0] = 7
    assert out.flags.writeable


@pytest.mark.parametrize("shape", [(0, 5), (5, 0), (4, 4, 3)])
def test_augment_rejects_bad_shapes(shape):
    with pytest.raises(ValueError, match="non-empty 2-D"):
        rd.augment(np.zeros(shape, dtype=np.uint8), np.random.default_rng(0))
