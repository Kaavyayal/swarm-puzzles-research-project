"""Turn saved results into results/tables.md, results/summary.json and figures/*.png. No solving, no LLM."""
from __future__ import annotations

import json
import math
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .cnf import satisfied_fraction
from .dataset import DATA, SPLITS, load
from .experiments import majority_vote
from .hardness import BANDS

INK, GREY, GRID = "#191919", "#666666", "#e7e7e7"
COLOR = {"easy": "#84b9f3", "medium": "#257de0", "hard": "#0e3d7e", "control": "#f47230"}
plt.rcParams.update({
    "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 12, "axes.edgecolor": "#c2c2c2",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True, "xtick.color": GREY, "ytick.color": GREY,
    "axes.labelcolor": GREY, "text.color": INK, "legend.frameon": False, "savefig.dpi": 200,
    "axes.titlesize": 13, "axes.titlelocation": "left", "axes.titleweight": "bold"})


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def jitter(k: int, width: float = .5) -> list[float]:
    return [((i * 0.618) % 1 - .5) * width for i in range(k)]


def rows(path: str) -> list[dict]:
    p = Path(path)
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def save(fig, name: str) -> None:
    Path("figures").mkdir(exist_ok=True)
    fig.savefig(f"figures/{name}.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def shade_bands(ax) -> None:
    for name, (lo, hi) in BANDS.items():
        ax.axhspan(lo + 1, hi + 1, color=COLOR[name], alpha=.13, lw=0)


def fig_sweeps(sw: list[dict]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), sharey=True, gridspec_kw={"width_ratios": [1.7, 1, 1]})
    titles = {"n": "More variables", "ratio": "More clauses per variable", "rho": "More cross-domain clauses"}
    labels = {"n": "variables n  (m/n = 4.4, ρ = 0.30)", "ratio": "m/n  (n = 200, ρ = 0.30)",
              "rho": "coupling ρ  (n = 200, m/n = 4.4)"}
    for ax, s in zip(axes, titles):
        cell = defaultdict(list)
        for r in sw:
            if r["sweep"] == s and r["status"] == "ok":
                cell[r[s]].append(1 + r["median_conflicts"])
        xs = sorted(cell)
        pos = xs if s == "n" else range(len(xs))
        w = 14 if s == "n" else .4
        for x, v in zip(pos, (cell[x] for x in xs)):
            ax.scatter([x + j for j in jitter(len(v), w)], v, s=13, color="#257de0", alpha=.45, lw=0)
        ax.plot(pos, [st.median(cell[x]) for x in xs], color=INK, lw=2, marker="o", ms=5)
        if s != "n":
            ax.set_xticks(list(pos), [str(x) for x in xs])
        shade_bands(ax)
        ax.set_yscale("log")
        ax.set_title(titles[s])
        ax.set_xlabel(labels[s])
    axes[0].set_ylabel("1 + conflicts (median of 6 runs)")
    for name, (lo, hi) in BANDS.items():
        x, ha = (410, "right") if name == "easy" else (8, "left")
        axes[0].text(x, math.sqrt((lo + 1) * (hi + 1)), name.capitalize(), color=GREY, fontsize=11, va="center", ha=ha)
    fig.tight_layout()
    save(fig, "1_hardness_knobs")


def fig_dataset(ps: dict) -> None:
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    shade_bands(ax)
    for i, s in enumerate(SPLITS):
        off = jitter(len(ps[s]), .62)
        for p, d in zip(ps[s], off):
            sc = [1 + c for c in p.hardness["scramble_conflicts"]]
            ax.plot([i + d] * 2, [min(sc), max(sc)], color=COLOR[s], lw=1.4, alpha=.6, zorder=2)
        ax.scatter([i + d for d in off], [1 + p.hardness["conflicts"] for p in ps[s]], s=44, color=COLOR[s],
                   edgecolor="white", lw=1, zorder=3)
    ax.set_yscale("log")
    names = {"easy": "Easy\nn = 20–60", "medium": "Medium\nn = 200–250", "hard": "Hard\nn = 400–425",
             "control": "Control\nn = 200, m/n = 8"}
    ax.set_xticks(range(4), [names[s] for s in SPLITS])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("1 + conflicts")
    ax.set_title("Dot: fresh Glucose run. Line: range over 5 scrambled copies.", fontweight="normal", fontsize=11)
    save(fig, "2_dataset_effort")


def fig_cross_solver(ver: list[dict], ps: dict) -> dict:
    g = {p.id: p.hardness["conflicts"] for s in ps for p in ps[s]}
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 4.4), sharey=True)
    out = {}
    for ax, key, name in zip(axes, ("cadical_conflicts", "minisat_conflicts"), ("CaDiCaL 1.9.5", "MiniSat 2.2")):
        for s in SPLITS:
            r = [v for v in ver if v["split"] == s]
            ax.scatter([1 + g[v["id"]] for v in r], [1 + v[key] for v in r], s=36, color=COLOR[s],
                       edgecolor="white", lw=.8, label=s.capitalize())
        ax.plot([1, 1e6], [1, 1e6], color="#c2c2c2", lw=1, zorder=0)
        ax.set(xscale="log", yscale="log", xlabel="1 + Glucose conflicts", title=name)
        out[key] = spearman([g[v["id"]] for v in ver], [v[key] for v in ver])
    axes[0].set_ylabel("1 + conflicts, other solver")
    axes[0].legend(loc="upper left", handletextpad=.2)
    fig.tight_layout()
    save(fig, "3_second_solver")
    return out


def spearman(a: list[float], b: list[float]) -> float:
    def rank(v):
        order = sorted(v)
        return [order.index(x) + (order.count(x) - 1) / 2 for x in v]
    return st.correlation(rank(a), rank(b))


def fig_allocation(p, alloc: dict) -> None:
    """Which agent holds clauses about which variable: rows are agents, columns variables by domain."""
    cols = [v for g in alloc["groups"] for v in g["domain"]]
    agents = [(a, ids) for g in alloc["groups"] for a, ids in g["agents"].items()]
    grid = [[sum(any(abs(l) == v for l in p.clauses[i]) for i in ids) for v in cols] for _, ids in agents]
    cmap = matplotlib.colors.LinearSegmentedColormap.from_list("b", ["#ffffff", "#84b9f3", "#257de0", "#0e3d7e"])
    fig, ax = plt.subplots(figsize=(10.5, 4.4))
    im = ax.imshow(grid, cmap=cmap, aspect="auto")
    ax.grid(False)
    ax.set_xticks(range(len(cols)), [f"x{v}" for v in cols], fontsize=8, rotation=90)
    ax.set_yticks(range(len(agents)), [f"Agent {a}  ({len(ids)} clauses)" for a, ids in agents], fontsize=10)
    x = y = -.5
    for k, g in enumerate(alloc["groups"]):
        ax.text(x + len(g["domain"]) / 2, -.75, f"Domain {k + 1}", ha="center", fontsize=11, color=INK)
        x, y = x + len(g["domain"]), y + len(g["agents"])
        if k < len(alloc["groups"]) - 1:
            ax.axvline(x, color=INK, lw=1.2)
            ax.axhline(y, color=INK, lw=1.2)
    top = max(map(max, grid))
    fig.colorbar(im, ax=ax, pad=.015, ticks=range(top + 1)).set_label("clauses held that mention the variable", fontsize=10)
    save(fig, "4_allocation")


def fig_llm(llm: list[dict], baseline: dict) -> None:
    by = {s: [r for r in llm if r["split"] == s] for s in SPLITS}
    fig, ax = plt.subplots(figsize=(7.4, 4.2))
    for i, s in enumerate(SPLITS):
        k, n = sum(r["outcome"] == "solved" for r in by[s]), len(by[s])
        if not n:
            continue
        lo, hi = wilson(k, n)
        ax.bar(i, k / n, width=.5, color=COLOR[s])
        ax.plot([i, i], [lo, hi], color=INK, lw=1.4)
        ax.text(i + .07, max(k / n, .0) + .03, f"{k}/{n}", fontsize=12, ha="left")
    ax.set_xticks(range(4), [s.capitalize() for s in SPLITS])
    ax.set(ylim=(0, 1.05), ylabel="exact success rate")
    ax.set_title("Bars: share solved exactly. Lines: 95% Wilson intervals.", fontweight="normal", fontsize=11)
    save(fig, "5_success_by_level")

    fig, ax = plt.subplots(figsize=(9, 4.2))
    bad = {s: [r["csr"] for r in by[s] if r["outcome"] == "wrong"] for s in SPLITS}
    vals = [v for b in bad.values() for v in b]
    if vals:
        lo = min(min(vals), 7 / 8) - .01
        bins = [lo + i * (1 - lo) / 24 for i in range(25)]
        ax.hist([bad[s] for s in SPLITS if bad[s]], bins=bins, stacked=True, edgecolor="white", lw=1,
                color=[COLOR[s] for s in SPLITS if bad[s]], label=[f"{s.capitalize()} ({len(bad[s])})" for s in SPLITS if bad[s]])
        top = ax.get_ylim()[1] * 1.18
        ax.set_ylim(0, top)
        ax.axvline(7 / 8, color=INK, lw=1.4, ls="--")
        ax.text(7 / 8 - .002, top * .97, "random guess\n0.875", ha="right", va="top", fontsize=10, color=GREY)
        mv = st.mean(baseline[s] for s in SPLITS if bad[s])
        ax.axvline(mv, color=GREY, lw=1.4, ls=":")
        ax.text(mv + .002, top * .97, f"majority vote\n{mv:.2f} average", ha="left", va="top", fontsize=10, color=GREY)
        ax.legend(title="Wrong answers", loc="center right")
    ax.set(xlabel="fraction of clauses satisfied by the wrong answer", ylabel="puzzles")
    save(fig, "6_failed_csr")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    for s in SPLITS:
        for ok in (True, False):
            r = [x for x in by[s] if (x["outcome"] == "solved") == ok]
            for ax, key in zip(axes, ("n", "conflicts")):
                ax.scatter([x[key] + (key == "conflicts") for x in r], [x["output_tokens"] for x in r], s=46,
                           color=COLOR[s] if ok else "white", edgecolor=COLOR[s], lw=1.8)
    handles = [plt.Line2D([], [], marker="o", ls="", color=COLOR[s], label=s.capitalize()) for s in SPLITS]
    handles += [plt.Line2D([], [], marker="o", ls="", color=GREY, label="solved"),
                plt.Line2D([], [], marker="o", ls="", mfc="white", mec=GREY, mew=1.8, label="not solved")]
    axes[0].set(xscale="log", yscale="log", xlabel="variables n", ylabel="output tokens used")
    axes[1].set(xscale="log", yscale="log", xlabel="1 + Glucose conflicts")
    axes[0].set_xticks([20, 30, 40, 60, 100, 200, 400], ["20", "30", "40", "60", "100", "200", "400"])
    axes[0].minorticks_off()
    fig.tight_layout()
    fig.legend(handles=handles, loc="upper center", ncol=6, bbox_to_anchor=(.5, 1.07), handletextpad=.2)
    save(fig, "7_tokens")


def table(head: list[str], body: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
                      *("| " + " | ".join(map(str, r)) + " |" for r in body)]) + "\n"


def main() -> None:
    ps = {s: load(s) for s in SPLITS}
    allp = {p.id: p for s in ps for p in ps[s]}
    out, summary = ["# Result tables", "", "Written by `python -m swarm analyze` from the saved files.", ""], {}

    body = []
    for s, v in ps.items():
        c = [p.hardness["conflicts"] for p in v]
        body.append([s, len(v), f"{min(p.n for p in v)}–{max(p.n for p in v)}", SPLITS[s][1], min(c), f"{st.median(c):,.0f}",
                     f"{max(c):,}", f"{st.median(p.hardness['decisions'] for p in v):,.0f}",
                     f"{1000 * st.median(p.hardness['seconds'] for p in v):,.2f}",
                     f"{min(p.stats['coupling'] for p in v):.3f}–{max(p.stats['coupling'] for p in v):.3f}"])
    out += ["## Dataset", "", table(["split", "puzzles", "n", "m/n", "min conflicts", "median conflicts", "max conflicts",
                                    "median decisions", "median solve time (ms)", "coupling"], body)]

    att = rows(str(DATA / "attempts.jsonl"))
    reasons = sorted({r.get("reason", r["status"]) for r in att})
    cnt = {s: Counter(r.get("reason", r["status"]) for r in att if r["split"] == s) for s in SPLITS}
    out += ["## Candidates and rejections", "", table(["split", "candidates", *reasons],
            [[s, sum(cnt[s].values()), *(cnt[s][r] for r in reasons)] for s in SPLITS])]

    ver = json.loads(Path("results/verification.json").read_text())
    keys = ["strict_3sat", "unique_minisat", "unique_cadical", "unique_z3", "allocation_ok"]
    body = []
    for s in SPLITS:
        r = [v for v in ver if v["split"] == s]
        body.append([s, *(f"{sum(v[k] is True for v in r)}/{len(r)}" + (f" ({sum(v[k] is None for v in r)} timed out)"
                    if any(v[k] is None for v in r) else "") for k in keys)])
    out += ["## Independent re-verification of every published puzzle", "", table(["split", *keys], body)]

    sw = rows("results/sweeps.jsonl")
    for s in ("n", "ratio", "rho", "q"):
        cell = defaultdict(list)
        for r in sw:
            if r["sweep"] == s:
                cell[r[s]].append(r)
        body = []
        for x in sorted(cell):
            ok = [r for r in cell[x] if r["status"] == "ok"]
            c = [r["median_conflicts"] for r in ok]
            body.append([x, f"{len(ok)}/{len(cell[x])}", f"{st.median(c):,.0f}", f"{min(c):,.0f}–{max(c):,.0f}",
                         f"{st.mean(r['majority_bits_right'] for r in ok):.2f}"])
        out += [f"## Sweep over {s}", "", table([s, "unique", "median conflicts", "range", "bits right by majority vote"], body)]

    alloc = {p.id: json.loads((DATA / "allocations" / p.level / f"{p.id}.json").read_text()) for p in allp.values()}
    body = []
    for s, v in ps.items():
        ch = [alloc[p.id]["checks"] for p in v]
        frac = [f / n for c in ch for f, n in zip(c["group_vars_forced"], c["group_vars_seen"])]
        sizes = [x for c in ch for x in c["agent_clause_counts"]]
        body.append([s, f"{min(sizes)}–{max(sizes)}", f"{st.median(frac):.2f}", f"{max(frac):.2f}"])
    out += ["## Allocation (K = 3, 4 agents per group)", "",
            table(["split", "clauses per agent", "median share of a group's variables it can already fix", "max share"], body)]

    llm = [r for r in rows("results/llm.jsonl") if r["id"] in allp]
    base = {s: st.mean(satisfied_fraction(p.clauses, majority_vote(p.clauses, p.n)) for p in v) for s, v in ps.items()}
    body = []
    for s in SPLITS:
        r = [x for x in llm if x["split"] == s]
        if not r:
            continue
        o = Counter(x["outcome"] for x in r)
        lo, hi = wilson(o["solved"], len(r))
        csr = [x["csr"] for x in r if x["outcome"] == "wrong"]
        ham = [x["hamming"] for x in r if x["outcome"] == "wrong"]
        body.append([s, len(r), o["solved"], f"{o['solved'] / len(r):.2f} [{lo:.2f}, {hi:.2f}]", o["wrong"],
                     sum(x["outcome"] == "wrong" and all(x["answer"]) for x in r), o["invalid"],
                     o["missing"], f"{st.mean(csr):.3f}" if csr else "–", f"{st.mean(ham):.2f}" if ham else "–",
                     f"{base[s]:.3f}", f"{st.median(x['output_tokens'] for x in r):,.0f}"])
        summary[s] = dict(o, n=len(r), csr_wrong=csr, hamming_wrong=ham)
    out += ["## Single LLM, complete puzzle", "", table(["split", "puzzles", "solved", "exact success [95% CI]", "wrong", "of which all switches on", "invalid",
            "missing", "mean CSR when wrong", "mean share of bits wrong", "majority-vote CSR", "median output tokens"], body),
            "CSR = fraction of clauses satisfied. Random guessing scores 7/8 = 0.875 in expectation.", ""]
    cell = defaultdict(list)
    for r in llm:
        cell[r["split"], r["n"]].append(r)
    out += ["## Single LLM by puzzle size", "", table(["split", "n", "solved", "median output tokens"],
            [[s, n, f"{sum(r['outcome'] == 'solved' for r in v)}/{len(v)}", f"{st.median(r['output_tokens'] for r in v):,.0f}"]
             for (s, n), v in sorted(cell.items(), key=lambda t: (list(SPLITS).index(t[0][0]), t[0][1]))])]

    fig_sweeps(sw)
    fig_dataset(ps)
    summary["spearman"] = fig_cross_solver(ver, ps)
    demo = next(p for p in ps["easy"] if p.n == 30)
    fig_allocation(demo, alloc[demo.id])
    if llm:
        fig_llm(llm, base)
    out += [f"Spearman rank correlation with Glucose conflicts: CaDiCaL {summary['spearman']['cadical_conflicts']:.2f}, "
            f"MiniSat {summary['spearman']['minisat_conflicts']:.2f}", ""]
    Path("results/tables.md").write_text("\n".join(out))
    Path("results/summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print("\n".join(out))
