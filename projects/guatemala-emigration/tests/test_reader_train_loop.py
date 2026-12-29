"""Acceptance tests for the training loop of src/reader_train.py (M2 T-204, brief B-063). Tiny synthetic data, CPU."""

import hashlib
import json
import os

import numpy as np
import pytest

torch = pytest.importorskip("torch", reason="torch is installed on the Mac only (requirements-extra.lock, M2)")

import yaml  # noqa: E402 - after the torch skip
from PIL import Image, ImageDraw  # noqa: E402 - after the torch skip

from src import reader_data as rd  # noqa: E402 - after the torch skip
from src import reader_model as rm  # noqa: E402 - after the torch skip
from src import reader_train as tr  # noqa: E402 - after the torch skip

TINY = {
    "model": {"cnn_channels": [4, 8, 8], "lstm_hidden": 8, "lstm_layers": 1},
    "train": {"batch_size": 4, "max_epochs": 3, "early_stop_patience": 2, "lr": 0.01},
}


def _number_crop(value: int) -> np.ndarray:
    img = Image.new("L", (70, 33), 255)
    ImageDraw.Draw(img).text((4, 10), f"{value:,}", fill=0)
    return np.asarray(img, dtype=np.uint8)


def _cells(n, offset=0):
    return [
        {"cell_id": f"A|x|{i}|v", "crop": f"c{i}.png", "text": f"{(i * 37) % 2000:,}", "weight": 1.0}
        for i in range(offset, offset + n)
    ]


@pytest.fixture
def crops_dir(tmp_path):
    for i in range(40):
        Image.fromarray(_number_crop((i * 37) % 2000)).save(tmp_path / f"c{i}.png")
    return tmp_path


def test_constants():
    assert tr.DEFAULT_ARGS == ["config/reader.yaml", "1", "models/reader/seed1", "mps"]
    assert tr.RUN_ARGS == 4


def test_run_epoch_is_seeded_and_trains(crops_dir):
    cells = _cells(10)
    crops = tr.load_crops(cells, crops_dir)
    results = []
    for seed in (3, 3, 4):
        torch.manual_seed(0)
        model = rm.CRNN((4, 8, 8), 8, 1)
        before = [p.detach().clone() for p in model.parameters()]
        opt = torch.optim.Adam(model.parameters(), lr=0.01)
        loss = tr.run_epoch(model, opt, crops, cells, np.random.default_rng(seed), "cpu", 4)
        assert isinstance(loss, float)
        assert loss > 0
        assert any(not torch.equal(a, b) for a, b in zip(before, model.parameters(), strict=True))
        results.append((loss, [p.detach().clone() for p in model.parameters()]))
    assert results[0][0] == results[1][0]
    assert all(torch.equal(a, b) for a, b in zip(results[0][1], results[1][1], strict=True))
    assert results[0][0] != results[2][0]


def test_run_epoch_draws_the_order_then_the_augmentations(crops_dir, monkeypatch):
    cells = _cells(6)
    crops = tr.load_crops(cells, crops_dir)
    seen = []
    real = tr.make_batch

    def spy(c, t, idx, rng):
        seen.append(list(idx))
        return real(c, t, idx, rng)

    monkeypatch.setattr(tr, "make_batch", spy)
    model = rm.CRNN((4, 8, 8), 8, 1)
    tr.run_epoch(model, torch.optim.Adam(model.parameters()), crops, cells, np.random.default_rng(11), "cpu", 4)
    order = np.random.default_rng(11).permutation(6).tolist()
    assert seen == [order[:4], order[4:]]


def test_run_epoch_weights_the_loss(crops_dir):
    cells = _cells(4)
    crops = tr.load_crops(cells, crops_dir)
    losses = []
    for w in ([1.0, 1.0, 1.0, 1.0], [1.0, 0.0, 0.0, 0.0]):
        for c, wt in zip(cells, w, strict=True):
            c["weight"] = wt
        torch.manual_seed(0)
        model = rm.CRNN((4, 8, 8), 8, 1)
        opt = torch.optim.SGD(model.parameters(), lr=0.0)
        losses.append(tr.run_epoch(model, opt, crops, cells, np.random.default_rng(2), "cpu", 4))
    torch.manual_seed(0)
    model = rm.CRNN((4, 8, 8), 8, 1)
    model.train()
    order = np.random.default_rng(2).permutation(4).tolist()
    x, targets, lengths = tr.make_batch(crops, [c["text"] for c in cells], order, _after_perm(2, 4))
    lp = torch.log_softmax(model(x), dim=2)
    each = torch.nn.functional.ctc_loss(lp, targets, torch.full((4,), 40), lengths, reduction="none") / lengths
    assert losses[0] == pytest.approx(float(each.mean().detach()), rel=1e-5)
    first = order.index(0)
    assert losses[1] == pytest.approx(float(each[first].detach()), rel=1e-5)


def _after_perm(seed, n):
    rng = np.random.default_rng(seed)
    rng.permutation(n)
    return rng


def test_evaluate_matches_decoding(crops_dir):
    cells = _cells(9)
    crops = tr.load_crops(cells, crops_dir)
    texts = [c["text"] for c in cells]
    torch.manual_seed(1)
    model = rm.CRNN((4, 8, 8), 8, 1)
    model.train()
    cer, batches, preds = tr.evaluate(model, crops, texts, "cpu", 4)
    assert not model.training
    assert [b.shape for b in batches] == [(40, 4, 12), (40, 4, 12), (40, 1, 12)]
    assert all(not b.requires_grad for b in batches)
    with torch.no_grad():
        x, _, _ = tr.make_batch(crops, texts, list(range(9)), None)
        direct = model(x)
    torch.testing.assert_close(torch.cat(batches, dim=1), direct, rtol=1e-5, atol=1e-5)
    assert preds == rm.greedy_decode(direct)
    assert cer == tr.char_error_rate(preds, texts)


def _scripted(monkeypatch, cers):
    calls = iter(cers)
    monkeypatch.setattr(tr, "run_epoch", lambda *a, **k: 1.0)
    real_eval = tr.evaluate

    def fake_eval(model, crops, texts, device, bs):
        _, batches, preds = real_eval(model, crops, texts, device, bs)
        return next(calls, 0.9), batches, preds

    monkeypatch.setattr(tr, "evaluate", fake_eval)


@pytest.mark.parametrize(
    ("cers", "epochs", "best"),
    [
        ([0.5, 0.4, 0.45, 0.46, 0.3], 4, 2),
        ([0.5, 0.5, 0.5], 3, 1),
        ([0.5, 0.4, 0.3, 0.35], 4, 3),
        ([0.9, 0.2, 0.2, 0.1], 4, 4),
        ([0.9, 0.2, 0.3, 0.3, 0.1], 4, 2),
    ],
)
def test_train_stops_early_on_validation_cer(crops_dir, monkeypatch, cers, epochs, best):
    cfg = json.loads(json.dumps(TINY))
    cfg["train"]["max_epochs"] = 4
    _scripted(monkeypatch, cers)
    _, record = tr.train(cfg, 1, _cells(8), _cells(5, 30), crops_dir, "cpu")
    assert record["epochs_run"] == epochs
    assert record["best_epoch"] == best
    assert record["best_val_cer"] == min(cers[:epochs])
    assert [h["epoch"] for h in record["history"]] == list(range(1, epochs + 1))
    assert [h["val_cer"] for h in record["history"]] == cers[:epochs]


def test_train_restores_the_best_weights_and_fits_temperature(crops_dir, monkeypatch):
    snapshots = []
    real_eval = tr.evaluate
    cers = iter([0.3, 0.5, 0.6])

    def fake_eval(model, crops, texts, device, bs):
        snapshots.append({k: v.clone() for k, v in model.state_dict().items()})
        out = real_eval(model, crops, texts, device, bs)
        return next(cers, out[0]), out[1], out[2]

    monkeypatch.setattr(tr, "evaluate", fake_eval)
    model, record = tr.train(TINY, 5, _cells(8), _cells(5, 30), crops_dir, "cpu")
    assert record["best_epoch"] == 1
    assert record["epochs_run"] == 3
    for k, v in model.state_dict().items():
        assert torch.equal(v, snapshots[0][k])
    assert record["temperature"] in tr.TEMPERATURES
    assert record["params"] == sum(p.numel() for p in model.parameters())
    assert record["seed"] == 5
    assert record["device"] == "cpu"
    assert set(record) == {
        "seed",
        "device",
        "epochs_run",
        "best_epoch",
        "best_val_cer",
        "temperature",
        "params",
        "history",
    }


def test_train_is_repeatable(crops_dir):
    a_model, a = tr.train(TINY, 2, _cells(8), _cells(5, 30), crops_dir, "cpu")
    b_model, b = tr.train(TINY, 2, _cells(8), _cells(5, 30), crops_dir, "cpu")
    assert a == b
    for k, v in a_model.state_dict().items():
        assert torch.equal(v, b_model.state_dict()[k])


def _project(root):
    """A tiny project tree with the files main reads."""
    (root / "config").mkdir()
    (root / "config/reader.yaml").write_text(yaml.safe_dump(TINY), encoding="utf-8")
    (root / "data/cells/crops/s44/p010").mkdir(parents=True)
    (root / "data/cells/crops/s44/p012").mkdir(parents=True)
    (root / "data/eval").mkdir(parents=True)
    pages = {"10": "train", "12": "validation", "13": "test"}
    index = []
    for i in range(14):
        page = 10 if i < 10 else (12 if i < 13 else 13)
        cid = f"A|x|{i}|v"
        estado = "verificado A1: dos lectores" if i in (2, 5) else "verificado: suma"
        index.append({"cell_id": cid, "page": page, "box": [0, 0, 1, 1], "value": (i * 37) % 2000, "estado": estado})
        if page in (10, 12):
            name = hashlib.sha256(cid.encode()).hexdigest()[:20]
            Image.fromarray(_number_crop((i * 37) % 2000)).save(root / f"data/cells/crops/s44/p{page:03d}/{name}.png")
    (root / "data/cells/index.jsonl").write_text("\n".join(json.dumps(r) for r in index) + "\n", encoding="utf-8")
    (root / "data/eval/page_split.json").write_text(json.dumps({"pages": pages}), encoding="utf-8")
    (root / "data/cells/crops.sha256").write_text("x\n", encoding="utf-8")
    (root / "data/eval/representative.jsonl").write_text(json.dumps({"cell_id": "A|x|13|v"}) + "\n")
    (root / "data/eval/hard_set.jsonl").write_text(json.dumps({"cell_id": "A|x|13|v"}) + "\n")
    (root / "data/eval/columns_test.jsonl").write_text(json.dumps({"cell_ids": ["A|x|13|v"]}) + "\n")
    (root / "data/eval/columns_validation.jsonl").write_text(json.dumps({"cell_ids": ["A|x|11|v"]}) + "\n")


def _sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_main_writes_weights_and_card(tmp_path, monkeypatch, capsys):
    _project(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert tr.main(["config/reader.yaml", "7", "out/seed7", "cpu"]) == 0
    card = json.loads((tmp_path / "out/seed7/card.json").read_text(encoding="utf-8"))
    weights = tmp_path / "out/seed7/weights.pt"
    state = torch.load(weights, weights_only=True)
    assert set(state) == set(rm.CRNN((4, 8, 8), 8, 1).state_dict())
    assert card["seed"] == 7
    assert card["drop_a1"] is False
    assert card["train_cells"] == 10
    assert card["val_cells"] == 3
    ids = "\n".join(sorted(f"A|x|{i}|v" for i in range(10))).encode()
    assert card["train_ids_sha256"] == hashlib.sha256(ids).hexdigest()
    assert card["val_ids_sha256"] == hashlib.sha256(b"A|x|10|v\nA|x|11|v\nA|x|12|v").hexdigest()
    assert card["index_sha256"] == _sha(tmp_path / "data/cells/index.jsonl")
    assert card["split_sha256"] == _sha(tmp_path / "data/eval/page_split.json")
    assert card["crops_sha256"] == _sha(tmp_path / "data/cells/crops.sha256")
    assert card["config_sha256"] == _sha(tmp_path / "config/reader.yaml")
    assert card["weights_sha256"] == _sha(weights)
    assert card["weights_bytes"] == os.path.getsize(weights)
    assert card["torch"] == torch.__version__
    assert card["wall_seconds"] >= 0
    assert card["epochs_run"] == len(card["history"])
    out = json.loads(capsys.readouterr().out)
    assert out == {k: card[k] for k in ("seed", "best_epoch", "best_val_cer", "temperature")}


def test_main_drop_a1(tmp_path, monkeypatch):
    _project(tmp_path)
    monkeypatch.chdir(tmp_path)
    assert tr.main(["config/reader.yaml", "1", "out/noa1", "cpu", "drop_a1"]) == 0
    card = json.loads((tmp_path / "out/noa1/card.json").read_text(encoding="utf-8"))
    assert card["drop_a1"] is True
    assert card["train_cells"] == 8


def test_main_refuses_an_evaluation_cell_on_a_train_page(tmp_path, monkeypatch):
    _project(tmp_path)
    (tmp_path / "data/eval/hard_set.jsonl").write_text(json.dumps({"cell_id": "A|x|0|v"}) + "\n")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(ValueError, match="page 10 holds hard_set cell"):
        tr.main(["config/reader.yaml", "1", "out/x", "cpu"])
    assert not (tmp_path / "out/x").exists()


def test_main_uses_reader_data_for_the_split(tmp_path, monkeypatch):
    _project(tmp_path)
    monkeypatch.chdir(tmp_path)
    calls = []
    real = rd.load_cells

    def spy(*a, **k):
        calls.append((a[3], k.get("drop_a1", False)))
        return real(*a, **k)

    monkeypatch.setattr(rd, "load_cells", spy)
    tr.main(["config/reader.yaml", "1", "out/y", "cpu"])
    assert calls == [("train", False), ("validation", False)]


def test_train_seeds_numpy_and_torch_from_the_seed(crops_dir, monkeypatch):
    states = []

    def spy(*args, **_kwargs):
        model, rng = args[0], args[4]
        states.append((rng.bit_generator.state, [p.detach().clone() for p in model.parameters()]))
        return 1.0

    monkeypatch.setattr(tr, "run_epoch", spy)
    cfg = json.loads(json.dumps(TINY))
    cfg["train"]["max_epochs"] = 1
    tr.train(cfg, 9, _cells(8), _cells(5, 30), crops_dir, "cpu")
    assert states[0][0] == np.random.default_rng(9).bit_generator.state
    torch.manual_seed(9)
    fresh = rm.CRNN((4, 8, 8), 8, 1)
    assert all(torch.equal(a, b) for a, b in zip(states[0][1], fresh.parameters(), strict=True))
