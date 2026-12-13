"""Writes the slide files and speaker_notes.md next to this script."""
import json
from pathlib import Path

ROOT = Path(__file__).parent
IMG = dict(knobs="c00715928cccecb9922ff8a9e89b0929", dataset="1ea1de0fc5f5dded5e98147b1906bd2a",
           solvers="b96ce380a4e1ccf0a3ad4e23d1e76942", alloc="9567bcd271addeda0f075985c057ed59",
           csr="cf80e005c00214c452d73d1fd5c67dbd", tokens="cdf064ec97d58aa0b3870033ac715afb")


def img(name, w, h, alt):
    return f'<img src="/_blob/{IMG[name]}" alt="{alt}" style="width:{w}px; height:{h}px; object-fit:contain">'


CSS = """
:root { --ink:#14213d; --soft:#4a5568; --navy:#0e3d7e; --blue:#1b64be; --orange:#b8480f; --tint:#eef4fc; --line:#d5dfec; }
body { font-family:'Inter', Arial, sans-serif; color:var(--ink); }
section { background:#ffffff; padding:112px 128px 128px; display:flex; flex-direction:column; gap:40px; }
h1, h2, h3 { font-family:'Space Grotesk', Arial, sans-serif; }
h1 { font-size:96px; font-weight:600; line-height:1.05; }
h2 { font-size:56px; font-weight:600; line-height:1.1; color:var(--navy); }
h3 { font-size:36px; font-weight:600; line-height:1.2; }
p, ul, ol { font-size:32px; line-height:1.4; }
ul, ol { display:flex; flex-direction:column; gap:20px; }
table { font-size:30px; width:1664px; }
th { color:var(--soft); font-weight:600; }
.dark { background:#0e3d7e; color:#f4f8fe; }
.dark h1, .dark h2 { color:#f4f8fe; }
.row { display:flex; gap:40px; }
.col { display:flex; flex-direction:column; gap:28px; flex:1; }
.card { background:var(--tint); border-radius:16px; padding:36px; display:flex; flex-direction:column; gap:14px; flex:1; }
.card p { font-size:28px; color:var(--soft); }
.soft { color:var(--soft); }
.small { font-size:26px; color:var(--soft); }
.num { font-family:'Space Grotesk', Arial, sans-serif; font-size:120px; font-weight:600; line-height:1; color:var(--blue); }
.card .num { font-size:120px; color:var(--blue); }
.card .hot { color:var(--orange); }
.mono { font-family:'JetBrains Mono', 'Courier New', monospace; font-size:30px; line-height:1.5; }
.key { background:var(--navy); color:#f4f8fe; border-radius:16px; padding:28px 36px; font-size:34px; font-weight:600; }
"""

# (id, minutes, title for the notes file, body html, notes)
S = []


def slide(i, mins, title, body, notes, cls=""):
    S.append((i, mins, title, body, notes, cls))


slide("cover", 0.5, "Hard puzzle generation for distributed AI agents", """
<div style="flex:1"></div>
<h1>Hard puzzle generation for distributed AI agents</h1>
<p style="font-size:40px; color:#cfe0f7">Unique answers, measured difficulty, divided clues, and one model’s attempt at the whole puzzle</p>
<div style="flex:1"></div>
""", """Today I’ll show a small framework that generates logic puzzles for a future multi-agent study. I’ll cover how I guarantee one answer, how I measure difficulty, how I split the clues, and what happened when one model got the whole puzzle.""", "dark")

slide("answer", 1.5, "The question and the short answer", """
<h2>The question and the short answer</h2>
<p>Can we generate puzzles with exactly one answer and controllable hardness, divide their clues among agents, and measure how well one AI model solves them whole?</p>
<div class="row">
<div class="card"><p class="num">50</p><h3>certified puzzles</h3><p>Each has exactly one solution, confirmed by two solvers. Every clue split passes all four checks.</p></div>
<div class="card"><p class="num">0</p><h3>medium puzzles at 60 bits</h3><p>None of 4,000 candidates reached the medium band. Medium needed about 200 bits, hard about 400.</p></div>
<div class="card"><p class="num hot">5 of 50</p><h3>solved by the model</h3><p>All five had 20 or 30 bits. Puzzles that were easy for the solver but large still defeated it.</p></div>
</div>
""", """The motivation: twelve agents, three groups of four, each holding part of the clues to a secret code. Before studying whether they can cooperate, we need puzzles we can trust.

The short answer is yes for generation, hardness and distribution, with one surprise on each side. First, the suggested size of 20 to 60 bits is too small for the suggested difficulty bands. Second, the solver’s idea of difficulty was not a good guide to what the model could solve.

I’ll spend most of the time on how I know these things are true.""")

slide("puzzle", 1.5, "What a puzzle looks like", """
<h2>What a puzzle looks like</h2>
<div class="row">
<div class="col">
<h3>Warm-up: three switches</h3>
<p class="mono">x1 XOR x2 = 1<br>x2 = 0<br>x3 = x1</p>
<p>Only (1, 0, 1) works. Drop the second rule and (0, 1, 0) works too, so the answer is no longer unique.</p>
</div>
<div class="col">
<h3>The real format: strict 3-SAT</h3>
<p class="mono">(x1 OR NOT x3 OR x7)</p>
<p>Each clause has three different variables joined by OR. A code wins only if every clause is true.</p>
<p>No one-bit clues are used anywhere, because they would give away answers.</p>
</div>
</div>
<p class="key">A puzzle is valid only if exactly one code satisfies every clause.</p>
""", """The secret is a string of bits. Think of switches that are on or off.

In the warm-up, rule two says switch two is off, rule one then makes switch one on, and rule three copies it to switch three. Remove the middle rule and there are two answers.

The project uses 3-SAT. Every clause is an OR of exactly three different variables. A single clause tells you very little: it rules out one of the eight combinations of its three variables. The difficulty comes from combining hundreds of them.""")

slide("unique", 2, "Building a puzzle with one answer", """
<h2>Building a puzzle with one answer</h2>
<div class="row">
<div class="card"><h3>1. Plant</h3><p>Pick a secret code at random. Add random clauses that the code satisfies.</p></div>
<div class="card"><h3>2. Search</h3><p>Ask a solver for any <b>other</b> code that fits, by blocking the secret one.</p></div>
<div class="card"><h3>3. Repair</h3><p>Found one? Add a clause that it breaks and the secret code satisfies. Search again.</p></div>
<div class="card"><h3>4. Stop and pad</h3><p>When the solver proves there is no other code, add valid clauses up to a fixed count.</p></div>
</div>
<p class="key">Planting gives at least one answer. The solver’s proof gives at most one.</p>
<ul>
<li>The blocking clause stays inside the solver and is never published as a clue.</li>
<li>Padding is safe: clauses the secret code satisfies can only remove other answers.</li>
</ul>
""", """Planting a solution guarantees there is at least one answer, not that there is only one. So I use the solver to hunt for a second answer.

Each time it finds one, I add a normal three-variable clause chosen to break that wrong answer while keeping the real one. This is targeted: every repair clause removes at least one known wrong answer.

When the solver says no other answer exists, that is a proof, not a sample.

I then pad to an exact number of clauses. That keeps the clause-to-variable ratio identical across difficulty levels, so it is not a hidden variable in the comparison.

If asked why not just add random clauses until unique: near this ratio it takes many more clauses, and extra clauses make puzzles easier.""")

slide("example", 1.5, "A four-switch puzzle, solved by hand", """
<h2>A four-switch puzzle, solved by hand</h2>
<div class="row">
<p class="mono" style="width:760px">C1 &nbsp;NOT x3 OR x1 OR x4<br>C2 &nbsp;x2 OR NOT x3 OR NOT x1<br>C3 &nbsp;x3 OR NOT x4 OR NOT x2<br>C4 &nbsp;NOT x2 OR NOT x4 OR NOT x3<br>C5 &nbsp;x2 OR NOT x1 OR x3<br>C6 &nbsp;x4 OR NOT x2 OR NOT x1<br>C7 &nbsp;x3 OR x2 OR x1<br>C8 &nbsp;x4 OR NOT x2 OR x1</p>
<ol style="flex:1">
<li>Suppose x2 is on. C6 and C8 force x4 on. Then C3 and C4 contradict each other. So <b>x2 is off</b>.</li>
<li>With x2 off, C2 and C5 contradict each other if x1 is on. So <b>x1 is off</b>.</li>
<li>C7 now forces <b>x3 on</b>.</li>
<li>C1 now forces <b>x4 on</b>.</li>
</ol>
</div>
<p class="key">Answer: 0 0 1 1. Remove any one clause and a second answer appears.</p>
""", """This one came out of the generator, and then I removed every clause it could do without.

Walk through it: assume x2 is on, and look for trouble. C6 and C8 together say x4 must be on, whatever x1 is. C3 then needs x3 on and C4 needs x3 off. Contradiction, so x2 is off. The rest follows one step at a time.

That “suppose, follow, contradict, back up” step is what a SAT solver calls a conflict. Counting conflicts is how I’ll measure difficulty.

I checked this example by listing all 16 codes, with no solver. There are also 6- and 9-switch examples in the repository.""")

slide("leak", 1, "Planting can leak the answer", """
<h2>Planting can leak the answer</h2>
<p>Random clauses that agree with the secret code tilt towards it. Counting which sign each variable shows most often then reveals part of the answer without any reasoning.</p>
<table>
<tr><th style="width:46%">How clauses are sampled (n = 200)</th><th style="width:54%">Secret bits recovered by majority vote</th></tr>
<tr><td><b>Balanced, q = 0.618 (used here)</b></td><td><b>48%, no better than a coin flip</b></td></tr>
<tr><td>Partly balanced, q = 0.8</td><td>58%</td></tr>
</table>
<p>The fix is to pick clauses with one true literal more often, until each literal agrees with the secret code exactly half the time.</p>
""", """This is a trap in the suggested starting method. If you only keep clauses the secret code satisfies, the signs lean towards the secret code. A model could score well just by counting.

Weighting the number of true literals by powers of 0.618 cancels the lean. The number comes from solving for an agreement rate of exactly one half.

I also tried fully naive sampling, q equal to 1. Only 1 of 15 candidates became unique within the clause limit, so I don’t quote a figure for it.""")

slide("certify", 1.5, "How I know the puzzles are correct", """
<h2>How I know the puzzles are correct</h2>
<table>
<tr><th style="width:40%">Independent check, run on saved files</th><th style="width:60%">Result</th></tr>
<tr><td>MiniSat</td><td>50 of 50 proved unique</td></tr>
<tr><td>CaDiCaL</td><td>50 of 50 proved unique</td></tr>
<tr><td>Z3</td><td>41 proved unique, 9 hard ones timed out, none disagreed</td></tr>
<tr><td>Listing every code (small puzzles)</td><td>Matches the solvers on 300 formulas with 0, 1 or many answers</td></tr>
</table>
<h3>Every rejected candidate is logged</h3>
<p>242 candidates were tried and 50 kept. The hard level was the most expensive: 126 candidates for 10 puzzles, and 64 of those ran out of solver budget during the uniqueness check.</p>
""", """The generator proves uniqueness as it builds. Then a separate command reloads each file from disk and proves it again with other solvers. MiniSat plays no part in generation, so it is fully independent.

Z3 ran out of its ten-second limit on nine of the ten hard puzzles. I report that as a timeout, not a pass. That limit is in seconds, so a rerun can finish one more or one fewer.

I also tested the checkers themselves on formulas that are not unique, because a checker that always says yes would pass otherwise.

Budgets are counted in solver steps, not seconds, so the same candidates are accepted on any computer.""")

slide("measure", 1.5, "Measuring hardness by solver conflicts", """
<h2>Measuring hardness by solver conflicts</h2>
<p>A conflict is a dead end: the solver’s guesses contradict a clause and it has to back up. More conflicts mean more search.</p>
<table>
<tr><th style="width:22%">Level</th><th style="width:38%">Target conflicts</th><th style="width:40%">What it means</th></tr>
<tr><td>Easy</td><td>0–99</td><td>Little search</td></tr>
<tr><td>Medium</td><td>1,000–9,999</td><td>Noticeable search</td></tr>
<tr><td>Hard</td><td>100,000–999,999</td><td>Heavy search</td></tr>
</table>
<ul>
<li>Fixed solver: Glucose 4.1, default settings, fresh run on the published clauses.</li>
<li>Each puzzle is also solved as five scrambled copies: renamed, sign-flipped and reordered.</li>
<li>Kept only if the first run <b>and</b> the median of all six are in the band.</li>
</ul>
""", """I used the bands from the brief unchanged.

The solver is deterministic, so running it twice gives the same number. But rename the variables and the number changes, sometimes by more than ten times, even though the puzzle is logically identical. That is measurement noise.

So I require the median over six presentations to be in the band as well. This rejected ten puzzles that had only landed in the band by luck.""")

slide("knobs", 2, "Three knobs that change hardness", f"""
<h2>Three knobs that change hardness</h2>
{img("knobs", 1664, 524, "Three charts of solver conflicts on a log scale. Conflicts rise with the number of variables, fall as clauses per variable increase, and rise with cross-domain coupling before levelling off.")}
<div class="row">
<p style="flex:1.7"><b>Size:</b> median conflicts go from about 6 at 20 bits to about 63,000 at 400.</p>
<p style="flex:1"><b>More clauses:</b> easier, from about 1,500 down to 38.</p>
<p style="flex:1"><b>More coupling:</b> harder, about 36 times from 0.1 to 0.7.</p>
</div>
""", """Each panel changes one setting and holds the others. Fifteen puzzles per point, and nothing filtered by band. The vertical axis is logarithmic, and the shading shows the target bands.

Left: size is the strongest knob, and growth is roughly exponential. The last point is probably too low, because two of the fifteen ran out of budget and are missing.

Middle: more clauses make it easier. That surprises people. Extra clues let the solver rule things out sooner.

Right: coupling matters for the multi-agent story. When groups barely interact, the puzzle nearly falls apart into three small ones.

None of these guarantees the difficulty of a single puzzle. Look at the spread. That’s why I still measure and filter.""")

slide("small", 1.5, "The suggested size range is too small", """
<h2>The suggested size range is too small</h2>
<p>The brief suggests 20–60 variables. I searched the top of that range for a single medium puzzle.</p>
<div class="row">
<div class="card"><p class="num">4,000</p><p>candidates at 60 variables, over two clause ratios and two couplings</p></div>
<div class="card"><p class="num">211</p><p>conflicts in the hardest one found. Medium starts at 1,000.</p></div>
<div class="card"><p class="num hot">0</p><p>candidates in the medium band, and so none in the hard band</p></div>
</div>
<p class="key">I kept the difficulty bands and enlarged the puzzles: 200–250 bits for medium, 400–425 for hard.</p>
""", """The brief says to report it if a band can’t be filled, and not to quietly relax the definition. So here it is.

Modern solvers are very good at 60 variables. The hardest of four thousand took 211 conflicts, about a fifth of the way to medium.

I had two options: redefine medium, or use bigger puzzles. I kept the definitions and changed the size.

One caution: this covers random 3-SAT made by my generator. A specially structured puzzle family might do better at 60 variables. I haven’t shown that it’s impossible.""")

slide("dataset", 1.5, "The final dataset", f"""
<h2>The final dataset</h2>
<div class="row">
{img("dataset", 1050, 628, "Conflicts per puzzle for four groups. Easy and control sit below 100, medium between 1,000 and 10,000, hard above 100,000. Vertical lines show the range over scrambled copies.")}
<div class="col">
<p><b>15 easy, 15 medium, 10 hard.</b> Same generator, clause ratio 4.4 and coupling 0.30. Only size differs.</p>
<p style="color:#b8480f"><b>10 controls:</b> 200 bits like a medium puzzle, but as little solver effort as an easy one.</p>
<p>Two other solvers rank the puzzles almost the same way: rank correlation 0.98 (MiniSat) and 0.90 (CaDiCaL).</p>
</div>
</div>
""", """Each dot is one puzzle’s first run. The line is the range over its scrambled copies.

The three levels are clearly separated as groups. Single puzzles move around, and some lines reach outside their band.

I have ten hard puzzles, not fifteen. That’s the low end of the requested range, and it took about fifty minutes of computing on eight cores.

The orange group is my addition. In the main dataset, hard puzzles are also big puzzles, so I couldn’t tell which one matters to a language model. The controls break that link: big but easy for the solver. Keep them in mind.

There’s a backup slide with the second-solver charts.""")

slide("split", 2, "Dividing the clues among twelve agents", f"""
<h2>Dividing the clues among twelve agents</h2>
<div class="row">
{img("alloc", 1180, 525, "Heat map of twelve agents by thirty variables. Each group of four agents mostly holds clauses about its own domain of ten variables, with a few clauses reaching into other domains.")}
<div class="col">
<p><b>1.</b> Split variables into three domains.</p>
<p><b>2.</b> Give each clause to the group that owns most of its variables.</p>
<p><b>3.</b> Shuffle and deal evenly to four agents.</p>
</div>
</div>
<p class="key">Coupling target 0.30 ± 0.02. Measured on the final puzzles: 0.300 to 0.307.</p>
<p class="small">Shown: one easy puzzle with 30 variables and 132 clauses. Darker cells mean more clauses about that variable.</p>
""", """Rows are agents, columns are variables. The dark blocks on the diagonal are each group’s own domain. The faint cells off the diagonal are cross-domain clauses. They’re what ties the groups together.

Coupling is the share of clauses that touch more than one domain. The repair step adds clauses, which could pull coupling away from its target. So for each new clause I choose local or cross-domain by whichever keeps the running share on target, and that applies to repairs as well.

The number of groups and the agents per group are separate inputs, and group sizes can differ.""")

slide("checks", 1.5, "Checking the split", """
<h2>Checking the split</h2>
<div class="row">
<div class="col">
<h3>All 50 allocations pass</h3>
<ul>
<li>Every clause is given out exactly once.</li>
<li>All agents together rebuild the full puzzle.</li>
<li>No agent holds everything.</li>
<li>No group can settle its own variables alone: each has at least two local answers.</li>
</ul>
</div>
<div class="col">
<h3>Some settings cannot work</h3>
<ul>
<li><b>One group:</b> it holds every clue, so it knows the answer.</li>
<li><b>Zero coupling:</b> groups are independent, so a unique puzzle makes each group unique.</li>
<li><b>Tiny domains:</b> 9 variables in 3 groups needs 28 local clauses, but only 21 exist.</li>
</ul>
</div>
</div>
<p class="key">Passing is a low bar: in the dense control puzzles, a group can typically fix about half its variables alone.</p>
""", """The tests also break allocations on purpose, by dropping a clause, duplicating one, or giving one agent everything, and confirm that the checks notice.

The zero-coupling case is worth a moment. If no clause crosses groups, the puzzle is three separate puzzles. If the whole has one answer, each part must have one answer. So local ambiguity is impossible, and the check correctly fails.

The fourth check only asks for two local answers, which is weak. So I also count how many variables a group can pin down alone. For easy, medium and hard the median is zero. For the dense controls it’s about half. A multi-agent study should watch that number.""")

slide("setup", 1, "Giving one model the whole puzzle", """
<h2>Giving one model the whole puzzle</h2>
<div class="row">
<div class="col">
<h3>The same for every puzzle</h3>
<ul>
<li>Claude Sonnet 5, medium effort</li>
<li>One attempt, no tools, no code</li>
<li>Up to 128,000 output tokens, reasoning included</li>
<li>The same instructions and answer format</li>
</ul>
</div>
<div class="col">
<h3>Never shown to the model</h3>
<ul>
<li>The secret code</li>
<li>The difficulty label or conflict count</li>
<li>Anything from the solver</li>
</ul>
</div>
</div>
<p class="key">Answers are scored as solved, wrong, invalid (malformed) or missing (no answer within the budget).</p>
""", """This is a baseline: one model, full information.

Tools are switched off, because with code it could simply run a SAT solver.

The answer is a signed list, such as 1, minus 2, 3. That way each switch is named, and a miscounted string of zeros and ones doesn’t ruin a good answer.

One detail I had to fix: the command-line tool continues a reply after it hits the output cap, up to four parts. I found that in a pilot on separate puzzles, and set the cap so the total is the same for every puzzle.""")

slide("results", 2, "Success falls off between 20 and 40 bits", """
<h2>Success falls off between 20 and 40 bits</h2>
<table>
<tr><th style="width:18%">Level</th><th style="width:15%">Solved</th><th style="width:21%">95% interval</th><th style="width:14%">Wrong</th><th style="width:14%">Invalid</th><th style="width:18%">Missing</th></tr>
<tr><td>Easy</td><td><b>5 of 15</b></td><td>15–58%</td><td>0</td><td>0</td><td>10</td></tr>
<tr><td>Medium</td><td>0 of 15</td><td>0–20%</td><td>13</td><td>2</td><td>0</td></tr>
<tr><td>Hard</td><td>0 of 10</td><td>0–28%</td><td>10</td><td>0</td><td>0</td></tr>
<tr><td>Control</td><td>0 of 10</td><td>0–28%</td><td>10</td><td>0</td><td>0</td></tr>
</table>
<h3>Inside the easy level</h3>
<div class="row">
<div class="card"><h3>3 of 3</h3><p>20 bits</p></div>
<div class="card"><h3>2 of 3</h3><p>30 bits</p></div>
<div class="card"><h3>0 of 3</h3><p>40 bits</p></div>
<div class="card"><h3>0 of 3</h3><p>50 bits</p></div>
<div class="card"><h3>0 of 3</h3><p>60 bits</p></div>
</div>
""", """Five solved out of fifty, all in the easy level, all at 20 or 30 bits.

The intervals are wide because the samples are small. Zero out of ten is still compatible with a true rate of up to about 28 percent.

Look at the last column. On easy puzzles the model was never wrong. The ten failures are all “missing”: it spent the full 128,000 tokens and never gave an answer. So I can’t say it couldn’t solve 40 bits, only that it couldn’t within this budget.

To a solver, every one of these easy puzzles is trivial, at most 33 conflicts.""")

slide("control", 1.5, "Easy for the solver is not easy for the model", """
<h2>Easy for the solver is not easy for the model</h2>
<table>
<tr><th style="width:34%">Group</th><th style="width:22%">Variables</th><th style="width:24%">Median conflicts</th><th style="width:20%">Solved</th></tr>
<tr><td>Easy, 20–30 bits</td><td>20–30</td><td>4.5</td><td><b>5 of 6</b></td></tr>
<tr><td>Easy, 40–60 bits</td><td>40–60</td><td>22</td><td>0 of 9</td></tr>
<tr style="background:#fdeee6"><td><b>Control</b></td><td><b>200</b></td><td><b>54</b></td><td><b>0 of 10</b></td></tr>
<tr><td>Medium</td><td>200–250</td><td>3,645</td><td>0 of 15</td></tr>
</table>
<p class="key">Low solver effort is not enough. Size, or the length of the clue list, decided the outcome here.</p>
<p class="soft">What this does not show: whether conflicts matter at sizes the model <b>can</b> solve. Both 200-bit groups score zero, so they can’t be told apart.</p>
""", """This is why I built the controls. They sit in the solver’s easy band, with a median of 54 conflicts, but have 200 variables. If solver effort were what mattered, the model should do about as well as on the easy puzzles. It solved none.

Why would they differ? A solver does thousands of tiny bookkeeping steps per second without error. The model has to track every clause in text, so size costs it directly.

Two honest limits. The controls also have more clauses, 1,600 against 880, so I can’t separate variable count from prompt length. And because both big groups score zero, I can’t say solver effort never matters. The right test would be puzzles of about 25 to 30 variables with low and high conflict counts.""")

slide("failures", 2, "At scale, the model stops searching", f"""
<h2>At scale, the model stops searching</h2>
<div class="row">
{img("csr", 1060, 546, "Histogram of the fraction of clauses satisfied by 33 wrong answers. Most sit near 0.875, the score of a random guess. All fall below the majority vote average of 0.93.")}
<div class="col">
<p class="num" style="color:#b8480f">26 of 33</p>
<p>wrong answers were simply “every switch on”.</p>
<p>The typical hard puzzle got about 1,400 tokens of work. The typical easy one used the full 128,000.</p>
</div>
</div>
<p class="key">87% of clauses satisfied sounds close, but a random guess scores 87.5%. Counting signs scores 93%.</p>
""", """This is the second required measure: how many clauses a wrong answer satisfies.

Eighty-seven percent looks like near success. It isn’t. A three-part OR is false in only one of eight cases, so a random guess satisfies seven eighths, 87.5 percent.

The dotted line is a simple majority vote: set each switch to the sign it shows most often. It beats almost everything the model did.

When I looked at the raw answers, 26 of the 33 were all switches on. In several replies the model said the puzzle was too big to do by hand, then gave a default.

So there are two kinds of failure: up to 60 bits it runs out of budget while trying, and at 200 or more it mostly doesn’t try. Anyone using clause satisfaction as a progress score should show the random baseline beside it.""")

slide("limits", 1.5, "What I would not claim", """
<h2>What I would not claim</h2>
<table>
<tr><th style="width:30%">Limit</th><th style="width:70%">Why it matters</th></tr>
<tr><td><b>Small samples</b></td><td>Three puzzles per size in the easy level, 10–15 per level overall</td></tr>
<tr><td><b>One model, one prompt</b></td><td>One effort level and one attempt. A bigger budget might solve 40–60 bits</td></tr>
<tr><td><b>Size and prompt length</b></td><td>They grow together, so I can’t say which one hurts the model</td></tr>
<tr><td><b>Hard puzzles are selected</b></td><td>Half the candidates ran out of budget, so the hardest are probably missing</td></tr>
<tr><td><b>Hardness is per solver</b></td><td>Levels hold up as groups, but a single puzzle can shift band</td></tr>
</table>
""", """If I had to pick the two that matter most: the sample sizes, and the fact that this is one model with one setting.

The selection point is subtle. A hard puzzle needs an expensive uniqueness proof, and half the hard candidates ran out of budget. The ones that survived probably lean towards the easier end of the hard band.

On tooling: the model calls went through the Claude Code command line with tools off. It adds a short wrapper of its own to each request. The repository also has a direct API version with the same prompts.""")

slide("next", 1, "What the multi-agent study should use", """
<h2>What the multi-agent study should use</h2>
<div style="display:flex; flex-direction:column; gap:36px">
<p style="font-size:40px"><b>Start at 20–40 bits.</b> One agent sometimes succeeds there, so a team has room to do better or worse.</p>
<p style="font-size:40px"><b>Set difficulty by the model’s own success rate.</b> Use conflicts as a description, not as the scale.</p>
<p style="font-size:40px"><b>Vary coupling.</b> It controls how much the groups must tell each other, and the generator hits the target closely.</p>
<p style="font-size:40px"><b>Report three baselines.</b> Random guess, majority vote and one agent with everything.</p>
</div>
""", """The generator, the uniqueness proofs and the distribution are ready to use. What I’d change is how difficulty is chosen.

If one agent always scores zero, you can’t tell whether cooperation helps. The useful range for this model is roughly 20 to 40 bits.

My next experiment would be 20 to 40 bits in small steps, with more puzzles per step, and low- and high-conflict puzzles at the same size.

Thank you. I’m happy to take questions.""", "dark")

slide("backup", 0, "Backup: other solvers agree on the ranking", f"""
<h2>Backup: other solvers agree on the ranking</h2>
{img("solvers", 1400, 628, "Two scatter plots of Glucose conflicts against CaDiCaL and MiniSat conflicts on log scales. Points follow the diagonal, with more scatter for CaDiCaL.")}
<p>Rank correlation with Glucose: 0.98 for MiniSat, 0.90 for CaDiCaL. CaDiCaL usually needs fewer conflicts on the hard puzzles.</p>
""", """Use this if someone asks whether hardness depends on the solver. MiniSat and Glucose are closely related, so their agreement is expected. CaDiCaL is the more independent comparison. One hard puzzle took it fewer than 10,000 conflicts.""")


def main():
    out = ROOT / "project"
    (out / "slides").mkdir(parents=True, exist_ok=True)
    order = [s[0] for s in S]
    deck = dict(v=5, createdOnFiles=dict(v=1, at="2026-12-13T00:19:39Z"), lists="css",
                format=dict(v=1, shared=["project/deck.css"]),
                title="Hard puzzle generation for distributed AI agents", order=order, cover="cover",
                sections=dict(intro=dict(description="The question, the answer and what a puzzle is", start="cover"),
                              gen=dict(description="Generating puzzles with exactly one answer", start="unique"),
                              hard=dict(description="Measuring and controlling hardness", start="measure"),
                              dist=dict(description="Dividing clues among groups and agents", start="split"),
                              llm=dict(description="One model on the complete puzzle", start="setup"),
                              end=dict(description="Limits and next steps", start="limits")),
                faces={k: dict(family=f, href="https://fonts.googleapis.com/css2?family=" + q + "&display=swap") for k, f, q in (
                    ("space-grotesk", "Space Grotesk", "Space+Grotesk:wght@300..700"),
                    ("inter", "Inter", "Inter:wght@400;600;700"),
                    ("jetbrains-mono", "JetBrains Mono", "JetBrains+Mono:wght@400;600"))},
                designSystems=[])
    (out / "deck.json").write_text(json.dumps(deck, indent=1, ensure_ascii=False))
    (out / "deck.css").write_text(CSS.strip() + "\n")
    notes, t = ["# Speaker notes", "", f"Planned time: {sum(s[1] for s in S):g} minutes, before questions.", ""], 0
    for k, (i, mins, title, body, note, cls) in enumerate(S, 1):
        c = f' class="{cls}"' if cls else ""
        stamp = f"[{mins:g} min, starts at {int(t)}:{int(t % 1 * 60):02d}]" if mins else "[backup]"
        (out / "slides" / f"{i}.html").write_text(
            f'<section id="{i}"{c}>{body}<aside>{stamp}\n\n{note}</aside>\n</section>\n')
        notes += [f"## {k}. {title}", "", f"*{stamp[1:-1]}*", "", note, ""]
        t += mins
    (ROOT / "speaker_notes.md").write_text("\n".join(notes))
    print(len(S), "slides,", t, "minutes")


main()
