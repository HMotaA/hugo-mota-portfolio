"""The mixed models of check A (RULE.md): data, terms and published estimate, built by the study's own code."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

# ruff: noqa: E402, PLC0415

import json
from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

sys.path[:0] = [".", "docs/checks/urban-shape"]
from src import part2
from src import predict_base as pb
from src.themes import load_config

DEV, GEO = Path("data/derived/dataset_dev.csv"), Path("data/derived/geo_2002.csv")
GRAPHS = {"delaunay": "data/derived/vecinos_2002.csv", "knn5": "data/derived/vecinos_knn5_dev.csv"}
HISTORY = Path.home() / "gtm-work" / "municipal-history"
CHECKS = Path("docs/checks")
KEY = ["modelo", "termino"]


def has_history() -> bool:
    """Say if the municipal-history table is on this computer: it comes from the 2018 microdata, not from a clone."""
    if (HISTORY / "municipal_history.csv").exists():
        return True
    sys.stderr.write(f"municipal-history fits left out: no {HISTORY} (needs INE's 2018 microdata)\n")
    return False


@dataclass
class Job:
    """One published mixed model."""

    id: str
    doc: str
    script: str
    data: pd.DataFrame  # muni_2002, departamento, y, n and the terms
    terms: list[str]
    form: str = "plain"
    family: str = "binomial"
    graph: str = ""  # a file with muni_a, muni_b, km
    published: dict[str, float] = field(default_factory=dict)  # term -> published estimate
    test: pd.DataFrame | None = None  # held-out rows with the terms, y, n and the published prediction `pred`
    main: bool = True


def tables() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Return the development table, the distances and the theme configuration."""
    return pd.read_csv(DEV), pd.read_csv(GEO), load_config(Path("config/themes.json"))


def theme_specs() -> dict[str, list[str]]:
    """Return the ten theme models."""
    return dict(part2.model_specs()[:10])


def first(model: str, term: str) -> list[str]:
    """Return a theme model's terms with one of them first (its slope is the one that may differ)."""
    return [term, *(t for t in theme_specs()[model] if t != term)]


def published(path: str | Path, column: str = "estimado", **where: str) -> dict[tuple[str, str], float]:
    """Return a published table's estimates by model and term."""
    t = pd.read_csv(path)
    for k, v in where.items():
        t = t[t[k] == v]
    return dict(zip(zip(t["modelo"], t["termino"], strict=True), t[column], strict=True))


def own(pub: dict[tuple[str, str], float], model: str) -> dict[str, float]:
    """Return the published estimates of one model."""
    return {t: v for (m, t), v in pub.items() if m == model}


def part2_jobs(frame: pd.DataFrame) -> Iterator[Job]:
    """Theme models, their slopes by department, the all-themes model and the models with a map term."""
    doc = "docs/results-part2.md"
    pub = published("reports/part2_models.csv")
    for name, terms in part2.model_specs():
        yield Job(f"P2-theme-{name}", doc, "src/glmm.R", frame, terms, published=own(pub, name))
    pub = published(CHECKS / "cluster-intervals/part2_departments.csv", "pendiente_aleatoria")
    for (m, t), v in pub.items():
        if t != part2.EARLIER:
            yield Job(
                f"CI-slope-{t}",
                "docs/results-part2.md",
                "docs/checks/cluster-intervals/slopes.R",
                frame,
                first(m, t),
                "slope_first",
                published={t: v},
            )
    yield Job("P2-allthemes", doc, "src/spatial.R", frame, pb.INPUTS)
    for g, path in GRAPHS.items():
        folder = "reports/espacial" if g == "delaunay" else "reports/espacial_knn5"
        pub = published(f"{folder}/sensibilidad_espacial.csv")
        for name, terms in theme_specs().items():
            yield Job(
                f"P2-map-{g}-{name}",
                doc,
                "src/spatial.R",
                frame,
                terms,
                "spatial",
                graph=path,
                published=own(pub, name),
            )


def fold_jobs(  # noqa: PLR0913 - one published run's inputs
    data: pd.DataFrame,
    geo: pd.DataFrame,
    config: dict,
    prefix: str,
    hist: pd.DataFrame | None = None,
    pred: pd.DataFrame | None = None,
) -> Iterator[Job]:
    """Prediction model (c) on the 18 folds, with municipal history added when given."""
    doc = "docs/results-prediction.md" if hist is None else "docs/checks/municipal-history/README.md"
    for g in sorted(data["departamento"].unique()):
        tr, te = pb.fold_frames(data, geo, config, g)
        cols = list(pb.INPUTS)
        if hist is not None:
            tr, te = (f.merge(hist, on="muni_2002", how="left", validate="one_to_one") for f in (tr, te))
            cols.append("hist")
        xtr, xte = pb.standardise(tr, te, cols)
        a = tr[["muni_2002", "departamento", "y", "n"]].join(pd.DataFrame(xtr, columns=cols))
        b = te[["muni_2002", "departamento", "y", "n"]].join(pd.DataFrame(xte, columns=cols))
        if pred is not None:
            b["pred"] = b["muni_2002"].map(pred[pred["departamento"] == g].set_index("muni_2002")["pred"])
        yield Job(f"{prefix}-{g:02d}", doc, "src/glmm_pred.R", a, cols, "spatial", graph=GRAPHS["delaunay"], test=b)


def sensitivity_jobs(data: pd.DataFrame, geo: pd.DataFrame, config: dict) -> Iterator[Job]:
    """Theme models and prediction folds of the three sensitivity runs."""
    from src.sensitivity import variants

    parents = set(pd.read_csv("data/crosswalk/crosswalk_2018_to_2002.csv")["cod_padre_2018"])
    runs = variants(data, parents)
    runs.pop("base")
    for run, d in runs.items():
        frame = part2.model_frame(d, geo, config)
        pub = published("reports/sensibilidad/modelos_tema.csv", corrida=run)
        for name, terms in part2.model_specs():
            yield Job(
                f"SENS-{run}-theme-{name}",
                "docs/results-part2.md",
                "src/glmm.R (src/sensitivity.py)",
                frame,
                terms,
                published=own(pub, name),
            )
    for run, d in runs.items():
        for j in fold_jobs(d, geo, config, f"SENS-{run}-c-fold"):
            j.main = False
            yield j


def people_jobs(frame: pd.DataFrame, data: pd.DataFrame) -> Iterator[Job]:
    """Emigrants per person: Poisson and negative binomial models, slopes, map terms and other bases."""
    here, doc = CHECKS / "people-target", "docs/checks/people-target/README.md"
    script = "docs/checks/people-target/addendum.R"
    at = data.set_index("muni_2002")
    count = frame["muni_2002"].map(at["emigrantes_2008_2018"])

    def on(base: str) -> pd.DataFrame:
        return frame.assign(y=count, n=frame["muni_2002"].map(at[base]))

    people = on("a1__poblacion_total")
    pub = published(here / "people_target.csv")
    slope = published(here / "addendum_slope.csv")
    nb, nbs = published(here / "addendum_nb.csv"), published(here / "addendum_nb.csv", "pendiente_aleatoria")
    for name, terms in theme_specs().items():
        yield Job(
            f"PT-poisson-{name}",
            doc,
            "docs/checks/people-target/people.R",
            people,
            terms,
            family="poisson",
            published=own(pub, name),
        )
        yield Job(f"PT-nb-{name}", doc, script, people, terms, family="nb", published=own(nb, name))
    for m, t in slope:
        if t != part2.EARLIER:
            yield Job(f"PT-slope-{t}", doc, script, people, first(m, t), "slope", "poisson", published={t: slope[m, t]})
            yield Job(f"PT-nb-slope-{t}", doc, script, people, first(m, t), "slope", "nb", published={t: nbs[m, t]})
    for g, path in GRAPHS.items():
        pub = published(here / "addendum_spatial.csv", grafo=g)
        for name, terms in theme_specs().items():
            yield Job(f"PT-map-{g}-{name}", doc, script, people, terms, "spatial", "poisson", path, own(pub, name))
    growth = pd.read_csv("data/crosswalk/growth_check.csv", usecols=["code", "g"]).set_index("code")["g"]
    base = pd.read_csv(here / "addendum_base.csv")
    for run, col, extra in (
        ("hogares 2002", "b1__total_hogares", []),
        ("hogares 2018", "hogares", []),
        ("personas 2002 + crecimiento", "a1__poblacion_total", ["crecimiento"]),
    ):
        f = on(col).assign(crecimiento=np.log(frame["muni_2002"].map(growth)))
        t = base[base["corrida"] == run]
        same = t[t["forma"] == "misma pendiente"]
        for name, terms in theme_specs().items():
            mine = same[(same["modelo"] == name)]
            yield Job(
                f"PT-base-{run.replace(' ', '_')}-{name}",
                doc,
                script,
                f,
                terms + extra,
                family="poisson",
                published=dict(zip(mine["termino"], mine["estimado"], strict=True)),
                main=name == "Urban",
            )
        mine = t[t["forma"] != "misma pendiente"]
        yield Job(
            f"PT-base-{run.replace(' ', '_')}-slope-Urban",
            doc,
            script,
            f,
            first("Urban", "Urban__urbana") + extra,
            "slope",
            "poisson",
            published=dict(zip(mine["termino"], mine["estimado"], strict=True)),
        )


def history_jobs(data: pd.DataFrame, geo: pd.DataFrame, config: dict, frame: pd.DataFrame) -> Iterator[Job]:
    """Municipal history: six associations in three versions, four spreads of reporting, and (c+h) on 18 folds."""
    sys.path[:0] = ["docs/checks/municipal-history", "docs/checks/cluster-intervals"]
    import associate as a
    import common as c

    doc, here = "docs/checks/municipal-history/README.md", CHECKS / "municipal-history"
    for v in c.VERSIONS:
        f, _ = a.add_history(frame, c.with_history(c.counts(v)))
        pub = published(here / "associations.csv", "estimate", version=v)
        for name, terms in a.SPECS:
            script = "src/glmm.R;docs/checks/municipal-history/associate.py"
            yield Job(f"MH-{v}-{name}", doc, script, f, terms, published=own(pub, name))
    q = pd.read_csv(HISTORY / "quality.csv")
    pairs = {
        "listing": ("visible", "declaring"),
        "declaring": ("remit_declaring", "remit"),
        "emigrants_unlisted": ("unlisted", "told"),
        "emigrants_undated": ("undated", "told"),
    }
    for name, (k, n) in pairs.items():
        t = q[["muni_2002", "departamento"]].assign(y=q[k], n=q[n])
        yield Job(f"MH-quality-{name}", doc, "docs/checks/municipal-history/quality.R", t[t["n"] > 0], [])
    folds = sorted((HISTORY / "folds").glob("c_??_h.csv"))
    pred = pd.concat([pd.read_csv(p) for p in folds], ignore_index=True)
    hist = c.with_history(c.counts("any"))[["muni_2002", c.HIST]]
    yield from fold_jobs(data, geo, config, "MH-c+h-fold", hist, pred)


def shape_jobs(scratch: Path) -> Iterator[Job]:
    """Yield the five tests of urban-shape and their versions with a map term."""
    import run as us
    import shape_lib as sl

    doc = "docs/checks/urban-shape/README.md"
    f, tests, _ = sl.new_tests(sl.load_inputs())
    pub = pd.read_csv(CHECKS / "urban-shape/results.csv").set_index("test")
    for t in tests:
        sub, terms = sl.test_frame(f, t)
        sub = sub.copy()
        yield Job(
            f"US-{t.name}",
            doc,
            "docs/checks/urban-shape/extra.R",
            sub,
            terms,
            published={terms[0]: pub.loc[t.name, "estimate"] / t.scale},
        )
        path = scratch / f"edges_{t.name}.csv"
        us.edges_for(sub, bool(t.rows.all())).to_csv(path, index=False)
        yield Job(
            f"US-map-{t.name}",
            doc,
            "docs/checks/urban-shape/extra.R",
            sub,
            terms,
            "spatial",
            graph=str(path),
            published={terms[0]: pub.loc[t.name, "spatial_estimate"] / t.scale},
        )


def all_jobs(scratch: Path) -> list[Job]:
    """Return every job, the quick and headline ones first."""
    data, geo, config = tables()
    frame = part2.model_frame(data, geo, config)
    pred = pd.read_csv("reports/prediccion/predicciones.csv")
    jobs = [
        *part2_jobs(frame),
        *fold_jobs(data, geo, config, "PRED-c-fold", pred=pred[pred["modelo"] == "c"]),
        *people_jobs(frame, data),
        *(history_jobs(data, geo, config, frame) if has_history() else ()),
        *shape_jobs(scratch),
        *sensitivity_jobs(data, geo, config),
    ]
    xtr = frame[["muni_2002", "departamento", "y", "n"]].join(frame[pb.INPUTS])
    jobs.append(
        Job(
            "STEP9-c-training",
            "docs/results-prediction.md",
            "src/glmm_pred.R (src/step9.py)",
            xtr,
            pb.INPUTS,
            "spatial",
            graph=GRAPHS["delaunay"],
        )
    )
    if len({j.id for j in jobs}) != len(jobs):
        raise ValueError("two jobs share an id")
    # maps are slow in mgcv; the sensitivity folds publish only a summary: last
    order = sorted(jobs, key=lambda j: (not j.main, j.form == "spatial"))
    return order


if __name__ == "__main__":
    found = all_jobs(Path(sys.argv[1]))
    sys.stdout.write(
        json.dumps({"jobs": len(found), "with a map term": sum(j.form == "spatial" for j in found)}) + "\n"
    )
