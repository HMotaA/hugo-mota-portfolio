"""Acceptance tests for the helpers of src/reader_train.py (M2 T-204, brief B-062). Synthetic crops; CPU only."""

import math

import numpy as np
import pytest

torch = pytest.importorskip("torch", reason="torch is installed on the Mac only (requirements-extra.lock, M2)")

from PIL import Image  # noqa: E402 - after the torch skip

from src import reader_data as rd  # noqa: E402 - after the torch skip
from src import reader_model as rm  # noqa: E402 - after the torch skip
from src import reader_train as tr  # noqa: E402 - after the torch skip


def test_constants():
    assert tr.TEMPERATURES[0] == 0.5
    assert tr.TEMPERATURES[-1] == 5.0
    assert len(tr.TEMPERATURES) == 91
    assert tr.TEMPERATURES[1] == 0.55
    assert tr.MIN_PROB == 1e-300


def test_load_crops_reads_grey_uint8_in_order(tmp_path):
    (tmp_path / "s44" / "p010").mkdir(parents=True)
    rgb = np.zeros((5, 7, 3), dtype=np.uint8)
    rgb[..., 0] = 255
    Image.fromarray(rgb, mode="RGB").save(tmp_path / "s44/p010/b.png")
    Image.fromarray(np.full((4, 6), 9, dtype=np.uint8), mode="L").save(tmp_path / "s44/p010/a.png")
    cells = [{"crop": "s44/p010/a.png"}, {"crop": "s44/p010/b.png"}]
    out = tr.load_crops(cells, tmp_path)
    assert [a.shape for a in out] == [(4, 6), (5, 7)]
    assert all(a.dtype == np.uint8 for a in out)
    assert int(out[0][0, 0]) == 9
    assert int(out[1][0, 0]) == 76  # PIL's grey of pure red: 299/1000 * 255


@pytest.mark.parametrize(
    ("preds", "labels", "cer"),
    [
        (["12", "3,000"], ["12", "3,000"], 0.0),
        (["13"], ["12"], 0.5),
        (["", "7"], ["1,234", "7"], 5 / 6),
        (["1,2345"], ["12,345"], 2 / 6),
        (["9999"], ["9"], 3.0),
        (["21"], ["12"], 1.0),
        (["12"], ["123"], 1 / 3),
        (["1,3"], ["1,23"], 1 / 4),
    ],
)
def test_char_error_rate(preds, labels, cer):
    assert tr.char_error_rate(preds, labels) == pytest.approx(cer)


def test_char_error_rate_rejects_bad_input():
    with pytest.raises(ValueError, match="got 1 predictions for 2 labels"):
        tr.char_error_rate(["1"], ["1", "2"])
    with pytest.raises(ValueError, match="labels are empty"):
        tr.char_error_rate([""], [""])


def _crops():
    rng = np.random.default_rng(0)
    return [rng.integers(0, 256, (33, w), dtype=np.uint8) for w in (40, 70, 100, 150)]


def test_make_batch_without_augmentation():
    crops, texts = _crops(), ["1", "22", "3,000", "45"]
    x, targets, lengths = tr.make_batch(crops, texts, [2, 0], None)
    assert x.shape == (2, 1, 32, 160)
    assert x.dtype == torch.float32
    np.testing.assert_array_equal(x[0, 0].numpy(), rd.prepare(crops[2]))
    np.testing.assert_array_equal(x[1, 0].numpy(), rd.prepare(crops[0]))
    assert targets.tolist() == [4, 11, 1, 1, 1, 2]
    assert lengths.tolist() == [5, 1]
    assert targets.dtype == torch.long
    assert lengths.dtype == torch.long


def test_make_batch_augments_in_index_order():
    crops, texts = _crops(), ["1", "22", "3,000", "45"]
    x, _, _ = tr.make_batch(crops, texts, [3, 1], np.random.default_rng(9))
    twin = np.random.default_rng(9)
    first = rd.prepare(rd.augment(crops[3], twin))
    second = rd.prepare(rd.augment(crops[1], twin))
    np.testing.assert_array_equal(x[0, 0].numpy(), first)
    np.testing.assert_array_equal(x[1, 0].numpy(), second)


def test_fit_temperature_finds_the_nll_minimum():
    torch.manual_seed(5)
    logits = [torch.randn(40, 8, 12) * 6, torch.randn(40, 3, 12) * 6]
    texts = [rm.greedy_decode(logits[0]), ["1", "2", "3"]]
    best = tr.fit_temperature(logits, texts)

    def nll(t):
        return -sum(
            math.log(max(p, 1e-300)) for lg, tx in zip(logits, texts, strict=True) for p in rm.sequence_prob(lg, tx, t)
        )

    assert best in tr.TEMPERATURES
    assert nll(best) == min(nll(t) for t in tr.TEMPERATURES)
    assert best != 1.0


def test_fit_temperature_takes_the_first_of_ties():
    logits = [torch.zeros(10, 2, 12)]
    assert tr.fit_temperature(logits, [["1", "2"]]) == 0.5
