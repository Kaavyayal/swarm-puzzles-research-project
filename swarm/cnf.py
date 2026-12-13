"""Basic 3-SAT data types.

A literal is a signed int (DIMACS style): 3 means x3, -3 means NOT x3. A clause is a list of three
literals joined by OR. An assignment is a list of 0/1 where assignment[i-1] is the value of x_i.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

Clause = list[int]


def lit_true(lit: int, x: list[int]) -> bool:
    return x[abs(lit) - 1] == (1 if lit > 0 else 0)


def clause_true(clause: Clause, x: list[int]) -> bool:
    return any(lit_true(l, x) for l in clause)


def satisfied_fraction(clauses: list[Clause], x: list[int]) -> float:
    return sum(clause_true(c, x) for c in clauses) / len(clauses)


def is_strict_3sat(clauses: list[Clause], n: int) -> bool:
    """Every clause has exactly three literals over three distinct variables in 1..n."""
    return all(len(c) == 3 and len({abs(l) for l in c}) == 3
               and all(1 <= abs(l) <= n for l in c) for c in clauses)


def clause_text(clause: Clause) -> str:
    return "(" + " OR ".join(f"x{l}" if l > 0 else f"NOT x{-l}" for l in clause) + ")"


def to_dimacs(clauses: list[Clause], n: int) -> str:
    return f"p cnf {n} {len(clauses)}\n" + "".join(" ".join(map(str, c)) + " 0\n" for c in clauses)


@dataclass
class Puzzle:
    id: str
    n: int
    clauses: list[Clause]
    solution: list[int]            # planted code x*; never shown to the LLM
    domains: list[list[int]]       # V_1..V_K, disjoint variable subsets
    seed: str
    params: dict = field(default_factory=dict)
    stats: dict = field(default_factory=dict)     # generation statistics
    hardness: dict = field(default_factory=dict)  # solver measurements
    level: str | None = None

    @property
    def m(self) -> int:
        return len(self.clauses)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self)) + "\n")

    @staticmethod
    def load(path: Path) -> "Puzzle":
        return Puzzle(**json.loads(Path(path).read_text()))
