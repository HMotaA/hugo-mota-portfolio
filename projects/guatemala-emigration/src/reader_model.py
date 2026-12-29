"""M2 T-203: the reader network, its best-path decoder, sequence probability and text parser."""

from __future__ import annotations

import re

import torch
from torch import nn

ALPHABET = "0123456789,"
BLANK = 0
NUMBER = re.compile(r"[0-9]{1,3}(,[0-9]{3})*")


class CRNN(nn.Module):
    """Three conv blocks, a two-layer bidirectional LSTM and a per-column classifier over blank plus ALPHABET."""

    def __init__(self, channels: tuple[int, int, int] = (32, 64, 128), hidden: int = 128, layers: int = 2) -> None:
        """Build the layers for 1 x 32 x 160 inputs; the output has 40 time steps."""
        super().__init__()
        c1, c2, c3 = channels
        self.conv = nn.Sequential(
            nn.Conv2d(1, c1, 3, padding=1),
            nn.BatchNorm2d(c1),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(c1, c2, 3, padding=1),
            nn.BatchNorm2d(c2),
            nn.ReLU(),
            nn.MaxPool2d(2, 2),
            nn.Conv2d(c2, c3, 3, padding=1),
            nn.BatchNorm2d(c3),
            nn.ReLU(),
            nn.MaxPool2d((2, 1), (2, 1)),
        )
        self.rnn = nn.LSTM(c3 * 4, hidden, num_layers=layers, bidirectional=True)
        self.head = nn.Linear(2 * hidden, len(ALPHABET) + 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """Return logits of shape (40, batch, 12) for inputs of shape (batch, 1, 32, 160)."""
        f = self.conv(x)  # (batch, c3, 4, 40)
        b, c, h, w = f.shape
        seq = f.permute(3, 0, 1, 2).reshape(w, b, c * h)  # (40, batch, c3 * 4): one step per image column group
        out, _ = self.rnn(seq)
        logits: torch.Tensor = self.head(out)
        return logits


def greedy_decode(logits: torch.Tensor) -> list[str]:
    """Return the best-path text per batch item: argmax per step, repeats merged, blanks dropped."""
    best = logits.argmax(dim=2).T.tolist()  # one list of class ids per batch item
    texts: list[str] = []
    for path in best:
        chars: list[str] = []
        prev = BLANK
        for k in path:
            if k not in (prev, BLANK):
                chars.append(ALPHABET[k - 1])
            prev = k  # always, also for a blank
        texts.append("".join(chars))
    return texts


def sequence_prob(logits: torch.Tensor, texts: list[str], temperature: float = 1.0) -> list[float]:
    """Return P(text | crop) per item: exp of minus the CTC loss of the text at the given temperature."""
    if temperature <= 0:
        raise ValueError(f"temperature must be positive, got {temperature}")
    log_probs = torch.log_softmax(logits.detach().float() / temperature, dim=2)
    steps, batch = log_probs.shape[0], log_probs.shape[1]
    if len(texts) != batch:
        raise ValueError(f"got {len(texts)} texts for a batch of {batch}")
    targets = torch.tensor([ALPHABET.index(ch) + 1 for t in texts for ch in t], dtype=torch.long)
    lengths = torch.tensor([len(t) for t in texts], dtype=torch.long)
    loss = nn.functional.ctc_loss(
        log_probs.cpu(),
        targets,
        torch.full((batch,), steps, dtype=torch.long),
        lengths,
        blank=BLANK,
        reduction="none",
        zero_infinity=False,
    )
    return [float(torch.exp(-v)) for v in loss]


def text_value(text: str) -> int | None:
    """Return the integer a printed text stands for, or None unless it is digits grouped by commas."""
    if not NUMBER.fullmatch(text):
        return None
    return int(text.replace(",", ""))
