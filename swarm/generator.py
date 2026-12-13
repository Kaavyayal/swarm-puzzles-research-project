"""Puzzle generation: planted strict 3-SAT, made unique by a solver-guided loop.

1. Sample a secret code x* and split the variables into K domains.
2. Add random clauses satisfied by x*, choosing the number t of true literals with probability
   proportional to C(3,t) q^t, q = 0.618. Naive planting (q = 1) makes literals agree with x* more
   often than not, so a majority vote over literal signs leaks the answer. At q = 0.618 a literal
   agrees with x* half the time and that leak vanishes.
3. Ask a SAT solver for a solution y != x*. If there is one, add a clause that y violates and x*
   satisfies, then ask again. When none is left, x* is the only solution.
4. Pad with more step-2 clauses to exactly m = round(ratio * n). Extra clauses that x* satisfies
   cannot create solutions, so uniqueness survives.

Every clause is local (one domain) or cross-domain (two or more). The type is always picked to keep
the running cross-domain fraction at rho, so the final coupling matches rho to within rounding.
"""
from __future__ import annotations

import random
from math import comb

from pysat.solvers import Solver

from .cnf import Clause, Puzzle

Q_QUIET = 0.618


class GenerationError(Exception):
    """A candidate was rejected. `reason` goes into the attempt log."""

    def __init__(self, reason: str, **info):
        super().__init__(reason)
        self.reason, self.info = reason, info


def make_domains(n: int, k: int, rng: random.Random) -> list[list[int]]:
    """Random partition of 1..n into k parts whose sizes differ by at most one."""
    v = list(range(1, n + 1))
    rng.shuffle(v)
    return [sorted(v[i::k]) for i in range(k)]


def coupling(clauses: list[Clause], domains: list[list[int]]) -> float:
    """Measured fraction of clauses that mention more than one domain."""
    owner = {v: d for d, vs in enumerate(domains) for v in vs}
    return sum(len({owner[abs(l)] for l in c}) > 1 for c in clauses) / len(clauses)


def validate_config(n: int, k: int, ratio: float, rho: float) -> None:
    if n < 3 or not 1 <= k <= n:
        raise ValueError("need n >= 3 and 1 <= K <= n")
    if not 0 <= rho <= 1:
        raise ValueError("rho must lie in [0, 1]")
    if k == 1 and rho > 0:
        raise ValueError("K = 1 has no cross-domain clauses, so rho must be 0")
    if rho < 1 and n // k < 3:
        raise ValueError("local clauses need at least 3 variables in every domain")
    # x* satisfies 7 of the 8 sign patterns on each variable triple, so distinct clauses can run out.
    m, sizes = round(ratio * n), [n // k + (i < n % k) for i in range(k)]
    total, local = 7 * comb(n, 3), 7 * sum(comb(d, 3) for d in sizes)
    for need, have, kind in (((1 - rho) * m, local, "local"), (rho * m, total - local, "cross-domain")):
        if round(need) > have:
            raise ValueError(f"needs {round(need)} distinct {kind} clauses but only {have} exist")


class SecondSolutionFinder:
    """Incremental search for a solution other than x*. The blocking clause lives only in here.

    Glucose handles the first ESCALATE_AT conflicts. A candidate that needs more moves to CaDiCaL with
    its branching phases set to x*, because leftover solutions tend to sit near the planted one. All
    work is capped in conflicts, not seconds, so the same candidates time out on every machine.
    """
    ESCALATE_AT = 100_000

    def __init__(self, clauses: list[Clause], x: list[int], budget: int):
        self.x, self.budget = x, budget
        self.block = [-(i + 1) if b else i + 1 for i, b in enumerate(x)]
        self.clauses = [*clauses, self.block]
        self.s = Solver(name="glucose4", bootstrap_with=self.clauses)
        self.escalated = False

    def add(self, clause: Clause) -> None:
        self.clauses.append(clause)
        self.s.add_clause(clause)

    def find(self) -> list[int] | None:
        """A solution y != x*, or None if there is provably none."""
        while True:
            left = (self.budget if self.escalated else self.ESCALATE_AT) - self.s.accum_stats()["conflicts"]
            found = None
            if left > 0:
                self.s.conf_budget(left)
                found = self.s.solve_limited()
            if found:
                model = set(self.s.get_model())
                return [int(i + 1 in model) for i in range(len(self.x))]
            if found is False:
                return None
            if self.escalated:
                raise GenerationError("uniqueness_timeout")
            self.s.delete()
            self.s = Solver(name="cadical195", bootstrap_with=self.clauses)
            self.s.set_phases([-l for l in self.block])
            self.escalated = True

    def close(self) -> None:
        self.s.delete()


def generate(n: int, ratio: float = 4.5, rho: float = 0.30, k: int = 3, seed: str = "0",
             q: float = Q_QUIET, rho_tol: float = 0.02, slack: float = 0.25,
             conflict_budget: int = 2_000_000) -> Puzzle:
    """Return a puzzle with exactly one solution, or raise GenerationError."""
    validate_config(n, k, ratio, rho)
    rng = random.Random(f"{seed}|{n}|{ratio}|{rho}|{k}|{q}")
    m = round(ratio * n)
    x = [rng.randint(0, 1) for _ in range(n)]
    domains = make_domains(n, k, rng)
    owner = {v: d for d, vs in enumerate(domains) for v in vs}
    clauses: list[Clause] = []
    seen: set[tuple[int, ...]] = set()
    n_cross = 0
    weights = [3 * q, 3 * q * q, q ** 3]

    def pick_vars(must_hit: set[int] | None = None) -> list[int]:
        cross = n_cross < rho * (len(clauses) + 1)
        candidates = sorted(must_hit) if must_hit else range(1, n + 1)
        while True:
            first = rng.choice(candidates)
            pool = range(1, n + 1) if cross else domains[owner[first]]
            vs = {first, rng.choice(pool), rng.choice(pool)}
            if len(vs) == 3 and (len({owner[v] for v in vs}) > 1) == cross:
                out = sorted(vs)
                rng.shuffle(out)
                return out

    def add(clause: Clause) -> bool:
        nonlocal n_cross
        key = tuple(sorted(clause))
        if key in seen:
            return False
        seen.add(key)
        clauses.append(clause)
        n_cross += len({owner[abs(l)] for l in clause}) > 1
        return True

    def add_planted() -> None:
        for _ in range(100_000):
            vs = pick_vars()
            true_vars = set(rng.sample(vs, rng.choices([1, 2, 3], weights)[0]))
            if add([v if (x[v - 1] == 1) == (v in true_vars) else -v for v in vs]):
                return
        raise GenerationError("no_distinct_clause")

    for _ in range(max(0, round((ratio - slack) * n))):
        add_planted()

    finder = SecondSolutionFinder(clauses, x, conflict_budget)
    repairs = 0
    try:
        while (y := finder.find()) is not None:
            if len(clauses) >= m:
                raise GenerationError("clause_budget_exceeded", repairs=repairs)
            differs = {i + 1 for i in range(n) if y[i] != x[i]}
            for _ in range(100_000):
                # Every literal is false under y; the variable from `differs` makes it true under x*.
                c = [-v if y[v - 1] else v for v in pick_vars(differs)]
                if add(c):
                    break
            else:
                raise GenerationError("no_repair_clause", repairs=repairs)
            finder.add(c)
            repairs += 1
    finally:
        finder.close()
    while len(clauses) < m:
        add_planted()
    rng.shuffle(clauses)

    actual = coupling(clauses, domains)
    if abs(actual - rho) > rho_tol:
        raise GenerationError("coupling_out_of_tolerance", coupling=actual)
    return Puzzle(
        id=f"n{n}-s{seed}", n=n, clauses=clauses, solution=x, domains=domains, seed=seed,
        params=dict(n=n, ratio=ratio, rho=rho, k=k, q=q, slack=slack, rho_tol=rho_tol,
                    conflict_budget=conflict_budget),
        stats=dict(m=m, repair_clauses=repairs, escalated=finder.escalated, coupling=actual))


def minimise(p: Puzzle) -> Puzzle:
    """Drop clauses that uniqueness does not need. Used for the small human-readable examples."""
    from .verify import count_up_to_two
    keep = list(p.clauses)
    for c in p.clauses:
        trial = [d for d in keep if d is not c]
        if trial and count_up_to_two(trial, p.n) == 1:
            keep = trial
    stats = dict(m=len(keep), coupling=coupling(keep, p.domains), minimised_from=p.m)
    return Puzzle(p.id, p.n, keep, p.solution, p.domains, p.seed, {**p.params, "minimised": True}, stats)
