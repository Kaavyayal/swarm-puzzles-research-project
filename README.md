# Hard puzzle generation for distributed AI agents

Generates strict 3-SAT puzzles with exactly one solution, measures how hard they are for a fixed SAT
solver, splits their clauses across groups of agents, and tests one LLM on the complete puzzles.

- Results: [results/tables.md](results/tables.md) and [figures/](figures/)
- Report: [report/report.pdf](report/report.pdf)
- Slides and speaker notes: [presentation/](presentation/)
- Small worked puzzles: [examples/examples.md](examples/examples.md)

## Install

Needs Python 3.12 or later (the pinned numpy requires it).

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q tests
```

## Reproduce

Run from the repository root, in this order.

| Command | What it does | Time on an Apple M5 |
|---|---|---|
| `python -m swarm examples` | three small puzzles checked by listing every code | seconds |
| `python -m swarm build` | generate, certify, measure, filter and distribute the dataset | about an hour, nearly all of it on hard |
| `python -m swarm verify` | re-check every published file with MiniSat, CaDiCaL and Z3 | minutes |
| `python -m swarm sweep` | change one knob at a time and record solver effort | under an hour |
| `python -m swarm evaluate` | run one LLM on the complete puzzles; safe to stop and resume | about an hour |
| `python -m swarm analyze` | rebuild all tables and figures from saved results | seconds |

`analyze` needs no solver time and no LLM access, so the tables and figures can be rebuilt as they are.

`evaluate` has two backends with the same prompts:

```bash
# Headless Claude Code with every tool disabled. The saved results used this one.
python -m swarm evaluate --backend cli --model claude-sonnet-5 --effort medium
# Anthropic API. Sign in with `ant auth login`, or set ANTHROPIC_API_KEY.
python -m swarm evaluate --backend api --model claude-sonnet-5 --effort medium --out results/llm_api.jsonl
```

## Layout

| Path | Contents |
|---|---|
| `swarm/generator.py` | planted 3-SAT, the uniqueness loop, coupling control |
| `swarm/verify.py` | independent uniqueness checks: MiniSat, Z3, brute force |
| `swarm/hardness.py` | conflict counts, scrambled re-runs, bands, environment record |
| `swarm/distribute.py` | clauses to groups to agents, and the four required checks |
| `swarm/dataset.py` | dataset settings and the build pipeline |
| `swarm/llm_eval.py` | prompt, two LLM backends, answer parser, scoring |
| `swarm/experiments.py`, `swarm/analyze.py` | sweeps; tables and figures |
| `data/<split>/*.json` | puzzles: clauses, planted solution, domains, seed, hardness |
| `data/allocations/` | which agent holds which clause, with check results |
| `data/attempts.jsonl` | every candidate, with the reason if it was rejected or timed out |
| `data/environment.json` | solver name, version, configuration, machine |
| `results/llm.jsonl` | every LLM reply, parsed answer, score and token count |

## Seeds

Candidate `i` for size `n` in a split uses the seed string `<split>-<n>-<i>`, which is stored in the
puzzle file. Limits are counted in solver conflicts, not seconds, so the same candidates are accepted
on any machine with the pinned package versions. LLM replies are not reproducible token for token;
the raw replies are saved instead. Z3 is the one check with a limit in seconds (10 s on the hard puzzles), so
the number of hard puzzles it finishes can differ by one between runs of `verify`. MiniSat and CaDiCaL
run without a limit and decide every puzzle.

## Using the generator directly

```python
from swarm.generator import generate, GenerationError
from swarm.distribute import distribute, check

p = generate(n=60, ratio=4.4, rho=0.30, k=3, seed="demo")   # raises GenerationError if rejected
alloc = distribute(p, agents_per_group=[4, 4, 4])
print(check(p, alloc)["all_ok"])
```
