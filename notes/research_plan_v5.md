# Research plan, version 5: what a revision does to scores

2026-12-26. **Agreed on 2026-12-26 (log D-044): the question, the free downloads and the way of working. No money is approved.** The exact design is worked out in [`design_v6.md`](design_v6.md), which goes beyond section 5 and 6 below where the two differ.
It replaces [`research_plan_v4.md`](research_plan_v4.md). It was written after the owner objected that all our evidence is one kind of data, after five research notes and an independent critical review, and after three checks of our own.

## 1. The short version

- **My last recommendation was wrong.** I proposed to make single models the main question. The literature, the review and our own checks all speak against it.
- **What holds.** When the kept questions of a revision have changed, a link through them breaks, and no screen on the questions can see it. This is the only result that passed tests fixed beforehand.
- **What does not hold.** The methods we built. A plain line through the scores does about as well, and that line is a known result from 2019.
- **The objection is right.** We have three benchmarks, almost all short right-or-wrong questions, and about 80 to 90 independent models.
- **New approach: stop building methods and measure.** For every revision we can get, on five kinds of tasks, measure three things: how much all models move together, how unevenly the questions moved, and how differently the models react. Free public results exist for this.
- **Cost.** 0 dollars for everything except one last test. The cap of 27 dollars stays, and is not approved yet.

**Words used here**

| Word | Meaning |
|---|---|
| Kept questions | Questions that appear in both versions, changed or not |
| Link | The rule that turns a new-version score into an old-version score |
| Shift | How much harder or easier the new version is for all models together |
| Line | The straight relation between old and new scores across models, on a logit scale |
| Spread (τ) | How far single models lie from that line, after noise is removed |
| Noise | What changes when the same model is asked again, or asked other questions of the same kind |
| Pool | A group of models that were run in the same way |
| Held-out set | Data that stays unopened until the rules are fixed, and is then used once |
| Points, logits | Percentage points of a score; the unit of difficulty in our model (near 50%, one logit is about 25 points) |

## 2. What we got wrong

The independent review counted our written predictions: **7 of 7 "it breaks" predictions held; 8 of 13 "it works" predictions failed.** After each failure the question moved on to a claim not yet tested.

| | Mistake | Evidence | What changes |
|---|---|---|---|
| 1 | "Six datasets" | Three benchmarks and three pools of models. The 276 MMLU models behave like about 34. Each set has 5 to 7 effective families | Count benchmarks and pools, not sets |
| 2 | The main question changed three times since August, twice in three days | README, `context.md` and plan v4 each stated a different one | One question, fixed (section 4, section 8) |
| 3 | A complicated method before the plain one | A plain regression on the new score, with no model of questions, ties our method on four of six sets | Plain methods first; no new methods (section 5) |
| 4 | Sampling theory reported as a finding | "300 answers put the average within 1.2 to 2.2 points" is the standard error of 300 answers | Say so; keep only the comparison with kept questions (3 to 16 points) |
| 5 | An unfair comparison | "5 questions do the work of 14 to 121" compares with a method that ignores a score everyone has. It restates a correlation of 0.85 to 0.99 | Withdrawn |
| 6 | Pretend old and new groups | In a real revision the new models are stronger than every old one. Predicting the strong half from the weak half is off by 6 to 9 points on GSM8K without working, against 3 in our split | Always test weak-to-strong |
| 7 | Repairs tuned on the test data | I3's interval is ±10.5 points with 5 questions (covers 99.5%) and too narrow with 150 (89.8%) | I2, I3 retired |
| 8 | A warning for odd models, from six cases | Our inclusion rules had already removed most such models | Dropped as a claim |
| 9 | Recommending before reading | The line is known since 2019; our estimator has a textbook name; a 2024 paper already tests single models against such a line | Literature first (done, section 3) |
| 10 | Next tests of the same kind | MATH-Perturb and TruthfulQA are short-answer questions again, planned on the same pool of hosted models. With 39 models, a perfect method fails "93% of models covered" 31% of the time | MATH-Perturb withdrawn; held-out sets of other kinds (section 6) |
| 11 | Pushing before checking | Most reviews removed text that was already public | Review before README (section 8) |
| 12 | A yardstick that loosened | 0.10 logits, then 2.5 points, then 4 points, then "typical 3 to 7" | Fixed yardsticks (section 5) |
| 13 | "No other free data exists" | Wrong: free results exist for agents, code, images and judged answers | Section 6 |
| 14 | No outside feedback | Nothing has gone to collaborators since the summer | Section 7, step 1 |

What the review said we did well: failures are logged without softening, rules came before tests, a second program repeats the numbers. "The weakness is not honesty. It is speed."

## 3. What the research says

Notes: `research_notes/Single model score linking evidence/` (five topics and the review). Report: `reports/Single model score linking evidence.md`. Both are kept outside this repository. Many sources were read only in part; the notes mark what was not verified.

| | Known | Source |
|---|---|---|
| The line | Scores on a rebuilt test set lie on a straight line against the original, on a probit or logit scale. Fit 0.995 to 1.00 for ImageNetV2 and CIFAR-10.1, over 200 to 3,000 models | Recht et al. 2019; Taori et al. 2020; Miller et al. 2021 |
| Off the line | The distance of a model from the line has a name ("effective robustness"). Models trained on other data lie above it. The line fails for some kinds of change | Taori et al. 2020; later critiques |
| Language models | Authors show gap charts, almost never a fitted line. Our researcher's fits of published tables: GSM8K to GSM1k, slope 1.00, 2.5 points around the line (63 models); HumanEval to HumanEval+, 1.4 points (26 models) | GSM1k and EvalPlus papers; fits are ours |
| Noise | A model's GSM1k gap correlates only 0.46 between two prompt formats. On agent benchmarks the harness alone moves scores by 3 to 6 points | GSM1k paper; reports of 2026 |
| Kind of link | Predicting one test from another is "projection", the weakest link in testing: it depends on the population and is biased for unusual examinees | Mislevy 1992; Holland and Dorans 2006 (not opened) |
| Single units | Many units, each with a small sample and a good predictor: this is small area estimation. Its intervals hold on average over units, not for a named unit. Intervals valid for every unit gain at most about 15% in width | Rao and Molina (not opened); Armstrong et al. 2022; Yu and Hoff. The 15% is our researcher's derivation; published simulations show 0 to 13% |
| Averages | Correcting a prediction equals a classic survey estimator, and ties with a well-spread sample | Fogliato et al. 2024; Mozer et al. 2026 |
| Extrapolation | Trained on the weaker half of models and tested on the strongest, learned predictors are off by 13 to 17 points at 50 questions; a random sample by 4.6 | arXiv 2506.07673 |
| Closest work | ConStat fits a map between a benchmark and a reference benchmark on reference models, and tests one model against it | Dekoninck et al. 2024 |
| Practice | Nobody publishes a conversion with an error bar. Maintainers rerun, or warn against comparing. A lab can rerun for tens to hundreds of dollars. Those who cannot rerun are outside trackers and auditors | Maintainers' statements, 2025 to 2026 |

| | Open, as far as we found |
|---|---|
| 1 | Why links through kept questions fail in language-model benchmarks, and that screens cannot detect it (our confirmed result; nothing like it found) |
| 2 | The same three measurements across kinds of tasks: shift, question changes, spread of models |
| 3 | Splitting a model's distance from the line into sampling noise, run-to-run noise, and a real reaction to the revision |
| 4 | A conversion for one model with an interval that was checked on models held out, and a rule for when not to convert |

**Two consequences.** First, a paper about a new linking method would be weak: the parts exist. Second, a guaranteed cheap error bar for a *named* model is impossible in principle. The new version's results buy precision on average over models. For one named model, only its own answers give a guarantee.

## 4. The question

One question. Once agreed, the same words go into README, `context.md` and this plan.

> **When a benchmark is revised, what changes in the scores: for all models together, question by question, and model by model? And what does each change allow a link between old and new scores to do?**

This stays with the proposal: it is about linking versions through kept (anchor) questions. The proposal hoped fit statistics could validate anchors. Our answer so far is that they cannot, and the plan now asks what can.

| Part | What is measured, per revision | State of our evidence |
|---|---|---|
| 0. Noise | How much a score moves when nothing changed: other questions of the same kind, another run | Not measured yet |
| 1. Shift | How much all models move together. How far a link through kept questions misses it | Measured in three benchmarks |
| 2. Questions | How unevenly kept questions moved. Whether a screen can see it | **Confirmed** with frozen tests, MMLU only |
| 3. Models | The slope of the line. The spread around it after noise is removed. How much of it is family, strength, or a few odd models | Exploratory |

**Claims to test.** Limits marked X are fixed in the rules after the building sets and before any held-out set is opened (section 7).

| | Claim | Wrong if |
|---|---|---|
| C1 | A link through kept questions misses the shift by about the average change of those questions. Expected to be worse for agents, where a new grader or harness hits all tasks at once | On held-out revisions with changed kept tasks, the miss differs from that average by more than X |
| C2 | Old and new scores lie on a line in every kind of task, with slope near 1 when both versions ask for the same skills | The line explains less than X of the differences between models in a held-out set |
| C3 | The spread is a property of the revision: measured in one half of the models, it predicts the other half within a factor of 1.5. It is larger where content was replaced than where questions were repaired | It does not carry over, or rests on two or three models |
| C4 | A line fitted on weaker models is biased for the strongest. No direction predicted yet; that is fixed after the building sets | No bias beyond noise in any held-out set |
| C5 | Design arithmetic follows from parts 0 to 3: a spread sample fixes the shift at the binomial rate; one model needs about p(1−p)(1/E² − 1/τ²) of its own answers for a target error E; no cheap guarantee exists for a named model | Measured errors on held-out sets are more than 1.5 times what the arithmetic says |

## 5. Approach

```mermaid
flowchart TD
    A["Public per-question results<br/>of models on both versions"] --> S["Common store<br/>(one format for all benchmarks)"]
    S --> M0["Part 0: noise"]
    S --> M1["Part 1: shift,<br/>and how far kept questions miss it"]
    S --> M2["Part 2: how unevenly<br/>questions moved"]
    S --> M3["Part 3: line and spread of models,<br/>weak-to-strong test"]
    M0 & M1 & M2 & M3 --> T["One table per revision"]
    T --> B["Building sets:<br/>fix code, yardsticks and limits"]
    B --> F["Rules and code frozen and pushed"]
    F --> H["Held-out sets, each opened once"]
    H --> G{"Same pattern<br/>across kinds of tasks?"}
    G -->|yes| P["One paid test on an unopened revision,<br/>then the design page and write-up"]
    G -->|no| N["Narrow the message to where it holds"]
```

**Complete tables, not sampling schemes.** Every set below has models with full results on both versions. All four parts can be read from those tables directly. No answers are bought, and nothing is predicted and corrected.

**Methods, fixed. No new ones.**

| Method | Role |
|---|---|
| Compare raw scores across versions | What people do now |
| Link through kept questions (all; unchanged only) | Part 1 |
| Plain sample spread over difficulty, exact interval | The only interval valid for a named model |
| Plain line: old logit = shift + slope × new logit + the model's own deviation. Slope fixed at 1, and free. Deviations normal, and heavy-tailed | Part 3, and the baseline for everything |
| ConStat's map, with no bridge answers | Baseline from the literature |
| Corrected prediction with a fixed weight (AIPW) | Baseline from the literature for averages |
| Rasch model of single questions | Part 2 only, where the question is the object |

H, I, I2, I3, J and K from plan v4 stay in the tables as "tried" and are not recommended. A new method may be added only if the plain line loses by 0.5 points or more on most sets, and then only on building sets.

**Yardsticks, fixed.**
- Logits and points, both.
- Median, 95th percentile and worst model beside the typical error. Three models carried 26% to 61% of the squared error in every set.
- Share of close pairs of models put in the right order.
- For intervals: coverage for each model and on average, and a score that punishes width.
- All uncertainty by resampling whole families of models.

## 6. Data

**Owned** (three benchmarks, three pools): exploratory use only. These pools are spent.

**New and free.** None needs an account. All would be used for analysis only; we would publish derived numbers, never the files. Where no licence is stated, we should ask the maintainers before publishing.

| Pair | Kind of task | Models on both | What changed | Size | Licence | Role |
|---|---|---|---|---|---|---|
| CIFAR-10 to CIFAR-10.1 | Image classification | 30 | New images, same procedure | 2 MB | MIT (code) | Building: our pipeline must reproduce the published line |
| LiveCodeBench v5 to v6 | Code, hidden tests | 28 to 35 | 175 new problems, none edited | 14 MB | None stated | Building |
| SWE-bench full test to Verified | Software agents | 24 systems | 500 of 2,294 tasks kept after human screening | Small result files (repository 348 MB) | None stated | Building |
| ImageNet to ImageNetV2 | Image classification | 67 | New images, same procedure | 161 MB | MIT (code) | Held out: the line with many models |
| tau-bench to tau2-bench | Agents with tools, in dialogue | 30 | Tasks repaired, a domain added | 380 MB | None stated, third party | Held out. First check its totals against the official leaderboards |
| METR time horizon 1.0 to 1.1 | Long autonomous tasks | 16 | 155 tasks kept (53 updated), 73 added, 15 removed; harness changed too | 39 MB | No licence file | Held out: kept tasks that changed, for agents |
| MMBench v1.0 to v1.1 | Vision and language, multiple choice | 220 | Not itemised | Part of 5.9 GB | Apache-2.0 | Held out: the only set large enough for statements about single models |
| AlpacaEval 1 to 2 | Open answers, graded by a model | 51 | Same prompts, new grader | About 1.1 GB | CC BY-NC | Held out: a change of set-up only |

Reserve: ARC-AGI-1 to ARC-AGI-2 (about 32 models, no shared tasks, 1.7 GB), SWE-rebench windows (25 models), BFCL to BFCL v4 (26 models, 2.8 GB).

**A large public data bank** (`measurement-db` on Hugging Face): 281 benchmark folders of per-question results, among them both tau versions. It is behind a sign-up form, so only the owner can open it. Worth finding out which pairs in it are versions of one benchmark.

**Why hold out by benchmark.** A split of models from one pool tests little: the groups are alike by design. A claim is tested only on a revision that was never opened.

## 7. Steps

| Step | What | Cost | Needs |
|---|---|---|---|
| 0 | **Clean house.** One question in README, `context.md` and this plan. A table of every claim with its status (passed a frozen test, failed one, exploratory) at the top of `context.md`. Overstated sentences corrected (begun today) | 0 | Agreement on the question |
| 1 | **One page to collaborators**: the confirmed result, the failed ones, this plan, and three questions (is this useful; which version pairs exist in public data banks; where to register tests) | 0 | The owner sends it; a draft can be written here |
| 2 | **Owned data, described properly.** Parts 0 to 3 for the six sets with the fixed methods and yardsticks. Weak-to-strong split. Spread in each half of the models. Noise from the repeated runs we have. Marked exploratory | 0 | Nothing |
| 3 | **Building sets**: CIFAR-10.1, LiveCodeBench, SWE-bench. Make the store and the four parts work for images, code and agents (partial credit, repeated runs, tasks all or none solve). Check: the CIFAR line must match the published one | 0 | OK to download about 20 MB and the SWE-bench result files |
| 4 | **Freeze.** Rules v6: for each held-out set one deciding number, the limits X, the code version, a dry run on shuffled data. Pushed, and registered outside if wanted. One independent review between freezing and opening | 0 | Nothing |
| 5 | **Held-out sets**, each opened once: ImageNetV2, tau, METR, MMBench, AlpacaEval | 0 | OK to download about 1.7 GB |
| | **Gate.** Same pattern across kinds of tasks: go on. Shift and spread small outside multiple choice: narrow the message to "changes of options and numbers break links; repairs do not". Mixed: say under which conditions | | The owner decides |
| 6 | **One paid test on an unopened revision**: TruthfulQA, January 2025 (4 or 5 options became 2; its authors say scores stay about the same). Predictions with a sign, registered first. Models outside our 45 where possible | 10 to 27 dollars | Approval of the budget |
| 7 | **Design page and tool**, then the paper outline. The paper stays on hold until the gate | 0 | Nothing |

Withdrawn: the MATH-Perturb study (same pool of models, problems probably seen in training, designed for the old question). Its pilot cost 0.43 dollars; nothing more is spent on it.

## 8. Rules of work

1. **One question**, fixed until two new kinds of benchmarks are analysed. A change needs a dated entry that says which result would have kept the old question.
2. **One table of claims with their status**, at the top of `context.md`. A paper is written from the claims that passed or failed frozen tests.
3. **Hold out by benchmark**, not by model.
4. **Freeze code, not prose.** The version of the script, a dry run on shuffled data, the baseline and the yardstick are all in the rules.
5. **One deciding number per test**, not 27 cases.
6. **Every method tried is shown.**
7. **Nothing enters README before an independent check.**
8. **A repair counts only after it passes on a new benchmark.**
9. **Slower.** No test on the day its rules are written. *(Dropped by the owner on 30 December 2026, D-071: a test is opened when its rules are pushed and both reviews have signed.)*

## 9. What a paper could say, if the tests hold

| Could say | Could not say |
|---|---|
| Kept questions that changed break a link by about their average change, and screens cannot see it: shown on multiple choice, then tested on agents, code and images | That we are first to link versions, or that versions are "equated" |
| What a revision does to scores, in four parts, across kinds of tasks, with held-out tests | That we have a new linking method |
| How much of a model's distance from the line is noise | That a single model's converted score can be guaranteed cheaply |
| Plain design advice with arithmetic, and its limit for named models | That 5 questions replace 121 |

## 10. Risks

1. **Few models per set** (16 to 30 for agents). Statements about single models rest on MMBench and ImageNetV2 only. Say so.
2. **Licences.** Three sets state none, one is non-commercial, one comes from an unknown third party. Analysis only; ask before publishing; drop a set rather than guess.
3. **Agents are noisy.** Harness and run-to-run noise of 3 to 6 points can hide a revision's effect. Part 0 must come first; where repeats are missing, the spread cannot be separated from noise.
4. **The pattern may not be general.** Then the message narrows (the gate). That is a result, not a failure of the plan.
5. **Someone publishes first.** Our public repository already ranks first in a web search for the single-model idea. The measurement study is harder to copy, since it needs the held-out design.
6. **It is "only" a measurement study.** Reviewers may want a method. Our answer: the methods exist; what is missing is knowing when they may be used.
7. **Our own speed.** Rule 9.

## 11. For you to decide

1. **The question in section 4.** Is this the one to fix?
2. **Downloads.** First the building sets (about 20 MB and the SWE-bench result files), later the held-out sets (about 1.7 GB).
3. **Registering tests outside** (for example on OSF). It needs an account of yours. Public pushes with a fixed code version are the alternative.
4. **Collaborators and data bank.** Whether to send the one page, and whether you sign up for the data bank.
