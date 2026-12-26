# Results of plan v3

*2026-12-26. Rules: [`analysis_rules_v3.md`](analysis_rules_v3.md), frozen before any of these data were opened.
"Date" divides older from newer models, "family" is the typical error over 100 divisions of model families.
Corrected the same day after a second critical review; what changed is in [`log.md`](../log.md), R-056.*

## 1. Outcomes against the frozen rules

| Test | Rule | Outcome |
|---|---|---|
| C, 142 unseen models | R1: E10 off by at most 2.5 points on both splits | **Pass**, 1.2 and 2.3 |
| | R2: orders pairs under 2 points apart better than unchanged questions | **Pass, not robust**, 63% and 63% against 53% and 59%. See section 2 |
| | R3: stated error right within half to one and a half times | **Yes**, 0.89 and 1.34 |
| A2, MMLU to MMLU-Redux | A1: all kept questions within 0.10 logits on both splits | **Not supported**, 0.19 and 0.11. We predicted the opposite |
| | A2: dropping outliers is no better | **Supported**, 0.22 and 0.56 |
| D, 42 modern models, with working | D1: 10 options make questions harder by over 0.10 logits | **Holds**, 1.22 (1.03 to 1.46; 1.01 to 1.44 with every resample) |
| | D2: E10 passes both R1 and R2 | **Fails.** R1 passes (0.9 and 1.5 points), R2 fails (62% and 55% against 74% and 66%). We predicted a pass |
| | D3: linking through all kept questions is off by more than −0.10 | **Holds**, −0.82 (−1.20 to −0.62), 8.8 points |

## 2. Unseen models (study C)

"Unseen" means their answers were never opened before the rules were frozen. Most are not new kinds of model: 131 of 142 belong to a
family in the development set, and 25 answer MMLU almost like a development model (correlation above 0.9).

| Method (10 reruns, 300 questions unless noted) | Group, date | Group, family | One model, date | One model, family |
|---|---|---|---|---|
| Raw score | 32.6 | 32.7 | 33.2 | 33.1 |
| All kept questions (no reruns, all answers) | 15.2 | 15.0 | 16.4 | 15.8 |
| Unchanged questions only (no reruns, all answers) | 4.6 | 3.4 | 7.8 | 6.0 |
| Points: circle-arc | 1.5 | 3.1 | 9.8 | 8.0 |
| Points: line | 1.1 | 2.1 | 7.1 | 5.9 |
| **E10, points: equipercentile (the frozen recipe)** | **1.2** | **2.3** | **7.7** | **6.4** |
| Points: one shift | 1.0 | 1.8 | 6.6 | 5.4 |
| Logits: shift | 1.4 | 1.9 | 6.5 | 5.3 |
| Logits: slope | 1.2 | 2.1 | 7.4 | 5.7 |
| Logits: slope pulled to 1 | 1.2 | 1.9 | 7.0 | 5.5 |
| Unchanged questions plus reruns | 2.3 | 1.6 | 6.7 | 5.2 |

- **The recipe passed but was not the best.** A single shift in points, the simplest method, did better on all four errors here. On the
  development data it was worse (2.2 against 1.7 in the worst case). We do not switch after the fact. The lesson is that *rerunning
  a few models* works; which curve is drawn through them matters little.
- **How firm is the pass?** With more draws the family error is 2.0, and at most 2.3 when any one large family, or the near-copies of
  development models, are left out (`results/review_recipe.csv`). For families of a kind not seen here it is not established.
- **R2 is not robust.** Without the Mistral 7B family, or without models that answer nearly like a development model (above 0.8), unchanged
  questions order close pairs as well or better. The same holds for the 49 models tested on the June 2024 questions.
- **We understated the error for one model:** 3.6 and 4.0 stated, 7.7 and 6.4 found. Two models collapse under the chat template (one goes from
  80% to 11%). Without them it is 4.9 and 4.8, still above what we stated. Exploratory.
- **Unchanged questions alone did worse than before** (2.0 and 2.3 in the development set). They are not a safe choice.
- **The main finding repeats** (exploratory): the change from 4 to 10 options costs 1.24 logits (1.20 to 1.35).

## 3. A light revision (study A2)

5,321 questions kept their key and 100 got a new one, so 1.8% changed. Errors in logits, date / family
(`results/review_screens.csv`; families drawn again, so they differ slightly from the frozen run):

| Anchors used | Nothing changed | MMLU to Redux | MMLU to MMLU-Pro, 94% changed |
|---|---|---|---|
| All kept | 0.13 / 0.09 | 0.19 / 0.11 | −1.06 / 1.14 |
| Beyond 1.645 robust SD dropped, repeated (our rule) | 0.20 / 0.60 | 0.22 / 0.60 | −0.93 / 1.18 |
| The same, one pass | 0.17 / 0.25 | 0.19 / 0.24 | −0.99 / 1.14 |
| Beyond 2.7 robust SD dropped | 0.14 / 0.10 | 0.17 / 0.10 | −1.04 / 1.14 |
| Mantel-Haenszel | 0.07 / 0.09 | 0.12 / 0.11 | −0.88 / 0.93 |

- **Most of the error is there without any change.** This link between two groups of models is off by about
  1.5 points even when both answer the very same questions, so our 0.10 limit on the date split was out of its reach.
- **A tight, repeated outlier screen is harmful.** It keeps cutting until it settles on one side of a lopsided spread. Milder
  screens do no harm, and Mantel-Haenszel helps a little on the date split.
- **No screen rescues the link when most questions changed.** That holds for all of them.
- **For a change this small, linking gains little.** Reading the Redux score as an MMLU score is off by 1.4 and 1.3 points. All
  kept questions give 2.2 and 1.5, unchanged keys only 1.8 and 1.1.

## 4. When kept questions cannot warn you

Take the Rasch model, where only the gap between ability and difficulty matters. Suppose every kept question becomes harder by the
same amount *c*, and the new models are better than the old ones by *g*.
The new models' results on the kept questions then look exactly like those of models that are better by *g* − *c* on
questions that did not change. The two cases give the same data. Without a model that took both versions, or a question known to be
unchanged, nothing in the answers can tell them apart.

A change that is uneven can show, because outlier screens see questions that moved *differently* from the rest. In practice
that was a weak signal: in the development data our screen dropped 22 to 25% of the anchors on the date split whether none or all
of them had changed, and 10 to 19% on families (`results/anchor_grid.csv`).

## 5. A tool

[`R/link_versions.R`](../R/link_versions.R) links two answer tables through the models they share and states its own error. The first version crashed
with few shared models and could predict scores above 100%; both are fixed and tested. On real data the group error stayed
inside twice the stated error in 96 to 99% of draws with 10 shared models and 89 to 100% with 5 (`results/tool_calibration.csv`). It can badly understate the error for *one*
model when some runs have failed. It says "cannot tell" when there are too few shared models to judge the kept questions.

## 6. Modern models that show their working (study D)

45 hosted models answered 400 questions with 4 and with 10 options, and 200 unchanged questions twice (53,885 answers, 13.84 dollars).
42 models from 9 families were used, 589 questions. One model lost too many answers to server errors, one gave no letter
in 43% of replies, one scored under 30%. "Modern" is a loose word: a few are older or small open models.

| | First form | Second form |
|---|---|---|
| Changed questions, 4 then 10 options | 75.3% | 60.7% |
| Unchanged questions, asked twice | 65.0% | 65.4% |

- **The added options cost these models about as much as the earlier ones.** The size in logits depends on the method, so we measured all three sets
  the same three ways (`results/review_modern_size.csv`, changed minus unchanged questions):

  | | 134 development | 142 chat | 42 hosted |
  |---|---|---|---|
  | Points | 16.5 (14.6 to 18.5) | 17.3 (15.4 to 19.3) | 15.0 (12.3 to 17.5) |
  | Logits of the scores | 0.79 (0.70 to 0.89) | 0.80 (0.72 to 0.87) | 0.79 (0.64 to 0.94) |
  | Paired log odds | 1.04 (0.84 to 1.26) | 1.07 (0.90 to 1.26) | 1.52 (1.11 to 1.99) |

  All 42 lost points, and the 17 strongest
  lost as many (14 points) as the 9 weakest (15). So the effect is not an artefact of scoring by likelihood, nor of a different prompt.
- **It is robust** (exploratory, `results/review_modern.csv`). Any one family left out: 1.18 to 1.25. Only models that nearly always give
  a letter: 1.21. Small groups of models give lower values (0.82 and 1.00), but so do simulated answers with a known shift:
  the estimate reads low with few models. With all 42 it recovers 0.95 to 0.99 of a true 1.0.
- **The link through all kept questions breaks again**, by 8.8 and 10.1 points. That is less than the 15 of the other sets, in part because
  here 66% of the kept questions had changed instead of 94%.
- **Rerunning 10 models works for averages (0.9 and 1.5 points). Unchanged questions came closer** (0.2 and 0.7), ordered close
  pairs better, and need no reruns. The lead is not beyond doubt: they win in 88 of 100 divisions of the nine families, which overlap heavily, and in 71% of draws
  when models and questions are drawn again (`results/review_modern_duel.csv`). It is also partly built in: the 200 unchanged questions are a third of the old test. Scored on the
  other two thirds only, they still lead, 0.5 and 0.9 against 1.2 and 1.7 (exploratory, `results/review_modern_target.csv`).
- **Why unchanged questions did well here and not in study C** (4.6 and 3.4 points): see section 7.
- **What the comparison rests on.** Changed and unchanged questions differ in subject (60 against 3 in maths), so the shift is right only if an unchanged question stays as hard when
  asked again. It does: 65.0% and 65.4%.
- **How sure are the intervals?** The frozen script lost 179 of 1,000 resamples, because the outlier screen failed in them. With all of them the
  intervals are 1.01 to 1.44 and −1.22 to −0.62. With nine families they are rough.

**What the frozen plan says to conclude** (rules, section 6): the recipe passes in C and not in D, so we recommend it for the setting of C and
say where it falls short: it does not reliably order models that are close. Its typical error for group averages stayed under 2.5 points in every set.
Exploratory: a good set of questions known to be unchanged, asked in the same way, may do as well or better without reruns.

## 7. Why unchanged questions fail (exploratory)

In every set the new models answered the unchanged questions in both runs, so the error can be split in two (`R/why_unchanged.R`, in logits,
date split / average over family divisions):

| | 134 development | 142 chat | 42 hosted |
|---|---|---|---|
| Set-up of the two runs | different | different, chat template added | the same |
| The same models answer the same questions differently | −0.18 / −0.15 | −0.31 / −0.30 | +0.06 / +0.05 |
| The unchanged questions are not typical of the test | −0.01 / −0.01 | −0.10 / −0.01 | −0.05 / −0.02 |
| Same result on the same question in both runs | 81% | 78% | 93% |

So the wording of a question can stay the same while the test does not. When MMLU and MMLU-Pro were run with different examples, scoring and chat
templates, the same models lost 2.5 and 4.2 points on identical questions, and that error goes straight into the link. With one set-up it is
nearly gone. Rerunning older models takes in this change along with all others, which would explain why it was steadier.
We cannot say which part of the set-up is to blame: examples, template and scoring changed together.

## 8. Checked by a second program

Separate Python code from the per-model files gives, for the unseen models, 1.25 and 2.19 points and a shift of 1.25; for Redux,
0.19 and 0.11, and 0.13 and 0.09 with nothing changed; for study D, a shift of 1.217, link errors of −0.821 (all kept)
and −0.016 (unchanged), and 0.99 and 1.35 points for the recipe.

## 9. A real revision outside MMLU: LiveBench (study F)

Rules: [`analysis_rules_v4.md`](analysis_rules_v4.md). In November 2024 LiveBench replaced two tasks and kept four unchanged. 38 models, 218 kept, 75 removed, 50 added
questions. The link has to predict the new models' score on the removed questions.

| | Date | Family | Outcome |
|---|---|---|---|
| F1: kept questions, at most 4 points on both | 2.4 | 5.0 | **Fails.** We predicted a pass |
| F2: closer than reading the added questions as the removed ones | 2.4 against 23.7 | 5.0 against 22.2 | **Passes** |
| F3: rerunning 10 models (equipercentile), at most 4 points on both | 5.2 | 3.5 | **Fails.** We predicted a pass |

- **Why (exploratory, `results/livebench_why.csv`).** The kept questions are about code, typos and plot order; the removed ones are mostly word connections.
  Models' scores on the two correlate at 0.68, against 0.94 between two halves of the kept questions. When the kept questions predict *more questions of their own kind*, the error is
  1.4 and 1.6 points. The two o1 models matter most: far better at the removed tasks than their other scores suggest. Without them: 0.1 and 3.4.
- **Firm?** Other sets of family divisions give 4.7 to 5.0, and with 37 models and all added questions 5.1. A separate Python program gives −2.35 on the date split (−2.43 here) and
  4.3 on its own family divisions. All are over the limit.
- **Even so, the kept questions are far better than nothing.** The new connections puzzles were much harder than the old ones (29% against 52% for the parts as a whole), and a reader who
  compared the two scores directly would be off by 22 to 24 points.
- **Weak point:** 38 models from 11 families and 75 target questions. In simulation a sound link was off by 1.5 to 3.1 points here.
