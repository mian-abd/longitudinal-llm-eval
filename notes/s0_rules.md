# Rules for S0: does "predict, then correct" work on data we already own?

*Written 2026-12-26, before any of the scripts below existed. Plan: [`research_plan_v4.md`](research_plan_v4.md), sections 6 to 8.
No model is asked anything and no money is spent. Changes after the first full run go in the table at the end.*

**What this can and cannot show.** All these tables have been opened before, and earlier tests on them shaped the method. S0 can stop a bad method. It cannot confirm a good one; that is the job of S1 and S2.

## Data

| Set | Old version | New version | Models | Role |
|---|---|---|---|---|
| Made-up answers | known truth | known truth | 40 to 140 | Building |
| 134 open models | MMLU | MMLU-Pro | 134 | Building |
| 42 hosted models | 4 options | 10 options | 42 | Building |
| 142 chat models | MMLU | MMLU-Pro | 142 | Run once, after the method is fixed |
| LiveBench | removed questions | kept and added questions | 38 | Run once |
| GSM8K to GSM-Symbolic, answer only | originals | changed copies | 37 | Run once |
| The same with working shown | originals | changed copies | 37 or fewer | Run once; a test of very high scores |

Every choice (prior, options of the predictor, form of the interval) is made on the building sets. *MMLU-Redux is left out:* its new version is graded from the same stored answers as the old one, so a prediction from it has already seen
the truth.

Models are divided into old and new as before: by release date, and by family. At least 2,000 draws per set and kind of division.

## Approaches

| | Name | Answers bought |
|---|---|---|
| B | 10 old models, all asked the same new questions, one shift | Forward |
| E | Kept questions; also: unchanged questions only | None |
| F | 30 old models, scattered new questions, one shift | Forward |
| G | Scattered old questions, plain average | Back |
| H | As G, correcting the prediction | Back |
| I | H, plus each model's own deviation, as large as the sample says | Back |
| J | As I, but each model's second half of questions is picked for information instead of at random | Back |
| K | One model fitted to all answers of both versions at once | Forward |

Budgets: 100, 300, 1,000 and 3,000 answers (never more than half of all pairs). Predictor: one ability per model, or abilities by subject where the questions have subjects.

## Gate 1

| Rule | Passes if, on every set and both divisions |
|---|---|
| **A1, averages** | 95% intervals of H hold at least 93% of the time at 300 answers and more |
| **A2, single models** | 95% intervals of I hold for at least 93% of the models at 300 answers and more |
| **A3, one method for both cases** | Typical single-model error of I is no more than 0.1 points above the better of "one shift for all" and "own answers only", at 300 answers and more |
| **A4, incomplete tables** | A1 and A2 hold when half of the answers in both tables are missing |
| **A5, causes** | The error of the kept-question link, minus the error predicted from change, set-up and skills, is below 2 points (typical size) |
| **A6, second program** | A Python program written from the description alone gives the same estimates within 0.05 points on the same draws |

Intervals that hold more than 97% of the time are honest but wasteful. They are reported, not failed. If A1 or A6 fails, the method is wrong and is not used. If A2 or A3 fails, single models leave the thesis or
the method changes, and the change must then pass on S1 and S2. If A5 fails, T1 is dropped or rewritten.

**Predictions.** A1, A4 and A6 pass. A2 passes on the MMLU sets and is in doubt on LiveBench. A3 passes. A5 passes on hosted models and GSM8K, and is in doubt for open and chat models.

**Reported without a rule:** the interval of F after it allows for old and new models reacting differently; how well the size of the deviations is estimated (T3); a small team with 12 old and 12 new models and 300 questions per version.

## The method, as fixed on the building sets

Details for a second program: [`s0_method.md`](s0_method.md). Three small rounds on made-up answers, the open models and the hosted models (`results/s0_tune1.csv` to `s0_tune3.csv`) settled:
- *Abilities by subject*, because they were as good or slightly better there, and content should matter more where subjects differ.
- *How large deviations may be, before seeing any answers.* A fixed wide guess made single scores worse when a model gets only 4 answers. The guess is now read from the new version itself: how much models differ between subjects.
- *The error of the abilities themselves* was added after intervals held only 90% of the time on made-up answers.

Fixed before the chat models, LiveBench and the two GSM8K sets were run.

## Changes after the first full run

Outcome: Gate 1 is **not passed** (A2, A3, A5 and the single-model half of A4 fail). Results: [`results_s0.md`](results_s0.md). The rules above are unchanged. Everything below came after the first full run and is exploratory.

| Date | Change | Why |
|---|---|---|
| 2026-12-26 | Fallback when every sampled answer is right | The fit broke in approach J on GSM8K with working. Only J was run again |
| 2026-12-26 | A3 judged from unrounded numbers | Two cases sat on the limit and had passed only through rounding. Now they fail |
| 2026-12-26 | Fewer than 2,000 draws in two cases (GSM8K, by family, 1,000 answers: 670 and 1,550) | Computing time |
| 2026-12-26 | GSM8K with working has 45 models, not "37 or fewer" | The wrong number was in the table above |
| 2026-12-26 | New variants I2 and I3 for single models | A2 failed |
| 2026-12-26 | Sample spread evenly over difficulty, as a comparison | Proposed by the critical review |
