"""Uniqueness checks that are independent of the generator (which uses Glucose and CaDiCaL).

verify_sat   the three-step check from the brief, with MiniSat 2.2
verify_z3    the same check in Z3, with the formula rebuilt as Boolean expressions
brute_force  lists all 2^n assignments (n <= 22), no solver at all
"""
from __future__ import annotations

import numpy as np
from pysat.solvers import Solver

from .cnf import Clause, clause_true


def blocking_clause(x: list[int]) -> Clause:
    """OR over i of (x_i != x*_i). For verification only."""
    return [-(i + 1) if b else i + 1 for i, b in enumerate(x)]


def verify_sat(clauses: list[Clause], x: list[int], solver: str = "minisat22") -> bool:
    if not all(clause_true(c, x) for c in clauses):
        return False
    with Solver(name=solver, bootstrap_with=clauses) as s:
        s.add_clause(blocking_clause(x))
        return s.solve() is False


def verify_z3(clauses: list[Clause], x: list[int], timeout_ms: int = 60_000) -> bool | None:
    """True / False, or None if Z3 timed out."""
    import z3
    v = [z3.Bool(f"x{i + 1}") for i in range(len(x))]
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    for c in clauses:
        s.add(z3.Or([v[l - 1] if l > 0 else z3.Not(v[-l - 1]) for l in c]))
    s.push()
    s.add([v[i] == bool(b) for i, b in enumerate(x)])
    if s.check() != z3.sat:
        return False
    s.pop()
    s.add(z3.Or([v[i] != bool(b) for i, b in enumerate(x)]))
    r = s.check()
    return None if r == z3.unknown else r == z3.unsat


def brute_force(clauses: list[Clause], n: int) -> list[list[int]]:
    """Every satisfying assignment, by exhaustive enumeration."""
    if n > 22:
        raise ValueError("brute force is limited to n <= 22")
    codes = np.arange(2 ** n, dtype=np.uint32)
    ok = np.ones(2 ** n, dtype=bool)
    for c in clauses:
        t = np.zeros(2 ** n, dtype=bool)
        for l in c:
            t |= ((codes >> (abs(l) - 1)) & 1) == (1 if l > 0 else 0)
        ok &= t
    return [[(int(a) >> i) & 1 for i in range(n)] for a in codes[ok]]


def count_up_to_two(clauses: list[Clause], n: int, variables: list[int] | None = None) -> int:
    """min(2, number of solutions), counting assignments to `variables` (default: all of 1..n)."""
    variables = variables or list(range(1, n + 1))
    with Solver(name="minisat22", bootstrap_with=clauses) as s:
        if not s.solve():
            return 0
        model = set(s.get_model())
        # A variable the solver has never seen is absent from the model; treat it as 0.
        s.add_clause([-v if v in model else v for v in variables])
        return 2 if s.solve() else 1
