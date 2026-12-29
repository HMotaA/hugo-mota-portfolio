"""Acceptance tests for src/reader_model.py (M2 T-203, brief B-060). Small synthetic tensors; CPU only."""

import math

import pytest

torch = pytest.importorskip("torch", reason="torch is installed on the Mac only (requirements-extra.lock, M2)")

import yaml  # noqa: E402 - after the torch skip
from torch import nn  # noqa: E402 - after the torch skip

from src import reader_model as rm  # noqa: E402 - after the torch skip


def _logits(paths, classes=12, high=8.0):
    """Logits (T, B, C) whose argmax follows the given class paths; every other class at 0."""
    steps = len(paths[0])
    out = torch.zeros(steps, len(paths), classes)
    for b, path in enumerate(paths):
        for t, k in enumerate(path):
            out[t, b, k] = high
    return out


def test_constants_match_the_config():
    with open("config/reader.yaml", encoding="utf-8") as fh:
        cfg = yaml.safe_load(fh)
    assert cfg["alphabet"] == rm.ALPHABET
    assert rm.BLANK == 0


def test_crnn_shapes_and_size():
    torch.manual_seed(0)
    net = rm.CRNN()
    n_params = sum(p.numel() for p in net.parameters())
    assert n_params == 1148876
    assert n_params < 2_000_000
    out = net(torch.rand(5, 1, 32, 160))
    assert out.shape == (40, 5, 12)
    assert out.dtype == torch.float32


def test_crnn_layers_follow_the_config():
    net = rm.CRNN()
    convs = [m for m in net.conv if isinstance(m, nn.Conv2d)]
    assert [c.out_channels for c in convs] == [32, 64, 128]
    assert all(c.kernel_size == (3, 3) and c.padding == (1, 1) for c in convs)
    assert sum(isinstance(m, nn.BatchNorm2d) for m in net.conv) == 3
    pools = [m for m in net.conv if isinstance(m, nn.MaxPool2d)]
    assert [p.kernel_size for p in pools] == [2, 2, (2, 1)]
    assert net.rnn.input_size == 512
    assert net.rnn.hidden_size == 128
    assert net.rnn.num_layers == 2
    assert net.rnn.bidirectional
    assert (net.head.in_features, net.head.out_features) == (256, 12)


def test_crnn_other_sizes():
    net = rm.CRNN(channels=(8, 16, 24), hidden=32, layers=1)
    assert net.rnn.input_size == 96
    assert net(torch.rand(2, 1, 32, 160)).shape == (40, 2, 12)


def test_crnn_columns_stay_in_order():
    """Time step t sees image columns 4t to 4t+3 first: a change at the right edge moves only late steps most."""
    torch.manual_seed(1)
    net = rm.CRNN(layers=1).eval()
    x = torch.ones(1, 1, 32, 160)
    y = x.clone()
    y[0, 0, :, 156:] = 0.0
    with torch.no_grad():
        conv_x, conv_y = net.conv(x), net.conv(y)
    diff = (conv_x - conv_y).abs().sum(dim=(0, 1, 2))
    assert diff[:37].sum() == 0
    assert diff[39] > 0


def test_greedy_decode_merges_repeats_and_drops_blanks():
    paths = [
        [0, 10, 10, 0, 11, 11, 1, 0, 1],  # "9,00"
        [2, 0, 2, 2, 0, 0, 0, 0, 0],  # "11"
        [0] * 9,  # ""
        [11, 1, 2, 3, 4, 5, 6, 7, 8],  # ",01234567"
    ]
    assert rm.greedy_decode(_logits(paths)) == ["9,00", "11", "", ",01234567"]


def test_sequence_prob_matches_ctc_and_temperature():
    torch.manual_seed(2)
    logits = torch.randn(40, 3, 12)
    texts = ["12", "", "4,000"]
    probs = rm.sequence_prob(logits, texts)
    lp = torch.log_softmax(logits, dim=2)
    for b, t in enumerate(texts):
        tgt = torch.tensor([[rm.ALPHABET.index(c) + 1 for c in t]], dtype=torch.long)
        loss = nn.functional.ctc_loss(
            lp[:, b : b + 1], tgt.reshape(-1), torch.tensor([40]), torch.tensor([len(t)]), reduction="sum"
        )
        assert probs[b] == pytest.approx(math.exp(-float(loss)), rel=1e-5)
    hot = rm.sequence_prob(logits, texts, temperature=2.0)
    lp2 = torch.log_softmax(logits / 2.0, dim=2)
    loss2 = nn.functional.ctc_loss(
        lp2[:, :1], torch.tensor([2, 3]), torch.tensor([40]), torch.tensor([2]), reduction="sum"
    )
    assert hot[0] == pytest.approx(math.exp(-float(loss2)), rel=1e-5)
    assert hot[0] > 10 * probs[0]


def test_sequence_prob_of_a_confident_path_is_near_one():
    logits = _logits([[0, 2, 0, 3, 0, 0]], high=30.0)
    assert rm.sequence_prob(logits, ["12"])[0] == pytest.approx(1.0, abs=1e-6)
    assert rm.sequence_prob(logits, ["13"])[0] < 1e-6


def test_sequence_prob_needs_no_grad_and_returns_floats():
    net = rm.CRNN()
    out = net(torch.rand(2, 1, 32, 160))
    probs = rm.sequence_prob(out, ["1", "22"])
    assert all(type(p) is float and 0.0 <= p <= 1.0 for p in probs)


@pytest.mark.parametrize("temp", [0.0, -1.0])
def test_sequence_prob_rejects_bad_temperature(temp):
    with pytest.raises(ValueError, match="temperature must be positive"):
        rm.sequence_prob(torch.zeros(4, 1, 12), ["1"], temperature=temp)


def test_sequence_prob_rejects_a_text_count_mismatch():
    with pytest.raises(ValueError, match="got 1 texts for a batch of 2"):
        rm.sequence_prob(torch.zeros(4, 2, 12), ["1"])


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("0", 0),
        ("7", 7),
        ("999", 999),
        ("1,000", 1000),
        ("942,348", 942348),
        ("1,234,567", 1234567),
        ("", None),
        ("1000", None),
        (",100", None),
        ("1,00", None),
        ("1,0000", None),
        ("1,,000", None),
        ("12,345,", None),
        ("1234,567", None),
        ("\uff11\uff12", None),
    ],
)
def test_text_value(text, value):
    assert rm.text_value(text) == value


def test_crnn_feeds_columns_left_to_right_into_the_lstm():
    """The LSTM input at step t is conv column t, with channels then rows flattened."""
    torch.manual_seed(4)
    net = rm.CRNN(layers=1).eval()
    x = torch.rand(2, 1, 32, 160)
    seen = {}
    net.rnn.register_forward_pre_hook(lambda _m, args: seen.setdefault("seq", args[0].detach().clone()))
    with torch.no_grad():
        net(x)
        f = net.conv(x)
    assert torch.equal(seen["seq"], f.permute(3, 0, 1, 2).reshape(40, 2, 512))
    assert torch.equal(seen["seq"][7, 1, :4], f[1, 0, :, 7])
