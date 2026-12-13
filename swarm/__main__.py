"""Command line: python -m swarm {examples,sweep,build,verify,evaluate,analyze}"""
from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser(prog="python -m swarm")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("examples", help="write the small human-readable puzzles")
    for name, text in (("sweep", "one-knob hardness sweeps"), ("build", "build the dataset"),
                       ("verify", "re-verify every published puzzle")):
        sub.add_parser(name, help=text).add_argument("--workers", type=int, default=8)
    ev = sub.add_parser("evaluate", help="run one LLM on the complete puzzles")
    ev.add_argument("--backend", choices=["cli", "api"], default="cli")
    ev.add_argument("--model", default="claude-sonnet-5")
    ev.add_argument("--effort", default="medium")
    ev.add_argument("--max-tokens", type=int, default=128_000,
                    help="total output tokens per puzzle, thinking included")
    ev.add_argument("--workers", type=int, default=4)
    ev.add_argument("--splits", nargs="+", default=["easy", "medium", "hard", "control"])
    ev.add_argument("--ids", nargs="+", help="only these puzzle ids")
    ev.add_argument("--out", type=Path, default=Path("results/llm.jsonl"))
    sub.add_parser("analyze", help="tables and figures from the saved results")
    a = ap.parse_args()

    if a.cmd == "examples":
        from .examples import write_examples
        write_examples()
    elif a.cmd == "sweep":
        from .experiments import run
        run(a.workers)
    elif a.cmd == "build":
        from .dataset import build
        build(a.workers)
    elif a.cmd == "verify":
        from .dataset import verify_all
        rows = verify_all(a.workers)
        for key in ("strict_3sat", "unique_minisat", "unique_cadical", "unique_z3", "allocation_ok"):
            vals = [r[key] for r in rows]
            print(f"{key:16s} true {vals.count(True)}  false {vals.count(False)}  timeout {vals.count(None)}")
    elif a.cmd == "evaluate":
        from .dataset import load
        from .llm_eval import evaluate
        ps = [p for s in a.splits for p in load(s) if not a.ids or p.id in a.ids]
        evaluate(ps, a.out, a.backend, a.model, a.effort, a.max_tokens, a.workers)
    else:
        from .analyze import main as analyze
        analyze()


if __name__ == "__main__":
    main()
