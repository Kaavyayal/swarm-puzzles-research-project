"""Controlled sweeps: change one knob, hold the rest, record solver effort. Nothing is filtered by band."""
from __future__ import annotations

import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

from .generator import Q_QUIET, GenerationError, generate
from .hardness import BANDS, measure, solve_fresh

BASE = dict(n=200, ratio=4.4, rho=0.30, q=Q_QUIET)
SWEEPS = {
    "n": [20, 40, 60, 80, 100, 150, 200, 250, 300, 350, 400],
    "ratio": [4.4, 4.6, 5.0, 6.0, 8.0, 10.0],
    "rho": [0.1, 0.3, 0.5, 0.7, 1.0],
    "q": [Q_QUIET, 0.8, 1.0],
}
SEEDS = 15


def majority_vote(clauses: list[list[int]], n: int) -> list[int]:
    """Set each variable to the sign it shows most often. This is the cheap attack on naive planting."""
    c = Counter()
    for cl in clauses:
        for l in cl:
            c[abs(l)] += 1 if l > 0 else -1
    return [int(c[i] > 0) for i in range(1, n + 1)]


def _cell(job: tuple) -> dict:
    sweep, cfg, i = job
    rec = dict(sweep=sweep, **cfg, i=i)
    try:
        p = generate(cfg["n"], cfg["ratio"], cfg["rho"], 3, f"sweep-{i}", q=cfg["q"])
    except GenerationError as e:
        return {**rec, "status": e.reason}
    h = measure(p.clauses, p.n, p.seed)
    mv = majority_vote(p.clauses, p.n)
    return {**rec, "status": "ok", "conflicts": h["conflicts"], "median_conflicts": h["median_conflicts"],
            "decisions": h["decisions"], "seconds": h["seconds"], "repairs": p.stats["repair_clauses"],
            "majority_bits_right": sum(a == b for a, b in zip(mv, p.solution)) / p.n}


def _small(job: tuple) -> dict:
    n, ratio, rho, i = job
    try:
        p = generate(n, ratio, rho, 3, f"small-{i}")
    except GenerationError as e:
        return dict(n=n, ratio=ratio, rho=rho, i=i, status=e.reason)
    return dict(n=n, ratio=ratio, rho=rho, i=i, status="ok", conflicts=solve_fresh(p.clauses)["conflicts"])


def run(workers: int = 8) -> None:
    jobs = [(name, {**BASE, name: v}, i) for name, vs in SWEEPS.items() for v in vs for i in range(SEEDS)]
    # Can the recommended 20-60 variable range reach the medium band at all? 4,000 candidates at n = 60.
    small = [(60, r, rho, i) for r in (4.4, 4.6) for rho in (0.3, 1.0) for i in range(1000)]
    with Pool(workers) as pool:
        rows = pool.map(_cell, jobs, chunksize=1)
        tiny = pool.map(_small, small, chunksize=20)
    Path("results/sweeps.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    ok = [r["conflicts"] for r in tiny if r["status"] == "ok"]
    summary = dict(n=60, candidates=len(tiny), unique=len(ok), max_conflicts=max(ok),
                   in_medium=sum(c >= BANDS["medium"][0] for c in ok),
                   conflicts_sorted_top10=sorted(ok)[-10:])
    Path("results/n60_search.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(summary)
