"""Solver-effort hardness.

Primary metric: conflicts of Glucose 4.1 on a fresh run over the complete puzzle. The solver is
deterministic, so what varies is the presentation of the formula. We therefore also run five
"scrambles" (variables renamed, polarities flipped, clauses and literals reordered). A scramble is
logically the same puzzle, so the spread across scrambles is measurement noise.
"""
from __future__ import annotations

import math
import platform
import random
import statistics
import subprocess
import time
from importlib.metadata import version

from pysat.solvers import Solver

from .cnf import Clause

BANDS = {"easy": (0, 99), "medium": (1_000, 9_999), "hard": (100_000, 999_999)}
PRIMARY = "glucose4"
CONFLICT_CAP = 1_000_000     # the hard band ends at 999,999, so a capped run is out of band anyway
N_SCRAMBLES = 5


def in_band(conflicts: float, level: str) -> bool:
    lo, hi = BANDS[level]
    return lo <= conflicts <= hi


def H(conflicts: float) -> float:
    return math.log10(1 + conflicts)


def solve_fresh(clauses: list[Clause], solver: str = PRIMARY, cap: int = CONFLICT_CAP) -> dict:
    """One solve from scratch. Only the published clauses go in: no blocking clause, no hints."""
    with Solver(name=solver, bootstrap_with=clauses) as s:
        t = time.perf_counter()
        if solver.startswith("cadical"):      # PySAT's CaDiCaL binding has no conflict budget
            res = s.solve()
        else:
            s.conf_budget(cap)
            res = s.solve_limited()
        dt = time.perf_counter() - t
        st = s.accum_stats()
    return dict(solver=solver, result={True: "SAT", False: "UNSAT", None: "TIMEOUT"}[res],
                conflicts=st["conflicts"], decisions=st["decisions"],
                propagations=st["propagations"], seconds=dt)


def scramble(clauses: list[Clause], n: int, rng: random.Random) -> list[Clause]:
    perm = list(range(1, n + 1))
    rng.shuffle(perm)
    flip = [rng.choice((1, -1)) for _ in range(n)]
    out = [[(1 if l > 0 else -1) * flip[abs(l) - 1] * perm[abs(l) - 1] for l in c] for c in clauses]
    for c in out:
        rng.shuffle(c)
    rng.shuffle(out)
    return out


def measure(clauses: list[Clause], n: int, seed: str, level: str | None = None) -> dict:
    """Fresh run plus scrambles. With `level`, skip scrambles if the fresh run is already outside it."""
    run = solve_fresh(clauses)
    out = dict(run, H=H(run["conflicts"]), scramble_seed=seed)
    if level and not in_band(run["conflicts"], level):
        return out
    rng = random.Random(f"scramble|{seed}")
    runs = [solve_fresh(scramble(clauses, n, rng))["conflicts"] for _ in range(N_SCRAMBLES)]
    out.update(scramble_conflicts=runs, median_conflicts=statistics.median([run["conflicts"], *runs]))
    return out


def environment() -> dict:
    try:
        cpu = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True,
                             text=True).stdout.strip()
    except OSError:
        cpu = ""
    return dict(solver="Glucose 4.1 (PySAT name 'glucose4')",
                config=f"PySAT defaults, non-incremental, no assumptions, conflict cap {CONFLICT_CAP}",
                python_sat=version("python-sat"), z3=version("z3-solver"),
                python=platform.python_version(), machine=cpu or platform.processor(),
                arch=platform.machine(), os=platform.platform())
