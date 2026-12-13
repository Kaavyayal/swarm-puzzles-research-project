"""Single-LLM baseline: one model, the complete puzzle, one attempt, no tools.

Two backends send the same system prompt and user prompt:
  cli  headless Claude Code (`claude -p`), all tools disabled, run from an empty directory
  api  the Anthropic Python SDK (needs `ant auth login` or ANTHROPIC_API_KEY)
The prompt contains n and the clauses, nothing else: no solution, label, conflict count or file name.

Token budget: `max_tokens` is the total output (thinking included) allowed per puzzle. When one CLI
response hits its cap, Claude Code continues it in up to three more, so the cli backend sets the
per-response cap to a quarter of the total.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .cnf import Clause, Puzzle, clause_text, clause_true, satisfied_fraction

SYSTEM = "You solve logic puzzles by careful reasoning. You have no tools and cannot run code."

PROMPT = """There are {n} switches, x1 to x{n}. Each is either on (1) or off (0).
Below are {m} rules. A rule is true if at least one of its three parts is true. "xi" is true when
switch i is on and "NOT xi" is true when switch i is off. Exactly one setting of all {n} switches
makes every rule true. Find it.

Rules:
{rules}

You get one attempt. If you cannot finish, still give your best complete guess.
End your reply with one line that starts with "ANSWER:" and lists every switch from 1 to {n} in order,
separated by spaces, writing i if switch i is on and -i if it is off.
For example, for 4 switches with 1 and 3 on and 2 and 4 off: ANSWER: 1 -2 3 -4"""


CLI_SEGMENTS = 4


class BackendError(Exception):
    """Infrastructure failure (network, quota). Not scored; the puzzle is retried on the next run."""


def build_prompt(n: int, clauses: list[Clause]) -> str:
    return PROMPT.format(n=n, m=len(clauses), rules="\n".join(clause_text(c) for c in clauses))


def parse_answer(text: str, n: int) -> tuple[list[int] | None, str]:
    """Return (assignment, status) with status 'ok', 'missing' or 'invalid'."""
    found = re.findall(r"ANSWER:[*\s]*([-\d\s,]+)", text.replace("−", "-"))
    if not found:
        return None, "missing"
    lits = [int(t) for t in re.findall(r"-?\d+", found[-1])]
    if sorted(abs(l) for l in lits) != list(range(1, n + 1)):
        return None, "invalid"          # a switch is missing, repeated or out of range
    x = [0] * n
    for l in lits:
        x[abs(l) - 1] = int(l > 0)
    return x, "ok"


def score(p: Puzzle, text: str, stop: str) -> dict:
    x, status = parse_answer(text, p.n)
    if status != "ok":
        return dict(outcome=status, csr=None, hamming=None, stop=stop, answer=None)
    solved = all(clause_true(c, x) for c in p.clauses)
    return dict(outcome="solved" if solved else "wrong", csr=satisfied_fraction(p.clauses, x),
                hamming=sum(a != b for a, b in zip(x, p.solution)) / p.n, stop=stop, answer=x)


def call_cli(prompt: str, model: str, effort: str, max_tokens: int, timeout: int) -> dict:
    cmd = ["claude", "-p", "--model", model, "--effort", effort, "--tools", "", "--strict-mcp-config",
           "--setting-sources", "", "--no-session-persistence", "--output-format", "json",
           "--system-prompt", SYSTEM]
    env = {**os.environ, "CLAUDE_CODE_MAX_OUTPUT_TOKENS": str(max_tokens // CLI_SEGMENTS)}
    with tempfile.TemporaryDirectory() as cwd:
        try:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=cwd, env=env,
                               timeout=timeout)
        except subprocess.TimeoutExpired as e:
            raise BackendError("client timeout") from e
    try:
        d = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        raise BackendError((r.stderr or r.stdout)[:300]) from e
    text = d.get("result") or ""
    if d.get("is_error"):
        if "output token maximum" in text:      # ran out of the fixed budget: a real model failure
            return dict(text="", stop="max_tokens", usage=d.get("usage"), raw=d)
        raise BackendError(text[:300])
    return dict(text=text, stop=d.get("stop_reason"), usage=d["usage"], raw=d)


def call_api(prompt: str, model: str, effort: str, max_tokens: int, timeout: int) -> dict:
    import anthropic
    client = anthropic.Anthropic(timeout=timeout)
    try:
        # No refusal fallback on purpose: another model answering would break the one-model control.
        with client.messages.stream(model=model, max_tokens=max_tokens, system=SYSTEM,
                                    thinking={"type": "adaptive"}, output_config={"effort": effort},
                                    messages=[{"role": "user", "content": prompt}]) as s:
            msg = s.get_final_message()
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
        raise BackendError(str(e)[:300]) from e
    return dict(text="".join(b.text for b in msg.content if b.type == "text"), stop=msg.stop_reason,
                usage=msg.usage.model_dump(mode="json"), raw=msg.model_dump(mode="json"))


def evaluate(puzzles: list[Puzzle], out: Path, backend: str, model: str, effort: str,
             max_tokens: int, workers: int = 4, timeout: int = 2400) -> None:
    """Append one JSON line per puzzle to `out`. Puzzles already there are skipped, so it can resume."""
    call = {"cli": call_cli, "api": call_api}[backend]
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["id"] for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [p for p in puzzles if p.id not in done]

    def one(p: Puzzle) -> None:
        t = time.time()
        prompt = build_prompt(p.n, p.clauses)
        try:
            r = call(prompt, model, effort, max_tokens, timeout)
        except BackendError as e:
            print(f"{p.id}: backend error, not scored: {e}", flush=True)
            return
        usage = r["usage"] or {}
        rec = dict(id=p.id, split=p.level, n=p.n, m=p.m, conflicts=p.hardness["conflicts"],
                   **score(p, r["text"], r["stop"]), model=model, effort=effort, max_tokens=max_tokens,
                   backend=backend, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(), seconds=round(time.time() - t, 1),
                   output_tokens=usage.get("output_tokens"), reply=r["text"], raw=r["raw"])
        with out.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{p.id}: {rec['outcome']} csr={rec['csr']} stop={rec['stop']} "
              f"out_tokens={rec['output_tokens']} {rec['seconds']}s", flush=True)

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
