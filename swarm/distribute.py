"""Hierarchical clue distribution: clauses -> groups (majority domain) -> agents (shuffled, even)."""
from __future__ import annotations

import random
from collections import Counter

from pysat.solvers import Solver

from .cnf import Puzzle
from .generator import coupling
from .verify import count_up_to_two


def distribute(p: Puzzle, agents_per_group: int | list[int], seed: str = "alloc") -> dict:
    """Assign each clause index to exactly one agent. K comes from the puzzle's domains."""
    k = len(p.domains)
    a = [agents_per_group] * k if isinstance(agents_per_group, int) else list(agents_per_group)
    if len(a) != k or min(a) < 1:
        raise ValueError(f"need one positive agent count for each of the {k} groups")
    if k == 1 and a[0] > 1:
        raise ValueError("K = 1 gives the only group every clause, so it already knows the unique "
                         "answer: check (iv), local ambiguity, is impossible")
    if sum(a) > p.m:
        raise ValueError(f"{sum(a)} agents but only {p.m} clauses: some agents would hold nothing")
    rng = random.Random(f"{seed}|{p.id}|{a}")
    owner = {v: d for d, vs in enumerate(p.domains) for v in vs}
    groups: list[list[int]] = [[] for _ in range(k)]
    for i, c in enumerate(p.clauses):
        votes = Counter(owner[abs(l)] for l in c)
        top = max(votes.values())
        groups[rng.choice(sorted(d for d, v in votes.items() if v == top))].append(i)
    out = []
    for g, idx in enumerate(groups):
        rng.shuffle(idx)
        agents = {f"{g + 1}{chr(65 + j)}": sorted(idx[j::a[g]]) for j in range(a[g])}
        out.append(dict(group=g + 1, domain=p.domains[g], agents=agents))
    return dict(puzzle=p.id, seed=seed, agents_per_group=a, groups=out)


def group_clauses(alloc: dict, g: int) -> list[int]:
    return [i for held in alloc["groups"][g]["agents"].values() for i in held]


def forced_bits(clauses: list[list[int]]) -> int:
    """How many variables this subset of clauses pins to a single value."""
    vs = sorted({abs(l) for c in clauses for l in c})
    with Solver(name="minisat22", bootstrap_with=clauses) as s:
        s.solve()
        model = {abs(l): l for l in s.get_model()}
        return sum(not s.solve(assumptions=[-model[v]]) for v in vs)


def check(p: Puzzle, alloc: dict) -> dict:
    """The four required checks (see 'all_ok') plus descriptive numbers."""
    held = [i for g in alloc["groups"] for ids in g["agents"].values() for i in ids]
    sizes = [len(ids) for g in alloc["groups"] for ids in g["agents"].values()]
    rebuilt = sorted(sorted(p.clauses[i]) for i in held if 0 <= i < p.m)
    ambiguous, forced, n_vars = [], [], []
    for g in range(len(alloc["groups"])):
        cs = [p.clauses[i] for i in group_clauses(alloc, g)]
        vs = sorted({abs(l) for c in cs for l in c})
        ambiguous.append(bool(cs) and count_up_to_two(cs, p.n, vs) == 2)
        forced.append(forced_bits(cs) if cs else 0)
        n_vars.append(len(vs))
    single = len(sizes) == 1
    res = dict(assigned_once=sorted(held) == list(range(p.m)),
               union_is_puzzle=rebuilt == sorted(sorted(c) for c in p.clauses),
               no_agent_has_all=single or max(sizes) < p.m,
               groups_ambiguous=single or all(ambiguous))
    res["all_ok"] = all(res.values())
    res.update(coupling=coupling(p.clauses, p.domains), agent_clause_counts=sizes,
               group_vars_seen=n_vars, group_vars_forced=forced)
    return res
