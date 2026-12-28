# Results of the frozen test on the function-calling leaderboard

*Opened once, on 28 December 2026, by the rules in [`rules_v6_frozen.md`](rules_v6_frozen.md). A second program gives the same verdicts, and a separate check rebuilt every number of the five cases from the maintainers' raw files. Changes are written as new minus old: a plus sign means that the score rose.*

## 1. What the frozen tests say

**Our claim is not confirmed.**

| Case | What the maintainers changed | Test | Points | Interval that decides | Verdict |
|---|---|---|---|---|---|
| B1, October 2024 | Questions; same set-up | T1 | 4.4 | −3.6 to 12.3 | undecided |
| B3, December 2024 | Questions; same set-up | T1 | 2.2 | −0.5 to 4.8 | undecided |
| B0, August 2024 | Temperature, some words of the prompt | T2 | +0.8 | −0.3 to 2.0 | fails: they stay |
| B2, December 2024 | Two passages of the prompt | T2 | −0.1 | −1.3 to 1.2 | fails: they stay |
| B4, August 2025 | Form of the tool descriptions | T2 | 0.0 | −1.1 to 1.1 | fails: they stay |
| B0 | | T3 | −0.5 | −1.7 to 0.7 | fails |
| B2 | | T3 | −1.2 | −2.6 to 0.2 | fails |
| B4 | | T3 | −0.5 | | not eligible |

- **T1, same set-up: not settled on this leaderboard** (undecided in 2 of 2 cases). Identical questions were not shown to predict the rest of the old test as well as rerunning ten old models.
- **T2, a check: fails in 3 of 3 cases.** On average over the models, identical questions stayed within 2 points although the set-up had changed.
- **T3, changed set-up: does not hold on this leaderboard** (fails in 2 of 2 eligible cases). The free link was less than 1 point worse than ten reruns.

*Error* in T1 and T3 is the typical error for the average score of a group of new models. It says nothing about a single model.

**What has to be said with it**
- T3 could hardly hold here. The old score is 92 to 95% identical questions, and their average did not move, so reruns had nothing to repair. T3 after a real movement of the average has not been tested by a frozen test. We had written before the opening that T3 needs a movement of about 5 points.
- With other random draws the verdicts stay, but for T3 in B0: it fails in 10 of 11 draws and is undecided in one (`results/bfcl_draws.csv`).
- T1: the intervals are wide because a few families of models carry most of the uncertainty (5.5 and 7.2 effective families). B1 and B3 share 31 models.
- By the rule fixed beforehand, we buy no runs of our own: identical questions moved by less than 2 points in both B0 and B2. We did not test this further in runs of our own.

![The frozen tests, case by case](../figures/v6_bfcl.png)

## 2. What the average hides (exploratory)

*Looked at after the opening. No verdicts. One case, B2.*

![Movement of every model in B2](../figures/v6_b2_models.png)

Between October and December 2024 two passages of the shared prompt changed. A new paragraph tells models to keep making calls until the task is done, and the sentence on the form of the reply was reworded. The design said before the opening that opposite movements could cancel in this case (section 6c). They did.

| Identical questions in B2 | 38 models with the new prompt | 20 models without it |
|---|---|---|
| All 3,318 | −0.1 (−1.3 to 1.2) | +0.1 |
| 2,341 that want a tool call | +2.8 (0.4 to 5.1) | +0.2 |
| 977 that want none | −6.9 (−9.7 to −4.1) | −0.1 |

- *The two kinds moved apart:* by 9.4 points more than in the models without the new prompt (90% interval 4.0 to 14.9; two-sided p = .02, or .06 if all three changed cases are counted). Without the broken run of section 3 it is 8.9 (2.6 to 15.2; p = .04, or .12). This was expected beforehand and tested afterwards.
- *Same model, asked both ways.* Eleven models are there twice, with the shared prompt and through their maker's own interface for calls, which did not change. On questions that want no call they lost 10.0 points with the prompt and 0.0 without it. They come from four families.
- *The loss is broad, the gain is not.* 33 of 38 models lost on questions that want no call. Only 20 of 38 gained on the others; without the five largest gains, 0.3 of the 2.8 points are left. Measured against the models without the new prompt, the gain is 2.6 (−0.1 to 5.3).
- *Single models moved far.* 20 of 38 moved by more than 2 points on questions that had not changed, against 1 of 20 without the new prompt. 11.0% of all pairs of models changed places, against 0.5%; 3.8% against 0 were more than 2 points apart at both dates. The two groups differ in size and in how close their scores lie.

### Behaviour or form?

The maintainers' reader often cannot read a call in a code block or in quotation marks. When the block is labelled `json` or `python`, 99% of the replies are unreadable; blocks without a label are nearly always read, and of the replies that begin with a quotation mark 63% (October) and 45% (December) are not (`results/bfcl_calls_form.csv`). An unreadable reply counts as wrong where a call is wanted, **and as right where none is wanted**. So we counted separately whether a model made a call and whether the call could be read. The prediction was written down before counting (`log.md`, D-057).

| 38 models with the new prompt | October | December | Change |
|---|---|---|---|
| Call wanted: the reader found one | 87.5% | 90.7% | +3.2 (0.1 to 6.2) |
| Call wanted: the model made one, in any form | 92.1% | 93.4% | +1.3 (−0.3 to 2.9) |
| No call wanted: the reader found one | 35.7% | 42.6% | +6.9 (4.2 to 9.6) |
| No call wanted: the model made one, in any form | 38.9% | 44.9% | +6.0 (3.8 to 8.2) |

These intervals leave out the uncertainty from the questions; with it each end moves by less than 0.1.

- **The loss is mostly behaviour.** Models made more calls where none was wanted. How many more depends on what counts as a call: 5.0, 6.0 or 6.7 of the 6.9 points in three ways of counting. The rest were calls that could not be read before.
- **More than half of the gain is form, on average, and that part comes from three models.** The form part, readable calls minus calls in any form, is 1.9 points (−0.3 to 4.0). Without `gpt-4o-2024-08-06`, `gemma-2-2b-it` and `mistral-large-2407` it is 0.0, while calls in any form still rise by 1.4 (`results/bfcl_apart.csv`). Among replies that could be read at both dates the gain is about 0.3 points.
- **Our prediction passed only in part.** We expected models to call more often on both kinds of question. In any form, the rise where a call is wanted is not clearly above 0, and the rank correlation between the two kinds is 0.26 (−0.13 to 0.66). Only for readable calls does it hold (0.42, 0.04 to 0.81). One limit for the control models was missed by a hair (0.502, limit 0.5; one model).
- *The largest mover.* `gpt-4o-2024-08-06` rose by 20 points on identical questions, from place 29 to place 3 of 38, mostly because the grader could now read its replies. Asked through its maker's own interface, the same model moved by 0.1.

**In one sentence:** after a small change of the prompt, the average on unchanged questions hardly moved, but one model rose by 20 points, mostly because the grader could now read its replies. So compare models only within one dated run.

### B0 and B4

- *B0.* The spread between models (6.2 points) comes from three models; without them it is 1.5. There are no control models. `mistral-small-2402` stopped putting its calls in quotation marks and gained 44 points where a call is wanted. Without this one model the average movement is 0.0 instead of 0.8.
- *B4.* Neither kind of question moved clearly. The dates are dates of publication: of the 24 models of this case that were already there in December 2024, 22 have the same answer files in June 2025. For them the change spans at least eight months.
- *The wrong language hint* (B4 and B5: for a while the code told models that Java and JavaScript tools were written in Python). No effect is shown: +1.6 points when the hint came (−0.1 to 3.2), −0.3 when it was put right (−1.0 to 0.5).

## 3. Found by the separate check

- *One broken run.* The answers of `Llama-3.2-3B-Instruct` of 21 October 2024 hold stray characters inside the calls; 14% cannot be parsed, against 2% before and after. It is the end of B1 and the start of B2. Without it no verdict in B1 or B2 changes. In B2 the gain where a call is wanted becomes 2.5 points and its interval touches 0 (−0.1 to 5.1); the loss stays at 6.6 (3.4 to 9.8).
- *B3 is only partly a rerun.* For 61 of 63 models the answers of three categories were copied from the earlier date (388 identical entries). Without these three categories T1 is still undecided (1.9 points, −0.4 to 4.2), and the identical questions move by 0.0 as before.
- *Two rows shown beside the tests are slightly off:* the variants with left-out models put back, in B0 (one model with 54 failures counted as right) and in B2 (one model of which only 81 of 875 replies had been graded). They have no verdict and stay as computed; the corrected movements are 1.6 instead of 1.5 points and −0.1 instead of −0.2.

## 4. What this means for the question

- The claim of [`design_v6.md`](design_v6.md) stands as *not confirmed*. T3 failed in both eligible cases, T1 is open.
- New hypothesis, from one case: *a stable average can hide opposite movements by kind of question and by model, and part of the movement is whether the grader can read the reply.*
- Parts of this are known: formatting mistakes explain changes between dates in Chen et al. (2023, arXiv 2307.09009), and the leaderboard's makers have themselves varied the prompt. We found no report of opposite movements hidden inside an official update, nor of unreadable calls being counted as right. The search was brief.

## 5. Files

| What | Where |
|---|---|
| Frozen tests | `results/bfcl_tests.csv`, `bfcl_verdicts.csv` (here *change* is old minus new) |
| Second program, random draws | `results/second_program.csv`, `bfcl_draws.csv` |
| After the opening | `results/bfcl_after_*.csv` (`R/bfcl_after.R`), `bfcl_calls*.csv`, `bfcl_apart.csv` (`python/bfcl_calls.py`, `R/bfcl_calls.R`) |
| Charts | `R/figures_bfcl.R` (written before the opening), `R/figures_b2.R` (after) |
