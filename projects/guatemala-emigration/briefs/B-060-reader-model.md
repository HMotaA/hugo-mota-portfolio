# Brief B-060: the reader network, its decoder and its confidence (spec brief, algorithm given in full)

## Goal
Create `src/reader_model.py` with the constants, the class and the 3 functions below. The tests in
`tests/test_reader_model.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_reader_model.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`, `extraction/`, `contracts/`** or any
  other file in `src/`.
- **Never train the network or load real crops**; the tests use small random tensors on the CPU.

## Context
M2 T-203. A small convolutional-recurrent network (CRNN) reads one cell crop of the scanned 2002 report, prepared as
a 1 x 32 x 160 array, and outputs per-column scores over 12 classes: the CTC blank (class 0) and the 11 symbols
"0123456789," (classes 1 to 11). This module holds the network, the best-path decoder, the probability of a text
under the network (used later as its confidence) and the parser from printed text to an integer.

## What you import
`from __future__ import annotations` (first), `re`, `torch`, `from torch import nn`. Nothing else.

## Constants (copy exactly)
```python
ALPHABET = "0123456789,"
BLANK = 0
NUMBER = re.compile(r"[0-9]{1,3}(,[0-9]{3})*")
```

## The class (exact signatures and docstrings)

```python
class CRNN(nn.Module):
    """Three conv blocks, a two-layer bidirectional LSTM and a per-column classifier over blank plus ALPHABET."""

    def __init__(self, channels: tuple[int, int, int] = (32, 64, 128), hidden: int = 128, layers: int = 2) -> None:
        """Build the layers for 1 x 32 x 160 inputs; the output has 40 time steps."""

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Return logits of shape (40, batch, 12) for inputs of shape (batch, 1, 32, 160)."""
```
`__init__`: call `super().__init__()`, then `c1, c2, c3 = channels` and build exactly these attributes, in this order:
```
self.conv = nn.Sequential(
    nn.Conv2d(1, c1, 3, padding=1), nn.BatchNorm2d(c1), nn.ReLU(), nn.MaxPool2d(2, 2),
    nn.Conv2d(c1, c2, 3, padding=1), nn.BatchNorm2d(c2), nn.ReLU(), nn.MaxPool2d(2, 2),
    nn.Conv2d(c2, c3, 3, padding=1), nn.BatchNorm2d(c3), nn.ReLU(), nn.MaxPool2d((2, 1), (2, 1)),
)
self.rnn = nn.LSTM(c3 * 4, hidden, num_layers=layers, bidirectional=True)
self.head = nn.Linear(2 * hidden, len(ALPHABET) + 1)
```
`forward`:
```
f = self.conv(x)                       # (batch, c3, 4, 40)
b, c, h, w = f.shape
seq = f.permute(3, 0, 1, 2).reshape(w, b, c * h)   # (40, batch, c3 * 4): one step per image column group
out, _ = self.rnn(seq)
logits: torch.Tensor = self.head(out)
return logits
```

## Functions (exact signatures and docstrings)

```python
def greedy_decode(logits: torch.Tensor) -> list[str]:
    """Return the best-path text per batch item: argmax per step, repeats merged, blanks dropped."""
```
```
best = logits.argmax(dim=2).T.tolist()        # one list of class ids per batch item
for each path: walk it with prev = BLANK; for each class k: if k not in (prev, BLANK): add ALPHABET[k - 1];
               then prev = k (always, also for a blank)
return the texts in batch order
```

```python
def sequence_prob(logits: torch.Tensor, texts: list[str], temperature: float = 1.0) -> list[float]:
    """Return P(text | crop) per item: exp of minus the CTC loss of the text at the given temperature."""
```
```
if temperature <= 0: raise ValueError(f"temperature must be positive, got {temperature}")
log_probs = torch.log_softmax(logits.detach().float() / temperature, dim=2)
steps, batch = log_probs.shape[0], log_probs.shape[1]
if len(texts) != batch: raise ValueError(f"got {len(texts)} texts for a batch of {batch}")
targets = torch.tensor([ALPHABET.index(ch) + 1 for t in texts for ch in t], dtype=torch.long)
lengths = torch.tensor([len(t) for t in texts], dtype=torch.long)
loss = nn.functional.ctc_loss(log_probs.cpu(), targets, torch.full((batch,), steps, dtype=torch.long), lengths,
                              blank=BLANK, reduction="none", zero_infinity=False)
return [float(torch.exp(-v)) for v in loss]
```

```python
def text_value(text: str) -> int | None:
    """Return the integer a printed text stands for, or None unless it is digits grouped by commas."""
```
`if not NUMBER.fullmatch(text): return None`; else `return int(text.replace(",", ""))`.

## Known pitfalls
- The last pooling is `(2, 1)`: it halves the height only, so 160 columns become 40 time steps.
- `permute(3, 0, 1, 2)` puts the width first: the time axis is the image's left-to-right order.
- `greedy_decode` sets `prev = k` after every step, blanks included, so "1, blank, 1" decodes to "11".
- Use `.detach()` in `sequence_prob` (the logits may carry gradients) and `fullmatch`, not `match`.
- The regex uses `[0-9]`, never `\d` (`\d` also matches full-width digits).

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits with the
  edit tool. If the file lacks its final newline, add it with the edit tool, never with a shell command.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/reader_model.py`. No other file. Type hints and a one-line docstring on every function and method
  (the docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/reader_model.py && .venv/bin/python -m ruff check src/reader_model.py tests/test_reader_model.py && .venv/bin/python -m mypy src/reader_model.py && .venv/bin/python -m pytest -q tests/test_reader_model.py tests/test_src_hygiene.py`
