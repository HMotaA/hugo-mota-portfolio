"""B-049: resumable, parallel stability refits of the spatial sensitivity."""

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from src import part2 as p2
from src import spatial as sp
from src.rlog import RError
from src.run_inputs import guard
from src.themes import load_config

N_MODELS = 10
MIN_ARGS = 7


def job_path(work: Path, grafo: str, modelo: str, k: int) -> Path:
    """Return the result file of one refit, work/grafo/modelo/kkk.csv (a failure uses the suffix .fail)."""
    return work / grafo / modelo / f"{k:03d}.csv"


def run_job(frame: pd.DataFrame, drop: tuple[int, ...], grafo: str, nb_csv: Path, modelo: str, terms: list[str],  # noqa: PLR0913 - one run's inputs, passed explicitly
            k: int, r_script: Path, work: Path) -> Path:
    """Fit one refit without the drop departments unless its .csv or .fail exists; write a part file, then rename."""
    out = job_path(work, grafo, modelo, k)
    fail = out.with_suffix(".fail")
    if out.exists():
        return out
    if fail.exists():
        return fail
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        t = sp.run_r(r_script, "sens", frame[~frame["departamento"].isin(drop)], nb_csv, terms, modelo)
    except RError as e:
        part = fail.with_name(f"{k:03d}.part.fail")
        part.write_text(str(e.stderr or e), encoding="utf-8")
        os.replace(part, fail)
        return fail
    part = out.with_name(f"{k:03d}.part.csv")
    t.assign(k=k).to_csv(part, index=False)
    os.replace(part, out)
    return out


def run_all(frame: pd.DataFrame, drops: list[tuple[int, ...]], graphs: dict[str, Path],  # noqa: PLR0913 - one run's inputs, passed explicitly
            specs: list[tuple[str, list[str]]], r_script: Path, work: Path, workers: int) -> list[Path]:
    """Every (graph, model, subset) refit, in that order; workers > 1 runs them in a thread pool of that size."""
    if workers < 1:
        raise ValueError("workers must be at least 1")
    jobs = [(g, nb, m, terms, k, drop) for g, nb in graphs.items() for m, terms in specs
            for k, drop in enumerate(drops)]
    if workers == 1:
        return [run_job(frame, drop, g, nb, m, terms, k, r_script, work) for g, nb, m, terms, k, drop in jobs]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda j: run_job(frame, j[5], j[0], j[1], j[2], j[3], j[4], r_script, work), jobs))


def main(argv: list[str]) -> int:
    """CLI: dataset_csv geo_csv themes_json r_script work_dir workers grafo=neighbours_csv [more grafo=...]."""
    if len(argv) < MIN_ARGS:
        raise ValueError("need at least 7 arguments")
    data_csv, geo_csv, themes_json, r_script, work_dir, workers = argv[:6]
    graphs: dict[str, Path] = {}
    for arg in argv[6:]:
        name, sep, path = arg.partition("=")
        if not sep or not name or not path:
            raise ValueError(f"bad graph argument: {arg!r}")
        if name in graphs:
            raise ValueError(f"repeated graph name: {name!r}")
        graphs[name] = Path(path)
    frame = p2.model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)))
    drops = p2.subsets(sorted(frame["departamento"].unique().tolist()), p2.N_SUB, p2.DROP, p2.SEED)
    os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
    for g, nb in graphs.items():
        given = {"frame": frame, "neighbours": nb, "r_script": Path(r_script), "subsets": drops}
        guard(Path(work_dir), f"{g}/*/*.*", f"{g}.inputs.json", **given)
    paths = run_all(frame, drops, graphs, p2.model_specs()[:N_MODELS], Path(r_script), Path(work_dir),
                    int(workers))
    print(json.dumps({"ajustes": len(paths), "fallidos": sum(p.suffix == ".fail" for p in paths)}))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
