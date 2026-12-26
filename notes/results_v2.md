# Results: Linking MMLU to MMLU-Pro Through Kept Questions

2026-12-25. Rules were frozen first in [`analysis_rules.md`](analysis_rules.md). Anything
marked *exploratory* is not in those rules. Errors are in logits; for a question half the
models get right, 0.10 logits is 2.5 percentage points.

*Corrected 2026-12-26 after a critical review (log R-044): the pair 2 rerun comparison, its
control, the error in points, and the claims about individual models.*

## Answer

**Questions that were changed cannot carry the link.** Going from 4 to 10 options makes a
question about 1.24 logits harder than leaving it alone. If all kept questions are used as
anchors, the newer models look 1.06 logits (14.7 MMLU points) worse than they are. The true
gap is 0.57 logits in their favour, so the link gets the direction wrong.

**Screening the anchors does not fix it.** A screen looks for questions
that moved differently from the rest. Here the typical question moved: 82% of the
10-option questions got harder, by 1.4 logits on average. The screen keeps that shift and
drops the exceptions.

**A stress test on a second pair points the same way.** GSM8K problems with new names and numbers were 1.01
logits harder when models had to answer without working, and linking through them is off by 1.25
logits. We had predicted a much smaller shift. When models show their working, accuracy falls by
only 3 points, and the link cannot be tested there. See "Second pair" below.

**What comes close:** using only unchanged questions, or rerunning about 10 older models on
the new version. For the average of a group, both land within about 1.2 to 2.4 MMLU points,
and neither meets our 0.10 standard on both splits. For comparing individual models, reruns
are clearly better (see "Individual models").

![Error of each method](../figures/link_error_methods.png)

## Data

134 models (19 families) that scored at least 35 on MMLU and took both tests. 6,482 MMLU
questions reused in MMLU-Pro: 388 unchanged (U), 4,798 with 10 options instead of 4 (O),
1,296 changed in other ways (P). Every model reproduces its published score on both tests.

## Q1. How much do kept questions move?

| Extra difficulty compared with unchanged questions | Logits | 95% interval |
|---|---|---|
| **4 to 10 options (main test)** | **1.24** | 1.16 to 1.39 |
| Other changes | 0.59 | 0.49 to 0.70 |

- H1 is supported. Eighteen checks give 1.05 to 1.34; the lowest and highest are single
  subjects. Adding a guessing floor to the model lowers it to 0.78, so guessing explains
  only part.
- H2 is not supported. The shift falls by 0.09 per logit of ability, but the interval
  (−0.20 to 0.01) just includes zero.
- *Exploratory:* counting only the original four options, from the stored option scores,
  the extra difficulty drops from 1.24 to 0.16 (0.09 to 0.26). The added options, not the
  reshuffling or the prompt, account for about 87% of it. They attract 42% of all picks.

**Is it the prompt instead?** The two leaderboards used different prompts, so we ran three
small models (Qwen2-1.5B, Qwen1.5-1.8B, stablelm-3b-4e1t) ourselves with both prompts on
388 unchanged and 1,500 changed questions (*exploratory*, rule set beforehand, log D-022).

| Average of three models, logits | Estimate | 95% interval |
|---|---|---|
| Going to 10 options, MMLU prompt throughout | 0.92 | 0.81 to 1.02 |
| Going to 10 options, MMLU-Pro prompt throughout | 0.98 | 0.88 to 1.10 |
| Prompt change alone, unchanged questions | −0.03 | −0.15 to 0.09 |
| Prompt change alone, 10-option questions | 0.06 | −0.03 to 0.14 |
| Bias in our control (last minus the one before) | 0.09 | −0.07 to 0.23 |

The options do it, not the prompt. The bias is under the 0.25 limit set in advance, so the
main result stands. One model, stablelm, shows a bias of 0.29, and it is close to guessing on
10-option questions. These figures use plain accuracy, so they are not directly comparable
with 1.24.

![Accuracy on the same questions](../figures/anchor_shift_accuracy.png)

## Q2 and Q3. How wrong is the link, and what fixes it?

Date split: 67 older and 67 newer models, one division. Family split: typical size (RMSE)
over 100 divisions of whole families.

| Method | Date: error | 95% interval | MMLU points | Family: RMSE | Works (C2)? |
|---|---|---|---|---|---|
| M0 Raw score | −2.25 | −2.79 to −2.01 | −31.3 | 2.52 | No |
| M1 All kept questions | −1.06 | −1.34 to −0.74 | −14.7 | 1.15 | No |
| M2 Drop outliers | −0.93 | −1.17 to −0.58 | −12.9 | 1.19 | No |
| M3 Fit audit, 0.5 to 1.5 | −0.93 | −1.30 to −0.66 | −13.0 | 1.01 | No |
| M3 Fit audit, 0.8 to 1.2 | −0.87 | −1.14 to −0.68 | −12.0 | 0.87 | No |
| M6 Correct for guessing | −0.96 | −2.23 to −0.24 | −6.5 | 0.73 | No |
| M5 Unchanged questions only | −0.14 | −0.31 to 0.11 | −2.0 | 0.18 | No |
| M8 Rerun 3 / 5 / 10 models, typical size | 0.13 / 0.10 / 0.09 | see below | 1.7 / 1.3 / 1.2 | 0.16 / 0.14 / 0.12 | k = 10 on date only |
| M7 Straight line, 10 models, typical size | 0.24 | | 2.1 | 0.22 | No |
| *M9 Original options only (exploratory)* | −0.26 | −0.42 to −0.09 | −3.6 | 0.30 | No |

**Part of this is arithmetic.** If a link relies on questions that all moved the same way, its
error must be close to minus their average move. The findings are how big the move is in a real
revision, that screens cannot see it, and what a repair costs.

**The guessing correction does more than the logits suggest.** It is scored on its own scale. In
points it removes over half the error (−14.7 to −6.5 on date), but 5 to 6 points remain.

| Rule | Outcome |
|---|---|
| **C1, H3** | Supported. M1 is far beyond −0.10 and its interval is below zero |
| **C2** | No method passes on both splits. Rerunning 10 models passes on date (0.09) and just misses on family (0.12) |
| **C3** | The fit audit beats random removal on both splits, by 0.13 to 0.27. On the date split the interval for that advantage includes zero. Dropping outliers beats it on date only |
| **H4** | Supported. Both screens fail C2 by a wide margin |
| **H5** | Supported. Rerunning 10 models has under a seventh of the error of any screen on both splits |

**Reruns or unchanged questions?** The table's rerun figures vary only which old models are
drawn. When families are resampled too (*exploratory*), rerunning 10 models gives 0.08
(−0.02 to 0.38), an interval as wide as M5's. The two err in opposite directions: unchanged
questions understate newer models a little, reruns overstate them.

### Individual models *(exploratory, `R/explore_fair_reruns.R`)*

A single shift moves every new model by the same amount, so a group average can look right while
close comparisons stay wrong. Date split, reruns of 10 models:

| Link | Typical error, group average | Typical error, one model | Old/new pairs in the right order | Pairs within 2 points |
|---|---|---|---|---|
| All kept questions | 14.7 points | 14.9 | 61% | 46% |
| Unchanged questions only | 2.0 | 2.7 | 90% | 55% |
| Rerun, shift | 1.2 | 2.1 | 96% | 78% |
| Rerun, shift and slope | 1.3 | 2.3 | 96% | 78% |
| Rerun, straight line | 2.2 | 4.5 | 94% | 67% |

Unchanged questions order closely matched models little better than a coin toss.

**A leftover bias in the unchanged questions.** On random splits, where the groups are
alike, M5 is still off by −0.17 (−0.23 to −0.10) while M8 averages 0.01. Unchanged questions
were slightly harder on the second leaderboard, mostly for Mistral 7B descendants (0.19
logits, against 0.03 to 0.08 for the other families with at least 8 models). Without that
family the M5 error is −0.02. Something in how the tests were run may differ for those
models; our prompt test did not include any, so the cause is open. Reruns absorb such
differences; anchors cannot.

## Checks

| Check (date split) | M1 | M5 | M8, 10 models (RMSE) |
|---|---|---|---|
| Main | −1.06 | −0.14 | 0.09 |
| All 179 models | −1.11 | −0.22 | 0.20 |
| MMLU at least 40 | −1.06 | −0.14 | 0.09 |
| Same precision on both tests | −1.13 | −0.21 | 0.10 |
| Few tied answers | −1.10 | −0.16 | 0.11 |
| Without Mistral 7B | −0.90 | −0.02 | 0.12 |
| Without questions corrected later | −1.06 | −0.14 | 0.09 |
| MMLU-derived questions only | −1.07 | −0.14 | 0.16 |
| *One model per family, 19 models (exploratory)* | −0.81 | −0.12 | 0.17 (5 models) |
| *Questions may differ in sharpness, 2PL (exploratory; units differ slightly)* | −1.11 to −1.18 | −0.28 to −0.29 | |

An independent Python version, written from the per-model files without the R code, gives
the same true gap (0.571), M1 with simple means (−1.05) and reruns of all older models (0.08).

## Second pair: GSM8K to GSM-Symbolic

Rules were frozen first in [`analysis_rules_pair2.md`](analysis_rules_pair2.md). GSM-Symbolic
rewrites 100 GSM8K problems with new names and numbers. We asked 45 hosted models each original
twice and 5 rewritten copies, with one prompt for both versions. The pilot chose **direct
answers** (final number only): five models got 19% of the originals right that way and 89% with
working shown, and 19% is closer to the 50% where links are measured best. 37 models from 9
families stay in; the other eight scored under 10%.

| Result | Estimate | 95% interval |
|---|---|---|
| Accuracy, originals to copies | 26.2% to 16.0% | |
| **Shift of the copies** | **1.01** | 0.70 to 1.36 |
| Same, original asked again (control) | 0.02 | −0.06 to 0.09 |
| True gap, newer minus older models | 0.28 | −0.20 to 1.24 |
| **M1 All problems, date split** | **−1.25** | −1.78 to −0.61 |
| Same link when nothing changed | 0.02 | −0.11 to 0.31 |
| M2 Drop outliers | −0.76 | −1.72 to −0.10 |
| M8 Rerun 10 models, typical size | 0.45 | |
| M7 Straight line, 10 models, typical size | 1.3 points | |

Over family splits the typical sizes are 1.21 (M1), 0.88 (M2), 0.44 (M8) and 1.6 points (M7).

- **By the frozen table, these changes also distort the link.** In points the M1 error is −10.0.
- **Our prediction was wrong.** We expected well under 1.24 and set 0.6 as the limit.
- **These changes were not mild.** 81% of the copies have a larger answer than their original
  (median 90 against 37), which matters when no working is allowed.
- **Reruns need a slope here.** Ability is more spread out on the copies than on the originals, so a
  single logit shift misses by 6.5 points. Adding a slope gives 3.0 and a straight line through
  total scores 1.3 (family splits: 5.7, 2.0 and 1.6). *Exploratory.*
- **The control above is too easy.** Models give the same number 93% of the time when asked
  twice, so it hides the noise of the method. Treating one copy as the old version and the other
  four as the new one, where difficulty is equal by design, gives errors from −0.38 to 0.04. The
  −1.25 is well outside that.

*Exploratory checks (`R/pair2_checks.R`):*

| Check | Estimate | 95% interval |
|---|---|---|
| Shift from one logistic model | 1.12 | 0.83 to 1.48 |
| Same, holding the size of the numbers fixed | 0.77 | 0.40 to 1.16 |
| Drop per logit of ability | −0.22 | −0.42 to 0.11 |

- Number size explains about a third of the shift. The rest is unexplained. Memorised originals
  would fit, but we found no direct sign: wrong replies to a copy match the original's answer no
  more often (1.5%) than another copy's (1.4%).
- Seven other ways of computing the link give −1.05 to −1.49. No model solved 18 of the
  originals or 162 of the 500 copies, so the exact size depends on how those are treated.
- A separate Python version gives a shift of 1.09 and an M1 error of −1.18.

**With working shown, the drop is small** (`R/pair2_accuracy.R`; the frozen rules allow accuracy
only in this mode):

| Models | Mode | Originals | Copies | Drop, points | 95% interval |
|---|---|---|---|---|---|
| All that answered everything (44, 45) | Direct | 23.1% | 13.9% | 9.1 | 5.9 to 12.6 |
| | Step by step | 89.1% | 85.9% | 3.2 | 0.8 to 6.0 |
| The 37 in the main analysis | Direct | 26.2% | 16.0% | 10.3 | 6.9 to 13.8 |
| | Step by step | 93.3% | 91.3% | 2.0 | −0.2 to 4.5 |

- Asking the originals again moves accuracy by under 0.2 points in every row.
- 34 of the 45 models score over 90% on the originals here, too high for our link test to work.
  The 11 below that lose 6.8 points on average, the others 2.1.
- Leaving out replies that hit the length limit lowers the drop from 3.2 to 2.6.
- So the second pair shows a broken link **for answers without working**. It does not show one
  for normal use of these problems.

## Working rule

1. **Do not link through changed questions**, screened or not. Both pairs support this, the
   second only for answers without working.
2. **If the revision keeps a few hundred questions truly unchanged**, and both versions are
   run with the same prompt, link through those. Expect an error near 2 MMLU points here for a
   group average, and do not use it to rank close models.
3. **Otherwise rerun at least 10 older models on the new version**, from several families and
   spread over the score range, and let the link have a slope. Expect 1 to 3 points for a group
   average. This is the only option tested that orders close models well. *The slope was added
   after seeing both pairs, so this is exploratory.*
4. Do either before claiming progress smaller than that. For benchmark makers: keep a
   block of questions word for word, options included.

Points 1 and 3 rest on two pairs, point 2 on one.

## Limits

- Two revisions. The second has only 100 problems and 37 models, and was tested without working
  shown, which is not how these problems are normally used.
- The unchanged questions are few (388) and not random: 8 are maths, none are from
  business or chemistry.
- The two tests used different prompts. We subtract its effect using unchanged questions,
  which assumes 10-option questions react to the prompt in the same way. That held in three
  small models (log R-035); no larger model was tested.
- Models are related. 47 of 134 descend from Mistral 7B, and there are 19 families, so
  intervals are rough. For several estimates they are not centred on the estimate.
- Answers were picked by option likelihood, without step-by-step reasoning. Mostly open
  models from before mid-2024; nothing here covers current closed models.
- The original-options result assumes the added options do not change the order of the
  others.
- The 0.10 standard was our choice.
