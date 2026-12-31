"""Plant realistic misreads in the study's 2002 inputs (RULE.md): which cells, which kind, which value.

Values live in a table of 266 development municipalities by 58 census columns. Nothing here fits a model.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from src import dataset
from src.themes import load_config

SEED = 20261230
KINDS = ("digit", "dropped", "row")
WEIGHTS = (0.7, 0.2, 0.1)
RATIOS = ("razon_hombres_mujeres", "tamano_hogar")  # the two inputs that are no part of a whole
TRIES = 60
LONG = Path("data/ine2002/censo2002_municipios_formato_largo.csv")
KEYS = Path("data/crosswalk/filas_2002_a_codigo.csv")


def one_digit(old: str, new: str) -> tuple[int, int] | None:
    """Return (true digit, digit read) when two numbers differ in one digit only, else None."""
    if len(old) != len(new):
        return None
    apart = [(int(a), int(b)) for a, b in zip(old, new, strict=True) if a != b]
    return apart[0] if len(apart) == 1 else None


def confusions() -> np.ndarray:
    """Return how often each true digit (row) was read as each other digit (column): corrected cells and readers."""
    seen = np.zeros((10, 10))
    for name in ("filas", "columnas"):
        for r in pd.read_csv(f"data/ine2002/correcciones_{name}_2002.csv", dtype=str).itertuples():
            pair = one_digit(r.valor, r.valor_anterior)
            if pair:
                seen[pair] += 1
    errors = pd.read_csv("reports/extraction/error_types.csv", comment="#")
    for r in errors[errors["type"].str.startswith("s:")].itertuples():
        seen[int(r.type[2]), int(r.type[4])] += r.n
    return seen


def shares_table(seen: np.ndarray) -> np.ndarray:
    """Return the chance of each digit read, by true digit; one with nothing on record becomes any other digit."""
    table = np.where(seen.sum(axis=1, keepdims=True) > 0, seen, 1 - np.eye(10))
    return table / table.sum(axis=1, keepdims=True)


@dataclass
class Census:
    """The study's inputs: the long table, where each cell sits in it, and what a value may not break."""

    long: pd.DataFrame
    at: np.ndarray  # row of the long table of each cell (municipality by column)
    values: np.ndarray
    columns: list[str]
    groups: dict[tuple[str, int], np.ndarray]  # rows of one department in one table, in page order
    dept: np.ndarray
    parts: dict[int, list[tuple[list[int], int]]]  # column -> the shares it enters: (numerators, denominator)
    themes: dict[str, list[int]]
    rate: pd.DataFrame
    target: pd.DataFrame
    digits: np.ndarray


def census() -> Census:
    """Read the inputs as `src/dataset.py` does, development departments only."""
    long = dataset.load_inputs(LONG, KEYS)
    target = pd.read_csv("data/derived/target_2018_dev.csv")
    munis = np.sort(target["muni_2002"].to_numpy())
    long = long[long["muni_2002"].isin(munis)].reset_index(drop=True)
    config = load_config(Path("config/themes.json"))
    of_theme = {t: sorted({c for v in s["shares"].values() for c in [*v["num"], v["den"]]}) for t, s in config.items()}
    columns = sorted(set().union(*of_theme.values()))
    place = {c: j for j, c in enumerate(columns)}
    name = long["cuadro"].str.lower() + "__" + long["variable"]
    used = name.isin(columns)
    i, j = np.searchsorted(munis, long.loc[used, "muni_2002"]), name[used].map(place).to_numpy()
    at = np.full((len(munis), len(columns)), -1)
    at[i, j] = np.flatnonzero(used)
    if (at < 0).any():
        raise ValueError("an input cell is missing from the long table")
    parts: dict[int, list[tuple[list[int], int]]] = {}
    for spec in config.values():
        for share, v in spec["shares"].items():
            if share not in RATIOS:
                whole = ([place[c] for c in v["num"]], place[v["den"]])
                for c in (*whole[0], whole[1]):
                    parts.setdefault(c, []).append(whole)
    keys = pd.read_csv(KEYS)
    keys = keys[keys["muni_2002"].isin(munis)].sort_values("fila")
    dept = target.set_index("muni_2002").loc[munis, "departamento"].to_numpy()
    groups = {}
    for (name_, _), g in keys.groupby(["cuadro", "departamento"]):
        rows = np.searchsorted(munis, g["muni_2002"])
        groups[(name_.lower(), int(dept[rows[0]]))] = rows
    return Census(
        long, at, long["valor"].to_numpy()[at], columns, groups, dept, parts,
        {t: [place[c] for c in cs] for t, cs in of_theme.items()},
        dataset.earlier_rate(Path("data/ine2002/cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv")),
        target, shares_table(confusions()),
    )


def allowed(c: Census, v: np.ndarray, i: int, j: int) -> bool:
    """Say whether the value at (i, j) leaves no whole at 0 and no part larger than its whole."""
    if v[i, j] < 0:
        return False
    if v[i, j] == 0 and any(j == den for _, den in c.parts.get(j, [])):
        return False
    return all(v[i, num].sum() <= v[i, den] for num, den in c.parts.get(j, []))


def misread(c: Census, v: np.ndarray, i: int, j: int, kind: str, rng: np.random.Generator) -> tuple[float, int] | None:
    """Return a misread of the cell and, for a neighbour's row, that row; None when the kind does not fit it."""
    text = str(int(v[i, j]))
    if kind == "row":
        rows = c.groups[(c.columns[j].split("__")[0], int(c.dept[i]))]
        k = int(np.flatnonzero(rows == i)[0]) + int(rng.choice([-1, 1]))
        return (v[rows[k], j], int(rows[k])) if 0 <= k < len(rows) else None
    p = int(rng.integers(len(text)))
    if kind == "dropped":
        return (float(text[:p] + text[p + 1 :]), -1) if len(text) > 1 else None
    return float(text[:p] + str(rng.choice(10, p=c.digits[int(text[p])])) + text[p + 1 :]), -1


def plant(c: Census, count: int, hidden: bool, rng: np.random.Generator, theme: str = "", kind: str = "") -> np.ndarray:
    """Return the values with about `count` cells misread (fewer when no other cell can take an error)."""
    v, done = c.values.copy(), np.zeros(c.values.shape, dtype=bool)
    cols = np.array(c.themes[theme] if theme else range(len(c.columns)))
    order = rng.permutation(len(v) * len(cols))
    left = count
    for cell in order:
        if left <= 0:
            break
        i, j = int(cell // len(cols)), int(cols[cell % len(cols)])
        if done[i, j]:
            continue
        for _ in range(TRIES):
            what = kind or str(rng.choice(KINDS, p=WEIGHTS))
            got = misread(c, v, i, j, what, rng)
            if got is None or got[0] == v[i, j]:
                continue
            cells = [(i, j)]
            old = v[i, j]
            if hidden:
                peers = np.flatnonzero((c.dept == c.dept[i]) & ~done[:, j])
                peers = peers[peers != i]
                other = got[1] if got[1] >= 0 else (int(rng.choice(peers)) if len(peers) else -1)
                if other < 0 or done[other, j]:
                    continue
                cells.append((other, j))
                v[other, j] -= got[0] - old
            v[i, j] = got[0]
            if all(allowed(c, v, a, b) for a, b in cells):
                for a, b in cells:
                    done[a, b] = True
                left -= len(cells)
                break
            v[i, j] = old
            if hidden:
                v[other, j] += got[0] - old
    return v


def table(c: Census, values: np.ndarray) -> pd.DataFrame:
    """Return the development dataset that `src/dataset.py` builds from the long table with these values in it."""
    long = c.long.copy()
    column = long["valor"].to_numpy().copy()
    column[c.at] = values
    long["valor"] = column
    return dataset.build(dataset.to_wide(long), c.rate, c.target)


def stream(arm: str, count: int, repeat: int) -> np.random.Generator:
    """Return the random numbers of one planted set."""
    return np.random.default_rng(np.random.SeedSequence([SEED, *arm.encode(), count, repeat]))
