# Results of S0: predict, then correct, on data we already own

2026-12-26. Rules written first: [`s0_rules.md`](s0_rules.md). Exact method: [`s0_method.md`](s0_method.md). No model was asked anything; cost 0 dollars.
All data had been opened before, so nothing here is a confirmation.

## In short

1. **Gate 1 is not passed.** The method works for averages. For single models its error bars were too narrow on four of six sets. By our own rule no money is spent, and the plan changes first.
2. **For averages, prediction is hardly needed.** About 300 answers of new models to old questions put the average within 1.2 to 2.2 points. A plain sample does about as well if it is spread evenly over easy and hard questions, which is a textbook method.
3. **For single models, the new version's results are worth a lot.** With 5 old questions per model, they give the error that would otherwise take 14 to 121 questions per model.
4. **A few models break the pattern** (broken runs, unusual skills). Some of their own answers are needed to notice them.

Points 3 and 4 were found after the gate failed. They are ideas for the next plan, not results to claim.

## The gate

Six sets, two ways to divide the models into old and new, budgets of 300 to 3,000 answers: 27 cases.

| Rule | Asked for | Result | Verdict |
|---|---|---|---|
| A1, averages | 95% intervals hold at least 93% of the time | 94.1% to 96.6% | **Pass** |
| A2, single models | The same, over models | 9 of 27 cases below; lowest 84.7% | **Fail** |
| A3, one method for both | At most 0.1 points worse than the better simple method | 2 of 27 above, by 0.03 and 0.04 (hosted models) | **Fail**, narrowly |
| A4, half the answers missing | A1 and A2 again | Averages pass (lowest 93.9%); single models fail in 10 | **Fail** |
| A5, causes of the kept-question error | Unexplained part below 2 points | 4.4 and 2.4 on the 134 open models, divided by family; the other 16 pass | **Fail** |
| A6, second program | Within 0.05 points | Largest difference 0.0002 over 1,340 numbers | **Pass** |

Reported without a rule: the size of the models' own deviations is estimated within 1.5 points in only 14 of 27 cases. Claim T3 of the plan does not hold as written.

Our predictions: A1, A4 for averages and A6 were right. A3 was wrong. A2 was in doubt only for LiveBench and failed more widely.

## Averages

Typical error in points with 300 answers, worse of the two divisions:

| Set | Kept questions | Old models, new questions | New models, old questions, plain | The same, correcting a prediction |
|---|---|---|---|---|
| MMLU to MMLU-Pro, 134 open models | 16.0 | 2.9 | 2.7 | 2.2 |
| MMLU to MMLU-Pro, 142 chat models | 16.0 | 2.3 | 2.7 | 2.1 |
| 4 to 10 options, 42 hosted models | 9.9 | 1.9 | 2.5 | 1.9 |
| LiveBench, 38 models | 4.7 | 2.3 | 2.1 | 1.6 |
| GSM8K to GSM-Symbolic, answer only | 10.0 | 5.7 | 2.3 | 1.9 |
| The same, with working | 3.2 | 3.3 | 1.5 | 1.2 |

- **Ask new models old questions, not the other way round.** Rerunning old models is off by 5.7 points on GSM8K, answer only, and more answers hardly help (5.3 with 1,000). The likely reason: weak models lose more to that revision than strong ones, and the old models are the weaker ones.
- **Unchanged questions alone** gave 0.6 (hosted), 2.1 (open) and 4.6 (chat models): sometimes best, but one cannot tell in advance.
- **What the prediction adds.** It saves 22% to 49% of the answers against a plain sample. Against a sample spread evenly over difficulty it saves nothing we can measure (100 draws per cell). So claim T2 of the plan is true but not interesting.
- Fitting all answers in one model does no better than rerunning old models. Choosing questions for information makes the average biased.

![Averages](../figures/s0_average.png)

## Single models

Typical error of one model in points with 15 old questions per model (mean square over both divisions):

| Set | Own answers and old difficulties | New version, one shift for all | New version and own answers |
|---|---|---|---|
| 134 open models | 7.0 | 2.6 | 2.4 |
| 142 chat models | 6.7 | 5.6 | 4.4 |
| 42 hosted models | 6.7 | 2.5 | 2.8 |
| LiveBench | 6.6 | 7.2 | 5.3 |
| GSM8K, answer only | 6.9 | 6.0 | 3.7 |
| GSM8K, with working | 4.7 | 5.8 | 2.9 |

The last column uses the repaired method below. Two things to see:
- On the open and hosted models, one shift is already enough; a model's own 15 answers add nothing there. On the other four sets they remove 20% to 50% of the error.
- **The gain shrinks as more is asked.** At 5 questions per model the new version is worth a factor of 24 (open), 10 (hosted), 6 (chat), 4.5 and 3.3 (GSM8K) and 2.8 (LiveBench). At 15 it is 14, 6.3, 3.5, 2.8, 2.1 and 1.6; the first and the last of these lie
  beyond what we tested and are extended curves. At 50 it is still 7.8 on the open models, and 1.4 to 3.1 on the four other sets that have enough questions.

![Single models](../figures/s0_worth.png)

### Why the first intervals were too narrow, and a repair

The method guessed too confidently how far a model may stray from the common shift, and it barely allowed weak and strong models to react differently. Two repairs, both designed **after** the failure and on the same data:

- **I2:** the data choose between a nearly flat and a clearly sloped reaction, and the interval assumes deviations may be 2.5 times as large. Intervals then hold 93.7% to 99.8% of the time in all cases with 300 answers or more. Errors fall by up to 40% on GSM8K and rise by up to 0.3 points on the hosted models.
- **I3:** as I2, and every model has a 2% chance of being odd, with a much larger deviation. It is the candidate for the next test. It holds for 93.7% or more of the models with 5 to 50 questions each, **but only 89.8% and 91.5% with 150 each on the open models.** That weakness is open.

![Coverage](../figures/s0_single_models.png)

### Models that break the pattern

| Model | What we see |
|---|---|
| `abhishek/autotrain-llama3-70b-orpo-v1` | 80% on MMLU, 11.2% on MMLU-Pro, close to guessing among ten |
| `0-hero/Matter-0.2-7B-DPO` | 62% on MMLU, 11.6% on MMLU-Pro, the same |
| `o1-preview-2024-09-12` | 12 points better on LiveBench's old word puzzles than its other results suggest |
| `rekaai/reka-edge` | Predicted 17 points too low on GSM8K, with working |

The first two are probably broken runs, and no other of the 142 scores below 13% on MMLU-Pro. An average over models hides this: overall coverage can be fine while one model's interval is nearly always wrong. Even I3 covers `o1-preview` only 35% of the time with 15 questions.

## Why the causes rule failed

The rule tests whether old and new models react alike to the revision. They do in five of six sets. In the 134 open models, 47 are near-copies of one model (Mistral 7B). They dominate the scale: cut to three of them, the unexplained part falls from 4.5 to 2.3 points; removing as many
models at random leaves 4.0. Families should therefore be weighted. This explanation was found afterwards and holds for that set only.

## What the critical review changed

A reviewer who had not seen our conclusions read the code and notes. We checked the main points ourselves.
- A3 had been marked as passed because the numbers were rounded first. It fails.
- The spread sample had not been compared. It removes most of the case for predicting averages.
- The two broken runs and the copies of one model were found.
- No leak of the answers into the predictions was found.

## Limits

- Two cases of the main run have 670 and 1,550 draws instead of 2,000 (GSM8K, by family, 1,000 answers).
- Which GSM8K models are included depends slightly on their target scores.
- Half of the answers were removed at random. Real gaps are not random.
- Six sets, but three of them are about MMLU and two about GSM8K.
- That scores on a related test help to estimate a score is old knowledge in testing. We have not yet searched for this exact use with language models. That search comes before any new claim.

## Proposed change of plan

| | Plan v4 | Proposal |
|---|---|---|
| Main question | Cheapest link for the average | **How few old questions must each new model answer, and which models cannot be linked?** |
| Averages | Main result | Short practical advice: ask new models about 300 old questions, spread over difficulty |
| Causes (T1) | Explains the error in every case | Explains why kept questions fail, if families are weighted |
| Size of deviations (T3) | Can be told in advance | Dropped |
| New | | A warning for odd models, first from the new version alone, then from a few own answers |
| Method | H and I | Spread sample and I3, frozen before new data are opened |

Still true: S1 (MATH-Perturb) and S2 (TruthfulQA) are the right tests, at no more than 27 dollars. Neither starts before the new plan is agreed.

## Repeat it

```bash
Rscript R/build_store.R
Rscript R/test_predict_correct.R
Rscript R/s0_gate.R
Rscript R/figures_s0.R
Rscript R/s0_worth.R
```

The long runs are `R/s0_compare.R` (main), `R/s0_repair.R`, `R/s0_value.R`, `R/s0_joint.R`, `R/s0_causes.R`; the second program is `python/s0_check.py`.
