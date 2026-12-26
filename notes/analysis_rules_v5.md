# Rules for study G: hard maths problems, original and changed (MATH-Perturb)

*Part 1, the pilot: written 2026-12-26 before any model was asked. Part 2, the full test, follows after the pilot and is pushed before a changed form is asked.*

## Why

LiveBench tested kept questions that did not change. This study goes back to kept questions that *did* change, outside MMLU, with working shown and free answers instead of
options. Each of 279 hard problems has three forms: the original, a simple change (same method still works) and a hard change (it no longer does).

## Part 1: the pilot

- 12 of the study D models, small to large, on 100 original problems drawn at random. No changed form is asked, so the pilot cannot show whether changes matter.
- Same providers as study D, temperature 0, at most 3,000 tokens, final answer in `\boxed{}`. A reply without an answer counts as wrong. Spending stops at 3 dollars.
- Answers are compared by value, not by text: `python/math_check.py`. One problem (1229) is left out because its key can only be compared as text.

**Go on to the full test if**
1. the average score is between 30% and 85%, so there is room to fall and to rise;
2. fewer than 10% of replies lack an answer;
3. of 120 graded replies read by hand, at most 2% are graded wrongly.

If a rule fails, we change the design and pilot again, or drop the study.

**Known weak points.** The originals come from MATH, which many models have probably seen in training. A drop on the changed forms is then partly lost memory. For linking this
makes no difference, since a kept question that got harder for either reason breaks the link the same way. The problems are few, and the change was made by researchers, not
by a benchmark's new version.

### Outcome of the pilot (2026-12-26, 0.43 dollars)

| Check | Result | |
|---|---|---|
| Average score 30% to 85% | 64% (models from 25% to 88%) | Pass |
| Fewer than 10% without an answer | 7.7%, nearly all cut off at 3,000 tokens | Pass |
| At most 2% graded wrongly | 1 of 130 answers compared with the key by hand. Of the 355 marked wrong at that point, all that were not plain numbers were then looked at too; no other mistake | Pass |

- The pooled figures leave out two models, which will not be in the full run. Amazon blocked 26 of 100 replies of Nova Lite. DeepSeek V3-0324 was so slow at its provider that I stopped it after 28 replies.
  With both, 7.4% lack an answer.
- Gemma 3 27B had answered 88 of 100 when the pilot was stopped, Llama 3.2 3B 99.
- The one grading mistake (a formula followed by "for x > 3") is fixed in the checker.
- In three models 10% to 20% of replies were cut off. They count as wrong in every form.
- Results: [`results/maths_pilot.csv`](../results/maths_pilot.csv).

## Part 2: the full test

**Never run.** Withdrawn on 2026-12-26 before any of these answers was asked; a new plan ([`research_plan_v4.md`](research_plan_v4.md)) comes first.

*Frozen 2026-12-26, before any changed form, second run or answer-only reply was asked. Script: [`R/maths_analysis.R`](../R/maths_analysis.R).*

**What it tests.** Our working thesis says kept questions link two versions only if they (1) did not change, (2) are asked the same way and (3) measure the same skills as the
questions they stand in for. Conditions 2 and 3 came from looking at earlier data. Here each is broken on purpose, one at a time, with a control.

**Runs.** 278 problems, five times each, 39 models: original; original again; simple change; hard change; original with "only the final answer, no working". Everything else as in
the pilot. Forms are mixed at random. All originals are asked anew. The 39 are the models used in study D without the two Amazon models and DeepSeek V3-0324.

**Building two versions.** For each division of the models into old and new, the problems are divided at random: half are kept, a quarter only in version 1, a quarter only
in version 2. Old models count as having taken version 1, new models version 2. Because every model took everything, the true answer is known. As before: one division by release
month (40 random divisions of the problems) and 100 divisions by family.

| Case | Kept questions in version 2 | Broken |
|---|---|---|
| Unchanged | Original again | Nothing (control) |
| Simple change | Simple form | 1, mildly |
| Hard change | Hard form | 1 |
| Answer only | Original, answer only; the added questions too | 2 |
| General questions, linked by maths | Original maths problems, again. The other questions are MMLU questions from study D | 3 |
| General questions, linked by general questions | Unchanged MMLU questions asked twice in study D, same target | Nothing (control for 3) |

**Target.** The new models' average on version 1, in points; in the last two rows, on the removed MMLU questions only. Link: Stocking-Lord through all kept questions.

| Rule | Met if | Prediction |
|---|---|---|
| **G1** | Unchanged: typical error at most 2.5 points on both kinds of division | Met |
| **G2** | Hard change: above 2.5 points and above the control on both, and the 95% interval of the change in difficulty lies wholly beyond 0.1 logits | Met |
| **G3** | Answer only: the same test | Met |
| **G4** | General questions linked by maths: above 2.5 points and above its control on both | Met, but uncertain |
| **G5** | The recipe (10 older models rerun, equipercentile): at most 2.5 points on both, for the hard change and for answer only | Met |

**Reading the outcome.** The thesis holds here only if G1 to G4 are all met. If G1 fails, the test itself is not good enough and G2 to G4 say nothing. If one of G2 to G4 fails, that condition is dropped or
narrowed. The simple change is reported without a rule.

**What the test can show** (40 simulated studies each, [`results/design_maths.csv`](../results/design_maths.csv)). With nothing wrong, G1 is met in all of them and G2 to G4 in none. With changes of 0.8 and 1 logits, G2 and G3 are always
met. G4 is met in about half when maths and general skill correlate at 0.7, so a miss on G4 is weak evidence against condition 3. G5 is met in about three quarters even when the recipe works as it should.

**Already known.** The MMLU answers of study D have been analysed before, and the link through its unchanged questions was good (0.2 and 0.7 points). The maths answers are new.

**Missing data.** A refused or failed reply is missing, not wrong. A model needs 95% of its replies and at least 15% right on the originals. Problems that a used model lacks are dropped. At least
30 models and 200 problems are needed. An unfinished run is not analysed.

## Changes after freezing

| Date | Change | Reason | Before the answers were read? |
|---|---|---|---|
