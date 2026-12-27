# Research plan, version 4: predict, then correct

> **Replaced by [`research_plan_v5.md`](research_plan_v5.md) (draft).**
> **Status after S0 (2026-12-26): under revision.** Step S0 was agreed and run. Gate 1 was not passed, so S1 and S2 have not started and no money was spent. Averages turned out easy, single models are the open problem, and T2 and T3 do not stand as written.
> Section 6 also describes a weight λ that the program does not use; it corrects with a shift in logits instead. Results and proposed changes: [`results_s0.md`](results_s0.md).

2026-12-26. It replaces the plan to run study G in full ([`analysis_rules_v5.md`](analysis_rules_v5.md),
part 2) and builds on [`research_plan_v3.md`](research_plan_v3.md).

## 1. The short version

- **The old plan was wasteful.** It asked 39 models all 278 maths problems five times: 54,210 answers, 26 to 30 dollars, one benchmark.
- **The new idea.** Do not ask every model everything. *Predict* the answers from what is already known, ask a few hundred at random, and use those to *correct* the prediction.
- **What free tests on our own data show.** Where the kept questions put the average of the new models off by 5 to 16 points, about 300 scattered answers bring it within 1.6 to 2.9.
- **What they do not fix.** A single model can still be off by 2 to 5 points, and by almost 8 on LiveBench, because models have different strengths. Finding out when that happens is the interesting scientific part.
- **Cost.** About 22 dollars for two new benchmarks and a wider design, instead of about 76 if run in full. Hard stop at 27.

**Words used here**

| Word | Meaning |
|---|---|
| Kept questions | Questions that appear in both versions, changed or not |
| Link | The rule that turns a new-version score into an old-version score |
| Forward bridge | Old models answer some *new* questions |
| Back bridge | New models answer some *old* questions |
| Points | Percentage points of the old version's score |
| Logit | The unit of difficulty in our model. Near a score of 50%, one logit is about 25 points |
| Typical error | Root mean square error, usually for the average of a group of models. Single cases can be worse |
| Shift | One number that says how much harder or easier the new version is for everybody |
| Coverage | How often a stated 95% interval contains the truth. It should be 95% |

## 2. The question and the thesis

> **When a benchmark is revised, how can old and new scores be linked at the lowest cost, with an error bar that can be trusted?**

A link has two parts: **one shift** for all models, and each **model's own deviation** from it.

| | Claim | It is wrong if |
|---|---|---|
| **T1, why kept questions fail** | Their error comes from three causes that can be measured beforehand: they *changed*, they were *asked differently*, or they measure *other skills* than the questions they stand in for | The error predicted from the three causes misses the real error by more than 2 points on the new benchmarks |
| **T2, the shift is cheap** | A few hundred scattered answers fix the shift, whatever the cause. Prediction plus correction needs at least 25% fewer answers than plain random sampling | On a new benchmark the saving is below 25%, or the 95% interval holds less than 90% of the time |
| **T3, single models are not** | What is left is each model's own deviation. Its typical size can be estimated from a small sample, so one can say in advance whether single models may be compared across versions | The estimated size is off by more than 1.5 points on a new benchmark |
| **T4, what can be predicted** | Which questions become harder is better predicted from other models' answers than from the text | A text-based predictor does better in a head-to-head test |

If all four hold, the message is simple: **shared questions are neither enough nor necessary. A few hundred random answers fix the average, and a measurable remainder says how far single scores can be trusted.**

```mermaid
flowchart LR
    E["Error of the link<br/>through kept questions"] --- C["<b>Change</b><br/>the question itself was altered"]
    E --- S["<b>Set-up</b><br/>same question, asked differently"]
    E --- K["<b>Skills</b><br/>kept questions measure something<br/>else than the removed ones"]
    C --> C1["Seen in MMLU to MMLU-Pro<br/>off by 9 to 16 points"]
    S --> S1["Seen in two leaderboards<br/>0.15 to 0.31 logits"]
    K --> K1["Seen in LiveBench<br/>off by 2.4 and 4.8 to 5.0 points"]
```

## 3. What the research says

Six searches, a few dozen papers and pages. Many were read only as abstracts or through a summary, so each number must be checked against the paper before we cite it.

| Finding | Source | What we do with it |
|---|---|---|
| Once question difficulty is known from other models, about 50 questions per benchmark are enough to place a new model | *Item Response Scaling Laws*, 2606.07616 (read in part) | Use difficulties known from other models as the prediction |
| Difficulty can partly be read from question text. Simple Rasch models did as well as richer ones with 172 models | *Reliable and Efficient Amortized Model-based Evaluation*, 2503.13335 | Keep Rasch. Treat text as weak help |
| A 2026 competition predicts answers after seeing 0, 1, 3, 7, 15 or 31 real ones, on benchmarks held out whole. We found no benchmark there in two versions | Predictive AI Evaluation Competition, NeurIPS 2026 | Copy the protocol: judge error against answers bought. **A revised version is our gap** |
| With 50 questions, most prediction methods beat random sampling for familiar models, but lose badly for stronger ones (error 13 to 17 against 4.6). Prediction *plus correction* wins in both cases (4.0) | *How Benchmark Prediction from Fewer Data Misses the Mark*, 2506.07673 (table read) | **The main reason for this design:** never trust prediction without correction |
| Prediction plus a random sample gives unbiased averages however bad the predictor is | Prediction-powered inference | The estimator in section 6 |
| Published bridges of 6 or 7 systems can only detect very large problems. Panels should be designed | *Costa*, 2608.14903 (read) | We design one and test it |
| Maintainers should run common models on both versions; no numbers or tests given | 2602.03238 (section 5 read) | We supply them |
| Altered questions behave like copies made from one template, each with its own small shift | Item-cloning models in testing (abstracts) | A random shift per question in the model |

**Is it still new?** We found nothing that links two versions of one benchmark question by question, separates the causes and corrects with a small random sample. Every single part has a close neighbour. The nearest is *Growing
Pains* (2604.12843), which assumes that its shared questions are stable. Not searched well: OpenReview, and papers from November and December 2026. We search again before freezing the rules and before writing.

**Not ours to claim:** that changed questions break a link, that shared questions must match in content, that prediction plus correction is unbiased, or that spreading questions over test takers is efficient. What would be ours: showing how
these play out in real revisions of model benchmarks, the comparison of the two bridges, and a tested rule for choosing between them.

## 4. What our own free tests show

We already own complete tables. So we hide answers, estimate them, and compare with the truth. **All of it is exploratory: this data had been opened before, and the methods were chosen while looking.**

**a. A few hundred scattered answers fix the average** ([`R/plan_two_way.R`](../R/plan_two_way.R)).

![Error of three ways to link](../figures/v4_two_way.png)

Typical error in points of the new models' average, worse of two divisions of the models:

| 300 new answers | Kept questions alone | Forward bridge | Back bridge, plain random answers | Back bridge, prediction corrected | Coverage of the last |
|---|---|---|---|---|---|
| MMLU to MMLU-Pro, 134 open models | 16.1 | 2.9 | 2.9 | **2.2** | 95% |
| Same, 142 chat models | 16.2 | 2.2 | 2.8 | **2.1** | 94–96% |
| 4 to 10 options, 42 hosted models | 10.0 | 1.8 | 2.6 | **1.9** | 95% |
| LiveBench, 38 models | 4.8 | 2.1 | 2.2 | **1.6** | 93–95% |
| Unchanged questions only, 42 hosted | **0.7** | 1.8 | 2.6 | 1.9 | 95% |

- **Both bridges work about equally well.** With 1,000 answers the forward bridge reaches 1.1 to 2.1 points and the back bridge 0.5 to 1.2.
- **The kept questions are not needed.** The prediction uses each model's ability from the new version and each question's difficulty from the old one. Adding the kept questions changes the error by at most 0.1 to 0.2 points.
- **Truly unchanged questions are still the best and cheapest link** (0.7). But nobody can know that they are fine without a check. The check needs about 1,000 answers to vouch for them within 2 to 2.5 points.
- Prediction plus correction needs 40% to 50% fewer answers than plain random sampling. That is useful, not dramatic.
- LiveBench needs a caution: 300 answers are a fifth of its whole target. Our earlier recipe failed there partly because it reran old models on kept questions as well.

**b. Single models are the hard part** (same script). Typical error for one model, in points:

| | Kept questions alone | 1,000 forward answers | 1,000 back answers, one shift | Each model's own back answers only |
|---|---|---|---|---|
| 134 open models | 16.4 | 3.8 | 3.3 | 12.9 (15 each) |
| 142 chat models | 17.0 | 5.2 | 5.1 | 13.1 (14 each) |
| 42 hosted models | 10.4 | 2.5 | 2.5 | 6.1 (48 each) |
| LiveBench | 8.9 | 7.7 | 7.6 | **3.1** (53 each) |

- One shift for everybody is best where the skills are the same, and no number of answers removes the rest.
- On LiveBench it fails, and a model's own answers are better. Combining both, with weights set by how much models deviate, should beat either. **That is the main method to build in S0.**

**c. For running experiments, scatter the answers.** If the old version is fully answered and only 10% of the new-version answers are bought, 42 models ([`R/plan_replay.R`](../R/plan_replay.R)):

| How the roughly 1,600 answers are spread | Change in difficulty off by | Link error off by |
|---|---|---|
| All models, 39 questions | 0.21 logits | 3.2 points |
| 4 models, all questions | 0.22 | 1.4 |
| **Scattered at random** | **0.06** | **0.9** |

This tells us how well a small experiment reproduces a full one. It does not say how well a user could link.

**d. What predicts an answer or a drift?**
- One answer of a model from an unseen family, on a new question: 76% right from scores and difficulty, 77% with the model's old answer added, 83% when all other models' answers to the new question are known.
- Which questions got harder for hosted models: correlation 0.52 with what happened to older open models, whose answers are free. In our scattered design this extra information did not improve the average.
- From text features or word counts: about 1% of the differences explained, and 13% with old difficulty added, out of about 95% possible ([`python/plan_text.py`](../python/plan_text.py)). A language model as judge has not been tried.

**e. What is not solved**
- **Single models**, as shown in (b).
- **A second program** has not yet repeated the tests in this section.
- **Complete tables are assumed.** The 300 answers come on top of a full table for each version. Leaderboards have these; a small team may not.
- **The back bridge needs the old test**, in its old set-up. If it was withdrawn, only the forward bridge is left.
- **The back bridge is paid again for each new group of models.** The forward bridge is paid once.
- **Randomness between runs** and new families outside the table are not in these intervals.

## 5. Approaches compared

| | Approach | New answers | For | Against | Role |
|---|---|---|---|---|---|
| A | Run everything | 100% | Nothing to assume | Pays for precision nobody needs | Gives the truth on owned data |
| B | Few models, all questions | about 10% | Simple | Depends on which models are picked | Baseline |
| C | All models, few questions | about 10% | Simple | Three times the error of scattering | Dropped |
| D | Predict from text, run nothing | 0 | Free | Misses drift; fails on unfamiliar models | Tested in T4 only |
| E | Link through kept questions | 0 | Free; excellent if they are truly unchanged | Off by up to 16 points, with no warning | What we diagnose (T1) |
| F | Forward bridge, scattered | 300 to 1,000, **once** | Serves every later model; works if the old test is gone | Assumes old and new models react alike; its interval is too narrow today | Main method, cheap version |
| G | Back bridge, plain random answers | 300 per group | Interval always honest | More answers | Baseline to beat |
| **H** | **Back bridge, prediction corrected** | **300 per group** | Honest interval, 40% to 50% fewer answers than G | Old test must be runnable | **Main method, averages** |
| **I** | **H plus each model's own deviation** | about 50 per model | Single models too | Still to be built | **Main method, single models** |
| J | Choose each next question adaptively | Perhaps fewer | Cheapest in theory | Hard to audit | Owned data only |
| K | Fit all answers of both versions in one model | Any | Standard in testing | Same assumption as F | Baseline |

## 6. How the method works

1. **Predict.** Fit a Rasch model to each version: the chance of a right answer depends on ability minus difficulty. Ability of the new models comes from the new version, difficulty of the old questions from the old one. Together they
   give a predicted chance *f* for every pair of a new model and an old question.
2. **Sample.** Draw such pairs at random and ask them. Call the results *y*, 0 or 1.
3. **Correct the average.** `mean(y) − λ · (mean of f in the sample − mean of f over all pairs)`. The weight λ, between 0 and 1, comes from the sample. If the prediction is worthless, λ goes to 0 and plain random sampling is left.
4. **Interval.** From the spread of `y − λf`. The number of answers needed falls by the factor 1 − r², where *r* is the correlation of prediction and answer.
5. **Single models (new).** Each model's score = common shift + its own deviation. The sample shows how large deviations usually are. A model with few answers stays near the common shift; one with many follows its own answers.
6. **Diagnose.** Estimate the three causes. Say whether kept questions or a forward bridge would have been enough.

**The three causes (T1), in logits.** Error of the kept-question link = **skills − change − set-up**, where

| Part | Exact meaning | How we predict it without looking at the answer |
|---|---|---|
| Change | Extra difficulty of the new form of a kept question | *Old* models answer both forms, same set-up |
| Set-up | Extra difficulty of the new way of asking | *Old* models answer the same question both ways |
| Skills | Lead of the new models over the old ones on kept questions, minus their lead on the target questions, old forms only | A separate small sample of new models on old questions |

If all parts were measured on the new models, the sum would be right by definition and would prove nothing. So change and set-up are measured on old models only. What is left over is the part where old and new models
*react differently*. T1 says this remainder is small. The skills part needs the most data: about 5,000 answers for a standard error of 1 point, kept apart from the answers used as truth.
Errors are turned into points on the old version's score curve, and the remainder is judged with its interval.

**Tried and dropped:** mixing kept questions and a forward bridge by how much they differ. It made good kept questions up to 1.1 points worse.

## 7. System design

```mermaid
flowchart TB
    subgraph IN["What goes in"]
      R["<b>Registry</b><br/>versions and question map:<br/>kept, changed, dropped, added"]
      T["<b>Existing tables</b><br/>old models on the old version,<br/>new models on the new version"]
    end
    R --> PR["<b>Predictor</b><br/>ability + difficulty,<br/>chance for every pair"]
    T --> PR
    R --> PL["<b>Planner</b><br/>target precision and budget in,<br/>random list of pairs out"]
    PL --> LK["<b>Lock file</b><br/>pair, chance of selection, seed,<br/>role: bridge or truth"]
    LK --> RN["<b>Runner</b><br/>works in waves,<br/>spending limit, can resume"]
    RN --> GR["<b>Grader</b><br/>compares by value,<br/>sample checked by hand"]
    GR --> ST[("<b>Answer store</b><br/>one long table,<br/>only added to")]
    ST -- "bridge pairs only" --> CO["<b>Corrector</b><br/>average, single models,<br/>interval, causes, advice"]
    PR --> CO
    CO -- "not precise enough" --> PL
    CO --> AU["<b>Auditor</b><br/>error and coverage"]
    ST -- "truth pairs, opened once" --> AU
    AU --> RP["<b>Report</b><br/>tables, charts, tool output"]
```

| Part | Job | State |
|---|---|---|
| Registry | Question ID, version, partner in the other version, kind of change, subject. No question text in Git | Exists in three formats; needs one |
| Planner | Turns a precision target into a random list of pairs, balanced over models and questions | **New** |
| Runner | Asks the models | `modern_run.py`, `math_run.py`; must accept a list of pairs |
| Grader | Marks answers | Letters, numbers and formulas done (`math_check.py`) |
| Answer store | model, question, version, set-up, role, wave, chance, answer, right or wrong, cut off, cost, date | **One common format is new** |
| Predictor | Abilities, difficulties and predicted chances | `linking_functions.R` |
| Corrector | Section 6 | Prototype in `plan_two_way.R`; goes into the tool `link_versions.R` |
| Auditor | Compares with pairs the corrector never saw | **New** |

**Built-in rules**
- **The corrector never sees the truth.** Where the old version is asked in full (S1), it gets one random draw at a time. Where it is asked in part (S2), each pair gets its role, bridge or truth, before it is asked. A test fails if the corrector can read more.
- **Waves.** Runs stop when the planned precision is reached or the money is spent, never because of what the result looks like.
- **Nothing is deleted.** Refused and failed replies are stored as such.
- **One command** rebuilds all tables and charts from the store.
- **Two programs.** R makes the results; Python repeats the main numbers independently.

**Choices.** R for statistics and Python for asking models, as now. Plain CSV files: a few hundred thousand rows need no database.

## 8. The studies

```mermaid
flowchart LR
    S0["<b>S0</b> Build the method<br/>owned data, 0 dollars"] --> G1{"Gate 1"}
    G1 --> FZ["Search and review again,<br/>freeze rules v6"]
    FZ --> S1["<b>S1</b> MATH-Perturb<br/>causes switched on<br/>alone and together"]
    FZ --> S2["<b>S2</b> TruthfulQA 2025<br/>a real revision<br/>by its own authors"]
    S1 --> G2{"Gate 2<br/>T1 to T4 judged"}
    S2 --> G2
    S3["<b>S3</b> Artificial revisions<br/>0 dollars"] --> G2
    G2 --> S4["<b>S4</b> Tool, data,<br/>one-page thesis"]
    G2 -. "if unclear" .-> S5["<b>S5</b> Reserve"]
```

### S0. Build the method (0 dollars)
- One data format; planner, corrector and auditor; all owned sets moved into it, LiveBench included.
- Compare approaches B and E to K at 100, 300, 1,000 and 3,000 answers, for group averages *and* single models.
- Build method I, and an honest interval for the forward bridge, which held only 68% of the time in the worst case ([`R/plan_diagnose.R`](../R/plan_diagnose.R)).
- Repeat with incomplete tables, each version fitted separately, to find out what a small team would face.
- Build the prediction of the three causes and test the remainder on owned data.
- **Gate 1**, on every owned set, at least 2,000 draws each: coverage of 93% to 97% for averages *and* single models; method I at least as good as both one shift and own answers; both hold with half-empty tables; the T1 remainder is under 2 points; Python agrees with R.
- **If it fails:** no money is spent, and we rethink.

### S1. MATH-Perturb: each cause alone, then two together (about 12 dollars)
- 39 models, 278 hard maths problems, working shown. The pilot is done: 64% right on the originals.
- **Six conditions:** original; original again; simple change; hard change; original with "answer only"; hard change with "answer only". The last one is new. It tests whether causes add up.
- **Originals are asked in full**, because they are the truth. A fifth of each other condition is asked, scattered. That is 21,700 answers instead of 65,000. In earlier simulations of the five-condition design, a fifth found a true effect of change or set-up in all 16 trials. But
  a control that should pass did so in only 14 of 16, and the skills test found its effect in half and gave a false alarm in 2 of 16. Complete originals should help. We simulate it before freezing, and spend more on skills if needed.
- *Tests:* T1, T2, T3. For skills, maths questions stand in for the MMLU questions of study D.

### S2. TruthfulQA, January 2025: a real revision (about 10 dollars)
- The authors went from 4 or 5 answer options to 2, reworded some questions and dropped others. They state that most models score about the same on both, so that old results stay valid. That is the kind of claim this method should be able to check.
- **Conditions:** old wording with old options (the truth, half of all pairs; 15% for each of the others); new wording with 2 options (the new version); old wording with 2 options; new wording with old options; the first one repeated. This separates wording from options.
- *First test:* the authors' claim itself. Do raw scores stay the same, and does the order of models?
- *Prediction:* 2 options are easier, so kept questions make new models look better than they are.
- The order of answers is shuffled. A link that allows for guessing is compared as well.
- *Why it is a hard test:* with 2 options, guessing gives 50%, which a Rasch model does not expect. And in our own earlier check this benchmark fitted a one-skill model worst of all. T2 should survive both, because its correction does not rest on the model. T1 may not.
- *First steps:* a small download, then a count of kept, reworded and dropped questions, which is not published. Then a pilot of about 1 dollar.
- **Stop if** the average is above 88% or fewer than 300 questions can be paired.
- *Not entirely fresh:* our August audit used a table of 395 models on the old version. The new version and all answers of the hosted models are unseen.

### S3. Artificial revisions (0 to 1 dollar)
- Recombine owned and new answers into many artificial revisions: 0% to 100% of kept questions changed, same or other set-up, matching or other skills.
- *Output:* a chart that tells a benchmark maker when to use which bridge, and one real ranking of models shown before and after the repair.
- T4: old difficulty, text, other models' answers and, for about 1 dollar, a language model asked "which became harder?", compared head to head.

### S4. What others can use
- **The tool:** existing tables in; advice on which pairs to run, the link, its interval and the likely cause out.
- **A public table** of answers by model and question ID, without question text, as far as licences allow.
- **A one-page thesis** with its evidence, for discussion with collaborators before any paper.

### S5. Reserve
- **Omni-MATH-2** (647 of 4,428 problems edited): the only revision by rewording that we found. Harder to grade, and it is unclear whether problems can be paired with the originals.
- **Terminal-Bench 2.0 to 2.1** (28 of 89 tasks revised): only 7 models were run on both. An example, not a test.

**Looked at and dropped:** SWE-bench Lite and Verified (selections, not revisions); HLE-Verified and SimpleQA Verified (scores too low, need a judge); GSM8K-Platinum (10 answers changed); tau-bench (answers by question not found);
BBEH and MMLU-CF (new questions without partners); HELM (adds models, does not revise). **No revision with free answers from 20 or more models on both versions turned up**, apart from those we already use.

## 9. Cost

| Study | In full | This plan | Price per 1,000 answers |
|---|---|---|---|
| S1 MATH-Perturb, six conditions | 65,000 answers, 35 dollars | 21,700, **12 dollars** | 0.54 dollars, from the pilot |
| S2 TruthfulQA, five conditions, up to 817 questions | 159,000, 41 dollars | about 36,000 with pilot, **10 dollars** | 0.26 dollars, from study D |
| S3 language-model judge | | optional, 1 dollar | |
| **Total** | **76 dollars** | **about 22 dollars, hard stop at 27** | |

Most of this money buys the *truth*, which only a test of the method needs. Someone using the method would buy about 300 answers for an average, 8 to 16 cents at these prices, or about 50 per model for single scores.

Why keep 39 models? The number of models and families limits what we can claim, so we cut answers per model instead.

## 10. Rules for believing the result

- Methods are chosen on owned data only. The changed forms of MATH-Perturb and the new TruthfulQA have not been opened.
- Rules v6 are frozen and pushed before the first paid answer. They replace part 2 of rules v5, which was never run.
- Both new benchmarks are reported, whatever they show.
- Two benchmarks are two cases, not proof for all revisions. Coverage is counted over many random draws and divisions of the models, which overlap. We will say so.
- The truth in S2 has its own sampling error of roughly half a point. It is added to every comparison.
- Results are given by release date and by family, with each family left out in turn.
- A critical review before freezing and another after Gate 2.

## 11. Risks

| Risk | What we do |
|---|---|
| **"This is just random sampling"** | The strongest objection, and partly fair. Plain sampling (G) is in every table. The new parts are the evidence that shared questions are neither enough nor needed, the causes (T1) and the limit for single models (T3) |
| Method I does not beat its two parts | Gate 1 fails; the paper covers averages only |
| Causes do not add up | Report which ones interact. That is a finding |
| TruthfulQA is too easy or badly paired | Stop after the pilot; use Omni-MATH-2 or stay with one new benchmark |
| The method is tuned to MMLU | S1 and S2 are the test |
| Few model families, nine in study D | Leave-one-family-out results; add families if cheap ones exist |
| Someone publishes it first | Search at both gates and narrow to what is left |
| Hosted models vanish | All conditions are asked together in each wave |

## 12. Order

| Phase | Work | Done when |
|---|---|---|
| 1 | Read and change this plan | Agreed |
| 2 | S0 | Gate 1 |
| 3 | New literature search, reading the key papers in full, critical review, power check for S1 and S2, rules v6 | Frozen and pushed |
| 4 | TruthfulQA download and pilot | Pilot rules met |
| 5 | S1 and S2 in waves; S3 | Precision reached |
| 6 | Independent check, review | Gate 2 |
| 7 | One-page thesis, talk with collaborators | Agreement on the claim |
| 8 | Paper, if the thesis stands | |

**Where it could go.** The Evaluations and Datasets track of NeurIPS 2027 fits best. Its deadline is not announced; last year's was 6 May. TMLR takes papers all year and judges correctness more than novelty. COLM (last year 31 March) is
probably too early, and ICML (22 January) is out. Comparable papers use 180 to 430 models. We have 276 usable open and chat models on MMLU to MMLU-Pro, and about 40 hosted ones. The owned data give the scale, the new runs give the test.

## 13. To decide

1. **The thesis.** Shared questions are neither enough nor necessary; a few hundred random answers fix the average; single models need their own. Is this the project you want?
2. **The second benchmark.** TruthfulQA (a real revision by its own authors, cheap), or Omni-MATH-2 (rewording only, harder to grade)?
3. **Order.** Suggested: S0 on owned data first, before any spending.
