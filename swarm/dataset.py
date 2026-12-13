"""Build the benchmark: generate -> certify -> measure -> keep only in-band puzzles -> distribute.

Candidate i of a cell always uses the seed "<split>-<n>-<i>" and the lowest-index passes are kept, so
the result does not depend on how many worker processes run. Every candidate, kept or not, is
recorded in data/attempts.jsonl.
"""
from __future__ import annotations

import json
from collections import deque
from multiprocessing import Pool
from pathlib import Path

from .cnf import Puzzle, is_strict_3sat
from .distribute import check, distribute
from .generator import GenerationError, generate
from .hardness import environment, in_band, measure, solve_fresh
from .verify import verify_sat, verify_z3

DATA = Path("data")
K, AGENTS, RHO, RHO_TOL = 3, 4, 0.30, 0.02
WINDOW = 16        # fixed, so the candidate log does not depend on the number of workers

# split -> (band, m/n ratio, {n: how many puzzles}, attempt budget per n)
SPLITS = {
    "easy": ("easy", 4.4, {20: 3, 30: 3, 40: 3, 50: 3, 60: 3}, 60),
    "medium": ("medium", 4.4, {200: 5, 225: 5, 250: 5}, 60),
    "hard": ("hard", 4.4, {400: 5, 425: 5}, 100),
    # Control: the size of a medium puzzle with the solver effort of an easy one.
    "control": ("easy", 8.0, {200: 10}, 60),
}


def attempt(job: tuple) -> tuple[dict, Puzzle | None, dict | None]:
    split, band, ratio, n, i = job
    seed = f"{split}-{n}-{i}"
    rec = dict(split=split, n=n, index=i, seed=seed, ratio=ratio)
    try:
        p = generate(n, ratio, RHO, K, seed, rho_tol=RHO_TOL)
    except GenerationError as e:
        return {**rec, "status": "rejected", "reason": e.reason, **e.info}, None, None
    rec.update(p.stats)
    p.hardness = measure(p.clauses, n, seed, band)
    rec.update(conflicts=p.hardness["conflicts"], median_conflicts=p.hardness.get("median_conflicts"))
    if p.hardness["result"] == "TIMEOUT":
        return {**rec, "status": "rejected", "reason": "hardness_timeout"}, None, None
    if not in_band(p.hardness["conflicts"], band):
        return {**rec, "status": "rejected", "reason": "fresh_run_out_of_band"}, None, None
    if not in_band(p.hardness["median_conflicts"], band):
        return {**rec, "status": "rejected", "reason": "median_out_of_band"}, None, None
    # Second certificate from a fresh, unguided solver. `python -m swarm verify` adds MiniSat and Z3.
    if not (is_strict_3sat(p.clauses, n) and verify_sat(p.clauses, p.solution, "cadical195")):
        return {**rec, "status": "rejected", "reason": "certification_failed"}, None, None
    p.id, p.level = f"{split}-n{n}-{i:03d}", split
    alloc = distribute(p, AGENTS, seed=f"alloc-{seed}")
    alloc["checks"] = check(p, alloc)
    if not alloc["checks"]["all_ok"]:
        return {**rec, "status": "rejected", "reason": "allocation_check_failed"}, None, None
    return {**rec, "status": "passed"}, p, alloc


def build(workers: int = 8) -> None:
    log = []
    with Pool(workers) as pool:
        for split in ("easy", "medium", "control", "hard"):      # slowest last
            band, ratio, quota, budget = SPLITS[split]
            for old in [*(DATA / split).glob("*.json"), *(DATA / "allocations" / split).glob("*.json")]:
                old.unlink()
            kept, nxt = dict.fromkeys(quota, 0), dict.fromkeys(quota, 0)
            pending: deque = deque()
            while True:
                # Keep WINDOW jobs in flight, lowest index first, and read results strictly in order.
                while len(pending) < WINDOW:
                    open_n = [n for n in quota if kept[n] < quota[n] and nxt[n] < budget]
                    if not open_n:
                        break
                    n = min(open_n, key=lambda v: nxt[v])
                    pending.append((n, pool.apply_async(attempt, ((split, band, ratio, n, nxt[n]),))))
                    nxt[n] += 1
                if not pending:
                    break
                n, job = pending.popleft()
                rec, p, alloc = job.get()
                if p is not None and kept[n] == quota[n]:
                    rec["status"] = "surplus"         # passed, but the cell was already full
                elif p is not None:
                    rec["status"] = "accepted"
                    kept[n] += 1
                    p.save(DATA / split / f"{p.id}.json")
                    out = DATA / "allocations" / split / f"{p.id}.json"
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_text(json.dumps(alloc) + "\n")
                log.append(rec)
                print(rec["seed"], rec["status"], rec.get("reason", ""), rec.get("conflicts", ""), flush=True)
            for n in quota:
                print(f"== {split} n={n}: kept {kept[n]}/{quota[n]} from {nxt[n]} candidates", flush=True)
            (DATA / "attempts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in log))
    (DATA / "environment.json").write_text(json.dumps(environment(), indent=1) + "\n")


def load(split: str) -> list[Puzzle]:
    return [Puzzle.load(f) for f in sorted((DATA / split).glob("*.json"))]


def _verify_one(p: Puzzle) -> dict:
    alloc = json.loads((DATA / "allocations" / p.level / f"{p.id}.json").read_text())
    ch = check(p, alloc)
    z3_limit = 10_000 if p.n > 250 else 60_000
    return dict(id=p.id, split=p.level, n=p.n, m=p.m, strict_3sat=is_strict_3sat(p.clauses, p.n),
                unique_minisat=verify_sat(p.clauses, p.solution, "minisat22"),
                unique_cadical=verify_sat(p.clauses, p.solution, "cadical195"),
                unique_z3=verify_z3(p.clauses, p.solution, z3_limit),
                coupling=ch["coupling"], allocation_ok=ch["all_ok"],
                cadical_conflicts=solve_fresh(p.clauses, "cadical195")["conflicts"],
                minisat_conflicts=solve_fresh(p.clauses, "minisat22")["conflicts"])


def verify_all(workers: int = 8) -> list[dict]:
    """Re-check every published file from disk and measure it with two other solvers."""
    puzzles = [p for s in SPLITS for p in load(s)]
    with Pool(workers) as pool:
        rows = pool.map(_verify_one, puzzles, chunksize=1)
    Path("results/verification.json").write_text(json.dumps(rows, indent=1) + "\n")
    return rows
