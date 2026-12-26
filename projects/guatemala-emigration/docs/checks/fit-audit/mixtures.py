"""Check D of RULE.md for the types: Gaussian mixtures of municipalities and latent classes of households.

Usage, from the project root: .venv/bin/python docs/checks/fit-audit/mixtures.py <step> <scratch> <processes>
Steps: muni (diagonal and full mixtures, k = 1 to 9), ari (the 200 bootstrap refits with 5 and with 50 starts),
homes (latent classes, counts rebuilt in memory for the 18 development departments), homes_ari.
"""

import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_name] = "1"

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/fit-audit"]
from families import row, save
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from src import gmm_full_check as full_check
from src import gmm_types as gt
from src import household_types as ht
from src import lca
from src.part4_data import municipal_inputs
from src.predict_base import EARLIER, INPUTS
from src.themes import load_config

LIMIT = 1.0  # RULE.md: units of log-likelihood
SMALLEST = 1e-3  # clarification 1: smallest variance of a genuine type
STARTS = {"diag": 1000, "full": 300}
HOME_STARTS = 200
BASE = (20_261_226,)


def inputs() -> np.ndarray:
    """Return the 11 standardised 2002 inputs of the development municipalities."""
    data, geo = pd.read_csv("data/derived/dataset_dev.csv"), pd.read_csv("data/derived/geo_2002.csv")
    x = municipal_inputs(data, geo, load_config(Path("config/themes.json")), pd.Series(True, index=data.index))
    out: np.ndarray = x[[c for c in INPUTS if c != EARLIER]].to_numpy()
    return out


def spread(m: GaussianMixture) -> float:
    """Return the smallest variance of any type, in any direction."""
    if m.covariance_type == "diag":
        return float(m.covariances_.min())
    return float(min(np.linalg.eigvalsh(c)[0] for c in m.covariances_))


def search(args: tuple[str, int, int, int]) -> list[tuple[float, float, list[int]]]:
    """Fit from many starts, half from k-means and half from random rows; keep likelihood, spread and labels."""
    kind, k, begin, end = args
    x, out = inputs(), []
    for s in range(begin, end):
        m = GaussianMixture(k, covariance_type=kind, reg_covar=1e-6, max_iter=5000, tol=1e-8,
                            init_params=("kmeans", "random_from_data")[s % 2], random_state=s).fit(x)
        out.append((float(m.score(x) * len(x)), spread(m), m.predict(x).tolist()))
    top = sorted((o for o in out if o[1] >= SMALLEST), key=lambda o: -o[0])[:1]
    return top + [max(out, key=lambda o: o[0])]


def muni(scratch: Path, processes: int) -> None:
    """Search better mixtures for k = 1 to 9; redo the choice of k from the best likelihoods."""
    x, rows, bic, sizes, ari = inputs(), [], {"diag": {}, "full": {}}, {}, {}
    published = pd.read_csv("reports/tipos_municipios/seleccion_k.csv").set_index("k")
    with ProcessPoolExecutor(processes) as pool:
        for kind, total in STARTS.items():
            for k in gt.KS:
                seed = gt.child_seed(0, k - 1, len(gt.KS))
                fit = (gt.fit_gmm if kind == "diag" else full_check.fit_full)(x, k, seed, gt.N_INIT)
                old, label = float(fit.score(x) * len(x)), fit.predict(x)
                cuts = np.linspace(0, total, 21).astype(int)
                got = [g for part in pool.map(search, [(kind, k, a, b) for a, b in zip(cuts, cuts[1:], strict=False)])
                       for g in part]
                real = max([(old, spread(fit), label.tolist()), *(g for g in got if g[1] >= SMALLEST)])
                narrow = max((g[0] for g in got), default=old)
                params = fit._n_parameters()  # noqa: SLF001 - scikit-learn's own count
                bic[kind][k] = -2 * real[0] + params * np.log(len(x))
                agree = adjusted_rand_score(label, real[2])
                if kind == "diag":
                    sizes[k], ari[k] = int(np.bincount(real[2], minlength=k).min()), 1.0
                    if k in published.index and abs(published.loc[k, "bic"] - fit.bic(x)) > 1e-6:  # noqa: PLR2004
                        raise ValueError("the published BIC does not come back")
                note = (f"BIC {fit.bic(x):.1f} -> {bic[kind][k]:.1f}; agreement of the types (ARI) {agree:.2f}; smallest "
                        f"variance {real[1]:.4f}")
                if narrow > real[0] + LIMIT:
                    note += f"; degenerate answers below the 0.001 limit score up to {narrow:.1f}"
                rows.append(row(f"GMM-{kind}-k{k}", "docs/results-part3-municipios.md",
                                "src/types_muni.py" if kind == "diag" else "src/gmm_full_check.py",
                                f"scikit-learn GaussianMixture {kind}, best of 20 starts",
                                f"{total} starts (k-means and random rows), tolerance 1e-8", real[0] - old <= LIMIT, note)
                            | {"criterion_published": round(old, 3), "criterion_best": round(real[0], 3)})
                sys.stdout.write(f"{kind} {k} {old:.3f} {real[0]:.3f} {note}\n")
                sys.stdout.flush()
    choice = gt.choose_k(bic["diag"], {k: 1.0 for k in gt.CANDIDATES}, sizes, 15)
    (scratch / "gmm_choice.json").write_text(json.dumps({"rule_without_stability": choice["filas"], "bic": bic}, default=float))
    save(scratch, "muni", rows)


def refit_agreement(args: tuple[int, int]) -> list[float]:
    """Repeat one published bootstrap refit with 5 starts and with 50; return both agreements and the gap."""
    k, b = args
    x = inputs()
    label = gt.fit_gmm(x, k, gt.child_seed(0, k - 1, len(gt.KS)), gt.N_INIT).predict(x)
    seed = gt.child_seed(1, b, gt.N_BOOT)
    r = x[np.random.default_rng(seed).integers(0, len(x), len(x))]
    few, many = gt.fit_gmm(r, k, seed, gt.N_INIT_BOOT), gt.fit_gmm(r, k, seed + 1, 50)
    pair = [float(m.score(r) * len(r)) for m in (few, many)]
    win = many if pair[1] > pair[0] else few
    return [adjusted_rand_score(label, few.predict(x)), adjusted_rand_score(label, win.predict(x)), max(pair) - pair[0]]


def ari(scratch: Path, processes: int) -> None:
    """Redo the stability test of two, three and four types with ten times more starts per refit."""
    published, rows = pd.read_csv("reports/tipos_municipios/seleccion_k.csv").set_index("k"), []
    with ProcessPoolExecutor(processes) as pool:
        for k in (2, 3, 4):
            t = np.array(list(pool.map(refit_agreement, [(k, b) for b in range(gt.N_BOOT)], chunksize=5)))
            few, best = np.median(t[:, 0]), np.median(t[:, 1])
            if abs(few - published.loc[k, "ari_mediana"]) > 1e-9:  # noqa: PLR2004
                raise ValueError("the published stability does not come back")
            over = int((t[:, 2] > LIMIT).sum())
            side = (few >= gt.ARI_MIN) == (best >= gt.ARI_MIN)
            rows.append(row(f"GMM-stability-k{k}", "docs/results-part3-municipios.md", "src/gmm_types.py",
                            "scikit-learn GaussianMixture diag, 200 refits of 5 starts", "50 more starts per refit", over == 0,
                            f"{over} of 200 refits stop more than {LIMIT:.0f} unit short (largest {t[:, 2].max():.1f}); median "
                            f"agreement {few:.3f} -> {best:.3f}; the 0.8 test {'does not change' if side else 'CHANGES'}"))
    save(scratch, "ari", rows)


def home_counts() -> dict[str, np.ndarray]:
    """Rebuild the 192 pattern counts (2008, 2018, and 2008 with listed emigrants only), development departments."""
    import duckdb  # noqa: PLC0415 - only the two household steps need it
    import yaml  # noqa: PLC0415

    from src import rebuild as rb  # noqa: PLC0415

    paths = yaml.safe_load(Path("config/paths.yaml").read_text(encoding="utf-8"))["microdata_2018"]
    codes = sorted(pd.read_csv("data/derived/dataset_dev.csv")["departamento"].unique().tolist())
    dev = ", ".join(str(c) for c in codes)
    con = duckdb.connect()
    con.execute("SET threads = 4")
    rb.load(con, Path(paths["dir"]).expanduser(), Path("data/crosswalk/crosswalk_2018_to_2002.csv"))
    for t in ("p", "h", "m"):  # the four set-aside departments leave before anything is computed
        con.execute(f"DELETE FROM {t} WHERE mun // 100 NOT IN ({dev})")  # noqa: S608 - integers from the study's table
    rb.household_traits(con)
    rb.members_at(con)
    df = rb.pattern_counts(con)
    con.close()
    if set(df["dep"]) != set(codes):
        raise ValueError("not exactly the development departments")
    return {"2008": ht.pattern_counts(df, "2008", set(codes), False), "2018": ht.pattern_counts(df, "2018", set(codes), False),
            "listed": ht.pattern_counts(df, "2008", set(codes), True)}


def em(counts: np.ndarray, k: int, rng: np.random.Generator, pair: tuple | None = None) -> tuple[float, np.ndarray]:
    """Run EM until 200 steps together gain under 0.001 units; return the log-likelihood and the pattern labels."""
    pi, theta = pair or lca.start(ht.LEVELS, k, rng)
    hot = [np.eye(n)[ht.X[:, j]] for j, n in enumerate(ht.LEVELS)]
    total, last = counts.sum(), -np.inf
    for step in range(200_001):
        lj = np.log(pi) + sum(h @ np.log(t).T for h, t in zip(hot, theta, strict=True))
        top = lj.max(axis=1, keepdims=True)
        lse = top[:, 0] + np.log(np.exp(lj - top).sum(axis=1))
        if step % 200 == 0:
            ll = float(counts @ lse)
            if ll - last < 1e-3:  # noqa: PLR2004 - the docstring's rule
                break
            last = ll
        w = counts[:, None] * np.exp(lj - lse[:, None])
        size = w.sum(axis=0)
        pi = np.maximum(size / total, 1e-12)
        theta = [np.maximum((h.T @ w / np.maximum(size, 1e-9)).T, 1e-12) for h in hot]
    return ll, lj.argmax(axis=1)


def home_search(args: tuple[np.ndarray, int, int, int]) -> tuple[float, list[int], int]:
    """Return the best of a run of starts."""
    counts, k, begin, end = args
    got = [em(counts, k, np.random.default_rng([*BASE, k, s])) for s in range(begin, end)]
    top = max(got, key=lambda g: g[0])
    return top[0], top[1].tolist(), len(got)


def homes(scratch: Path, processes: int) -> None:
    """Search better latent class fits for k = 1 to 9 on the three published sets of counts."""
    counts, rows, choices = home_counts(), [], {}
    folder = Path("reports/tipos_hogares")
    shown = {"2008": pd.read_csv(folder / "seleccion_k.csv").set_index("k"),
             "2018": pd.read_csv(folder / "seleccion_k_sin_reconstruccion.csv").set_index("k")}
    with ProcessPoolExecutor(processes) as pool:
        for name, c in counts.items():
            bic, size = {}, {}
            for k in gt.KS if name != "listed" else [3]:
                rng = np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS)))
                old = lca.fit(ht.X, c, ht.LEVELS, k, rng, gt.N_INIT)
                if name in shown and k in shown[name].index and abs(
                        lca.bic(old["ll"], k, ht.LEVELS, c.sum()) - shown[name].loc[k, "bic"]) > 1e-3:  # noqa: PLR2004
                    raise ValueError(f"{name}, {k} classes: the published BIC does not come back")
                label = lca.posterior(ht.X, old["pi"], old["theta"]).argmax(axis=1)
                cuts = np.linspace(0, HOME_STARTS, 21).astype(int)
                got = list(pool.map(home_search, [(c, k, a, b) for a, b in zip(cuts, cuts[1:], strict=False)]))
                got.append((*em(c, k, rng, (old["pi"], old["theta"])), 1))
                polished = got[-1][0]
                top = max(got, key=lambda g: g[0])
                new = np.array(top[1])
                agree = lca.weighted_ari(label, new, c.astype(int))
                bic[k], size[k] = lca.bic(top[0], k, ht.LEVELS, c.sum()), int(np.bincount(new, c, minlength=k).min())
                note = (f"BIC {lca.bic(old['ll'], k, ht.LEVELS, c.sum()):.0f} -> {bic[k]:.0f}; {polished - old['ll']:.1f} of "
                        f"the gap is the published start stopped early; agreement of the types (ARI over households) "
                        f"{agree:.3f}; patterns that change type {pattern_changes(label, new, c)} of {int((c > 0).sum())}")
                rows.append(row(f"LCA-{name}-k{k}", "docs/results-part3-households.md", "src/household_types_run.py",
                                "the study's EM (src/lca.py), best of 20 starts, relative tolerance 1e-8",
                                f"own EM, {HOME_STARTS} starts, stops when 200 steps gain under 0.001",
                                top[0] - old["ll"] <= LIMIT, note)
                            | {"criterion_published": round(old["ll"], 2), "criterion_best": round(top[0], 2)})
                sys.stdout.write(f"{name} {k} {old['ll']:.2f} {top[0]:.2f} {note}\n")
                sys.stdout.flush()
            if name in shown:
                filas = gt.choose_k(bic, shown[name]["ari_mediana"].to_dict(), size, ht.MIN_HOUSEHOLDS)
                choices[name] = {"k": filas["k"], "pasa_bic": {r["k"]: r["pasa_bic"] for r in filas["filas"]},
                                 "published": shown[name]["pasa_bic"].to_dict(),
                                 "pasa_tamano": {r["k"]: r["pasa_tamano"] for r in filas["filas"]}}
    (scratch / "lca_choice.json").write_text(json.dumps(choices, default=str))
    sys.stdout.write(json.dumps(choices, default=str) + "\n")
    save(scratch, "homes", rows)


def pattern_changes(a: np.ndarray, b: np.ndarray, counts: np.ndarray) -> int:
    """Return how many observed patterns change type once the new types are matched to the old ones."""
    from scipy.optimize import linear_sum_assignment  # noqa: PLC0415

    seen = counts > 0
    k = int(max(a.max(), b.max())) + 1
    t = np.zeros((k, k))
    np.add.at(t, (b[seen], a[seen]), counts[seen])
    match = dict(zip(*linear_sum_assignment(-t), strict=True))
    return int(sum(match[int(i)] != j for i, j in zip(b[seen], a[seen], strict=True)))


def home_refit(args: tuple[np.ndarray, int, int]) -> list[float]:
    """Repeat one published bootstrap refit as published and with 25 long runs; return both agreements and the gap."""
    counts, k, b = args
    rng0 = np.random.default_rng(gt.child_seed(3, k - 1, len(gt.KS)))
    main = lca.fit(ht.X, counts, ht.LEVELS, k, rng0, gt.N_INIT)
    label = lca.posterior(ht.X, main["pi"], main["theta"]).argmax(axis=1)
    rng = np.random.default_rng(gt.child_seed(4, b, gt.N_BOOT))
    boot = rng.multinomial(int(counts.sum()), counts / counts.sum()).astype(float)
    old = lca.fit(ht.X, boot, ht.LEVELS, k, rng, gt.N_INIT_BOOT)
    few = lca.posterior(ht.X, old["pi"], old["theta"]).argmax(axis=1)
    got = [em(boot, k, np.random.default_rng([*BASE, b, s])) for s in range(25)]
    got.append(em(boot, k, rng, (old["pi"], old["theta"])))
    top = max(got, key=lambda g: g[0])
    w = counts.astype(int)
    return [lca.weighted_ari(label, few, w), lca.weighted_ari(label, top[1], w), top[0] - old["ll"]]


def homes_ari(scratch: Path, processes: int) -> None:
    """Redo the stability test of three household types with better refits."""
    c = home_counts()["2008"]
    shown = pd.read_csv("reports/tipos_hogares/seleccion_k.csv").set_index("k")
    rows = []
    with ProcessPoolExecutor(processes) as pool:
        for k in (2, 3, 4):
            t = np.array(list(pool.map(home_refit, [(c, k, b) for b in range(gt.N_BOOT)], chunksize=5)))
            few, best = np.median(t[:, 0]), np.median(t[:, 1])
            if abs(few - shown.loc[k, "ari_mediana"]) > 1e-6:  # noqa: PLR2004
                raise ValueError("the published stability does not come back")
            over = int((t[:, 2] > LIMIT).sum())
            side = (few >= gt.ARI_MIN) == (best >= gt.ARI_MIN)
            rows.append(row(f"LCA-stability-k{k}", "docs/results-part3-households.md", "src/household_types.py",
                            "the study's EM, 200 refits of 5 starts", "own EM, 26 long runs per refit", over == 0,
                            f"{over} of 200 refits stop more than {LIMIT:.0f} unit short (largest {t[:, 2].max():.1f}); median "
                            f"agreement {few:.3f} -> {best:.3f}; the 0.8 test {'does not change' if side else 'CHANGES'}"))
    save(scratch, "homes_ari", rows)


if __name__ == "__main__":
    {"muni": muni, "ari": ari, "homes": homes, "homes_ari": homes_ari}[sys.argv[1]](Path(sys.argv[2]), int(sys.argv[3]))
