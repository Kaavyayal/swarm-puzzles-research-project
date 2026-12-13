# Speaker notes

Planned time: 28.5 minutes, before questions.

## 1. Hard puzzle generation for distributed AI agents

*0.5 min, starts at 0:00*

Today I’ll show a small framework that generates logic puzzles for a future multi-agent study. I’ll cover how I guarantee one answer, how I measure difficulty, how I split the clues, and what happened when one model got the whole puzzle.

## 2. The question and the short answer

*1.5 min, starts at 0:30*

The motivation: twelve agents, three groups of four, each holding part of the clues to a secret code. Before studying whether they can cooperate, we need puzzles we can trust.

The short answer is yes for generation, hardness and distribution, with one surprise on each side. First, the suggested size of 20 to 60 bits is too small for the suggested difficulty bands. Second, the solver’s idea of difficulty was not a good guide to what the model could solve.

I’ll spend most of the time on how I know these things are true.

## 3. What a puzzle looks like

*1.5 min, starts at 2:00*

The secret is a string of bits. Think of switches that are on or off.

In the warm-up, rule two says switch two is off, rule one then makes switch one on, and rule three copies it to switch three. Remove the middle rule and there are two answers.

The project uses 3-SAT. Every clause is an OR of exactly three different variables. A single clause tells you very little: it rules out one of the eight combinations of its three variables. The difficulty comes from combining hundreds of them.

## 4. Building a puzzle with one answer

*2 min, starts at 3:30*

Planting a solution guarantees there is at least one answer, not that there is only one. So I use the solver to hunt for a second answer.

Each time it finds one, I add a normal three-variable clause chosen to break that wrong answer while keeping the real one. This is targeted: every repair clause removes at least one known wrong answer.

When the solver says no other answer exists, that is a proof, not a sample.

I then pad to an exact number of clauses. That keeps the clause-to-variable ratio identical across difficulty levels, so it is not a hidden variable in the comparison.

If asked why not just add random clauses until unique: near this ratio it takes many more clauses, and extra clauses make puzzles easier.

## 5. A four-switch puzzle, solved by hand

*1.5 min, starts at 5:30*

This one came out of the generator, and then I removed every clause it could do without.

Walk through it: assume x2 is on, and look for trouble. C6 and C8 together say x4 must be on, whatever x1 is. C3 then needs x3 on and C4 needs x3 off. Contradiction, so x2 is off. The rest follows one step at a time.

That “suppose, follow, contradict, back up” step is what a SAT solver calls a conflict. Counting conflicts is how I’ll measure difficulty.

I checked this example by listing all 16 codes, with no solver. There are also 6- and 9-switch examples in the repository.

## 6. Planting can leak the answer

*1 min, starts at 7:00*

This is a trap in the suggested starting method. If you only keep clauses the secret code satisfies, the signs lean towards the secret code. A model could score well just by counting.

Weighting the number of true literals by powers of 0.618 cancels the lean. The number comes from solving for an agreement rate of exactly one half.

I also tried fully naive sampling, q equal to 1. Only 1 of 15 candidates became unique within the clause limit, so I don’t quote a figure for it.

## 7. How I know the puzzles are correct

*1.5 min, starts at 8:00*

The generator proves uniqueness as it builds. Then a separate command reloads each file from disk and proves it again with other solvers. MiniSat plays no part in generation, so it is fully independent.

Z3 ran out of its ten-second limit on nine of the ten hard puzzles. I report that as a timeout, not a pass. That limit is in seconds, so a rerun can finish one more or one fewer.

I also tested the checkers themselves on formulas that are not unique, because a checker that always says yes would pass otherwise.

Budgets are counted in solver steps, not seconds, so the same candidates are accepted on any computer.

## 8. Measuring hardness by solver conflicts

*1.5 min, starts at 9:30*

I used the bands from the brief unchanged.

The solver is deterministic, so running it twice gives the same number. But rename the variables and the number changes, sometimes by more than ten times, even though the puzzle is logically identical. That is measurement noise.

So I require the median over six presentations to be in the band as well. This rejected ten puzzles that had only landed in the band by luck.

## 9. Three knobs that change hardness

*2 min, starts at 11:00*

Each panel changes one setting and holds the others. Fifteen puzzles per point, and nothing filtered by band. The vertical axis is logarithmic, and the shading shows the target bands.

Left: size is the strongest knob, and growth is roughly exponential. The last point is probably too low, because two of the fifteen ran out of budget and are missing.

Middle: more clauses make it easier. That surprises people. Extra clues let the solver rule things out sooner.

Right: coupling matters for the multi-agent story. When groups barely interact, the puzzle nearly falls apart into three small ones.

None of these guarantees the difficulty of a single puzzle. Look at the spread. That’s why I still measure and filter.

## 10. The suggested size range is too small

*1.5 min, starts at 13:00*

The brief says to report it if a band can’t be filled, and not to quietly relax the definition. So here it is.

Modern solvers are very good at 60 variables. The hardest of four thousand took 211 conflicts, about a fifth of the way to medium.

I had two options: redefine medium, or use bigger puzzles. I kept the definitions and changed the size.

One caution: this covers random 3-SAT made by my generator. A specially structured puzzle family might do better at 60 variables. I haven’t shown that it’s impossible.

## 11. The final dataset

*1.5 min, starts at 14:30*

Each dot is one puzzle’s first run. The line is the range over its scrambled copies.

The three levels are clearly separated as groups. Single puzzles move around, and some lines reach outside their band.

I have ten hard puzzles, not fifteen. That’s the low end of the requested range, and it took about fifty minutes of computing on eight cores.

The orange group is my addition. In the main dataset, hard puzzles are also big puzzles, so I couldn’t tell which one matters to a language model. The controls break that link: big but easy for the solver. Keep them in mind.

There’s a backup slide with the second-solver charts.

## 12. Dividing the clues among twelve agents

*2 min, starts at 16:00*

Rows are agents, columns are variables. The dark blocks on the diagonal are each group’s own domain. The faint cells off the diagonal are cross-domain clauses. They’re what ties the groups together.

Coupling is the share of clauses that touch more than one domain. The repair step adds clauses, which could pull coupling away from its target. So for each new clause I choose local or cross-domain by whichever keeps the running share on target, and that applies to repairs as well.

The number of groups and the agents per group are separate inputs, and group sizes can differ.

## 13. Checking the split

*1.5 min, starts at 18:00*

The tests also break allocations on purpose, by dropping a clause, duplicating one, or giving one agent everything, and confirm that the checks notice.

The zero-coupling case is worth a moment. If no clause crosses groups, the puzzle is three separate puzzles. If the whole has one answer, each part must have one answer. So local ambiguity is impossible, and the check correctly fails.

The fourth check only asks for two local answers, which is weak. So I also count how many variables a group can pin down alone. For easy, medium and hard the median is zero. For the dense controls it’s about half. A multi-agent study should watch that number.

## 14. Giving one model the whole puzzle

*1 min, starts at 19:30*

This is a baseline: one model, full information.

Tools are switched off, because with code it could simply run a SAT solver.

The answer is a signed list, such as 1, minus 2, 3. That way each switch is named, and a miscounted string of zeros and ones doesn’t ruin a good answer.

One detail I had to fix: the command-line tool continues a reply after it hits the output cap, up to four parts. I found that in a pilot on separate puzzles, and set the cap so the total is the same for every puzzle.

## 15. Success falls off between 20 and 40 bits

*2 min, starts at 20:30*

Five solved out of fifty, all in the easy level, all at 20 or 30 bits.

The intervals are wide because the samples are small. Zero out of ten is still compatible with a true rate of up to about 28 percent.

Look at the last column. On easy puzzles the model was never wrong. The ten failures are all “missing”: it spent the full 128,000 tokens and never gave an answer. So I can’t say it couldn’t solve 40 bits, only that it couldn’t within this budget.

To a solver, every one of these easy puzzles is trivial, at most 33 conflicts.

## 16. Easy for the solver is not easy for the model

*1.5 min, starts at 22:30*

This is why I built the controls. They sit in the solver’s easy band, with a median of 54 conflicts, but have 200 variables. If solver effort were what mattered, the model should do about as well as on the easy puzzles. It solved none.

Why would they differ? A solver does thousands of tiny bookkeeping steps per second without error. The model has to track every clause in text, so size costs it directly.

Two honest limits. The controls also have more clauses, 1,600 against 880, so I can’t separate variable count from prompt length. And because both big groups score zero, I can’t say solver effort never matters. The right test would be puzzles of about 25 to 30 variables with low and high conflict counts.

## 17. At scale, the model stops searching

*2 min, starts at 24:00*

This is the second required measure: how many clauses a wrong answer satisfies.

Eighty-seven percent looks like near success. It isn’t. A three-part OR is false in only one of eight cases, so a random guess satisfies seven eighths, 87.5 percent.

The dotted line is a simple majority vote: set each switch to the sign it shows most often. It beats almost everything the model did.

When I looked at the raw answers, 26 of the 33 were all switches on. In several replies the model said the puzzle was too big to do by hand, then gave a default.

So there are two kinds of failure: up to 60 bits it runs out of budget while trying, and at 200 or more it mostly doesn’t try. Anyone using clause satisfaction as a progress score should show the random baseline beside it.

## 18. What I would not claim

*1.5 min, starts at 26:00*

If I had to pick the two that matter most: the sample sizes, and the fact that this is one model with one setting.

The selection point is subtle. A hard puzzle needs an expensive uniqueness proof, and half the hard candidates ran out of budget. The ones that survived probably lean towards the easier end of the hard band.

On tooling: the model calls went through the Claude Code command line with tools off. It adds a short wrapper of its own to each request. The repository also has a direct API version with the same prompts.

## 19. What the multi-agent study should use

*1 min, starts at 27:30*

The generator, the uniqueness proofs and the distribution are ready to use. What I’d change is how difficulty is chosen.

If one agent always scores zero, you can’t tell whether cooperation helps. The useful range for this model is roughly 20 to 40 bits.

My next experiment would be 20 to 40 bits in small steps, with more puzzles per step, and low- and high-conflict puzzles at the same size.

Thank you. I’m happy to take questions.

## 20. Backup: other solvers agree on the ranking

*backup*

Use this if someone asks whether hardness depends on the solver. MiniSat and Glucose are closely related, so their agreement is expected. CaDiCaL is the more independent comparison. One hard puzzle took it fewer than 10,000 conflicts.
