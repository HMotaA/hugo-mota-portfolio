"""fit_crop shared by the re-read scripts."""
import numpy as np
from PIL import Image

H_ROWS, W_COLS = 64, 150


def fit_crop(im, b):
    """Cell crop scaled down to fit the 64x150 canvas, right-aligned."""
    W, H = im.size
    c = im.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H))).convert("L")
    f = min(1.0, W_COLS / c.width, H_ROWS / c.height)
    c = np.asarray(c.resize((max(1, round(c.width * f)), max(1, round(c.height * f))), Image.LANCZOS))
    out = np.full((H_ROWS, W_COLS), 255, np.uint8)
    top = (H_ROWS - c.shape[0]) // 2
    out[top:top + c.shape[0], W_COLS - c.shape[1]:] = c
    return out


