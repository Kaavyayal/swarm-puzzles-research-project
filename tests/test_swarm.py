import json
import random
import subprocess
import sys
from itertools import product

import pytest

from swarm.cnf import Puzzle, clause_true, is_strict_3sat, satisfied_fraction
from swarm.distribute import check, distribute
from swarm.examples import small_puzzles, switch_score, three_switches
from swarm.generator import GenerationError, coupling, generate
from swarm.hardness import BANDS, scramble, solve_fresh
from swarm.llm_eval import SYSTEM, build_prompt, parse_answer, score
from swarm.verify import brute_force, count_up_to_two, verify_sat, verify_z3


def puzzles(n, count, **kw):
    out, i = [], 0
    while len(out) < count:
        try:
            out.append(generate(n, seed=f"test-{i}", **kw))
        except GenerationError:
            pass
        i += 1
    return out


def test_command_line_starts():
    """Every subcommand must at least parse; a syntax error in __main__ would break them all."""
    for cmd in ("examples", "sweep", "build", "verify", "evaluate", "analyze"):
        r = subprocess.run([sys.executable, "-m", "swarm", cmd, "--help"], capture_output=True, text=True)
        assert r.returncode == 0 and "usage" in r.stdout, r.stderr


# --- Step 1: correctness and uniqueness -------------------------------------------------------

def test_three_switch_example():
    assert three_switches() == [(1, 0, 1)]
    assert switch_score((1, 0, 1)) == 1
    assert switch_score((1, 1, 1)) == pytest.approx(1 / 3)


@pytest.mark.parametrize("n", [9, 12, 16])
def test_unique_by_exhaustive_enumeration(n):
    for p in puzzles(n, 8, rho=0.6):
        assert is_strict_3sat(p.clauses, n)
        assert brute_force(p.clauses, n) == [p.solution]


def test_all_verifiers_agree_also_when_not_unique():
    """Feed random formulas (0, 1 or many solutions) to every checker and compare with brute force."""
    rng, seen = random.Random(1), set()
    for _ in range(300):
        n, x = 7, [rng.randint(0, 1) for _ in range(7)]
        cs = [[v * rng.choice((1, -1)) for v in rng.sample(range(1, n + 1), 3)] for _ in range(rng.randint(15, 50))]
        sols = brute_force(cs, n)
        naive = [list(y) for y in product((0, 1), repeat=n) if all(clause_true(c, list(y)) for c in cs)]
        assert sorted(sols) == sorted(naive)
        x = sols[0] if sols else x
        expect = sols == [x]
        assert verify_sat(cs, x) == verify_z3(cs, x) == expect
        assert count_up_to_two(cs, n) == min(2, len(sols))
        seen.add(min(2, len(sols)))
    assert seen == {0, 1, 2}


def test_verifier_rejects_wrong_planted_solution():
    p = puzzles(12, 1)[0]
    wrong = [1 - p.solution[0], *p.solution[1:]]
    assert not verify_sat(p.clauses, wrong) and not verify_z3(p.clauses, wrong)


def test_blocking_clause_is_not_published():
    assert all(len(c) == 3 for p in puzzles(20, 3) for c in p.clauses)


def test_generation_is_reproducible():
    a, b = puzzles(30, 1)[0], puzzles(30, 1)[0]
    assert a == b


def test_examples_are_unique_and_irredundant():
    for p in small_puzzles():
        assert is_strict_3sat(p.clauses, p.n) and brute_force(p.clauses, p.n) == [p.solution]
        for i in range(p.m):
            assert len(brute_force(p.clauses[:i] + p.clauses[i + 1:], p.n)) > 1


# --- Step 2: hardness -------------------------------------------------------------------------

def test_solver_counts_are_deterministic_and_find_the_code():
    p = puzzles(60, 1)[0]
    a, b = solve_fresh(p.clauses), solve_fresh(p.clauses)
    assert a["result"] == "SAT" and (a["conflicts"], a["decisions"]) == (b["conflicts"], b["decisions"])


def test_scramble_preserves_the_number_of_solutions():
    p = puzzles(12, 1)[0]
    s = scramble(p.clauses, p.n, random.Random(0))
    assert is_strict_3sat(s, p.n) and len(brute_force(s, p.n)) == 1


def test_bands_do_not_overlap():
    e, m, h = BANDS["easy"], BANDS["medium"], BANDS["hard"]
    assert e[1] < m[0] and m[1] < h[0]


# --- Step 3: allocation -----------------------------------------------------------------------

@pytest.mark.parametrize("k,agents", [(3, 4), (2, 3), (3, [1, 2, 5])])
def test_allocation_checks(k, agents):
    for p in puzzles(45, 3, k=k):
        alloc = distribute(p, agents)
        r = check(p, alloc)
        assert r["all_ok"], r
        for g in alloc["groups"]:                      # as even as possible inside each group
            sizes = [len(v) for v in g["agents"].values()]
            assert max(sizes) - min(sizes) <= 1
        assert alloc == distribute(p, agents)          # reproducible


def test_majority_rule():
    cs = [[1, 2, -3], [1, 3, 5], [-4, 5, 6], [2, -5, 6]]          # worked example 3
    p = Puzzle("ex", 6, cs, [1] * 6, [[1, 2, 3], [4, 5, 6]], "s")
    g = distribute(p, 2)["groups"]
    assert sorted(i for v in g[0]["agents"].values() for i in v) == [0, 1]
    assert sorted(i for v in g[1]["agents"].values() for i in v) == [2, 3]


@pytest.mark.parametrize("rho", [0.0, 0.3, 0.7, 1.0])
def test_coupling_hits_target(rho):
    p = puzzles(60, 1, rho=rho, ratio=5.0)[0]
    assert abs(coupling(p.clauses, p.domains) - rho) <= 0.02
    assert sorted(v for d in p.domains for v in d) == list(range(1, 61))


def test_checks_catch_broken_allocations():
    p = puzzles(30, 1)[0]
    lost = distribute(p, 4)
    lost["groups"][0]["agents"]["1A"].pop()
    assert not check(p, lost)["assigned_once"] and not check(p, lost)["union_is_puzzle"]
    dup = distribute(p, 4)
    dup["groups"][0]["agents"]["1A"].append(dup["groups"][1]["agents"]["2A"][0])
    assert not check(p, dup)["assigned_once"]
    hog = distribute(p, 4)
    for g in hog["groups"]:
        for a in g["agents"]:
            g["agents"][a] = []
    hog["groups"][0]["agents"]["1A"] = list(range(p.m))
    r = check(p, hog)
    assert not r["no_agent_has_all"] and not r["groups_ambiguous"]


def test_impossible_configurations():
    with pytest.raises(ValueError):
        generate(30, k=1, rho=0.3)
    with pytest.raises(ValueError):
        generate(6, k=3, rho=0.3)                      # two variables per domain: no local clause
    with pytest.raises(ValueError, match="distinct local"):
        generate(9, k=3, rho=0.3)                      # 28 local clauses wanted, 21 exist
    with pytest.raises(ValueError):
        distribute(puzzles(30, 1, k=1, rho=0.0)[0], 4)   # the single group would know the answer
    # rho = 0: the groups are independent, so a unique puzzle forces every group to be unique too
    p = puzzles(30, 1, rho=0.0, ratio=5.0)[0]
    assert not check(p, distribute(p, 4))["groups_ambiguous"]


# --- Step 4: scoring --------------------------------------------------------------------------

@pytest.mark.parametrize("text,status", [
    ("ANSWER: 1 -2 3", "ok"), ("**ANSWER:** 1, -2, 3", "ok"), ("ANSWER: 1 −2 3", "ok"),
    ("ANSWER: 1 1 1\nso ANSWER: 1 -2 3", "ok"), ("ANSWER: 1 -2", "invalid"),
    ("ANSWER: 1 -2 2", "invalid"), ("ANSWER: 1 -2 4", "invalid"), ("no idea", "missing"), ("", "missing")])
def test_parse_answer(text, status):
    x, s = parse_answer(text, 3)
    assert s == status and (x == [1, 0, 1]) == (status == "ok")


def test_score():
    p = puzzles(12, 1)[0]
    say = lambda x: "ANSWER: " + " ".join(str(i + 1 if b else -i - 1) for i, b in enumerate(x))
    assert score(p, say(p.solution), "end_turn")["outcome"] == "solved"
    y = [1 - b for b in p.solution]
    r = score(p, say(y), "end_turn")
    assert r["outcome"] == "wrong" and r["csr"] == satisfied_fraction(p.clauses, y) < 1 and r["hamming"] == 1
    assert score(p, "", "max_tokens")["outcome"] == "missing"


def test_prompt_leaks_nothing():
    """The prompt must be a function of n and the clauses only."""
    p = puzzles(20, 1)[0]
    text = (SYSTEM + build_prompt(p.n, p.clauses)).lower()
    for word in ("easy", "medium", "hard", "conflict", "solver", "planted", p.seed):
        assert word not in text
    assert "".join(map(str, p.solution)) not in text
    assert " ".join(str(i + 1 if b else -i - 1) for i, b in enumerate(p.solution)) not in text
    json.dumps(text)
