# Context

*One page. Details: [`log.md`](log.md) (everything done). Plan, agreed: [`notes/research_plan_v5.md`](notes/research_plan_v5.md).
Exact design: [`notes/design_v6.md`](notes/design_v6.md). Rules, frozen 2026-12-27: [`notes/rules_v6_frozen.md`](notes/rules_v6_frozen.md).*
Last updated: 2026-12-30.

**How much evidence there is.** Three benchmarks (MMLU, GSM8K, LiveBench), three pools of models, about 80 to 90 independent models, almost all short right-or-wrong questions.
Six "sets" below are these three benchmarks seen in different ways.

**Claims and their status**

| Claim | Status |
|---|---|
| Kept questions that changed break a link (about 15 points on MMLU to MMLU-Pro; 1.24 logits per question) | **Passed** frozen tests, twice, on MMLU |
| Ten options cost hosted models about as much (1.22 logits) | **Passed** a frozen test |
| Rerunning 10 older models links group averages within 2.5 points | **Passed** on MMLU (1.2 and 2.3; not robust when whole families are resampled). **Failed** its limit on LiveBench |
| Reruns order close pairs of models better than unchanged questions | **Failed** |
| A light revision (MMLU-Redux) links within 0.10 logits through kept questions | **Failed** (0.19) |
| Kept questions link LiveBench within 4 points | **Failed** on one of two splits |
| Predict-then-correct gives honest intervals for single models | **Failed** (S0, rules A2 to A4) |
| Screens for odd questions cannot repair a link through changed questions | **Corrected**: true where 94% changed; where a third were left alone, a strict screen removed more than half of the error (9.5 to 4.3 points) |
| Set-up differences explain the error of unchanged questions; kept questions speak only for their own kind | Exploratory, one case each |
| Same set-up: identical questions predict the rest of the old test within 2 points of ten reruns (T1) | **Not settled** on the function-calling leaderboard: undecided in 2 of 2 cases (4.4 and 2.2 points worse, wide intervals) |
| When the set-up changes, identical questions move by 2 points or more on average (T2, a check) | **Failed** in 3 of 3 cases on that leaderboard (0.8, 0.1, 0.0 points) |
| When the set-up changes, ten reruns link better than identical questions (T3) | **Failed** in 2 of 2 eligible cases on that leaderboard (−0.5, −1.2 points) |
| After a change of the prompt, opposite movements by kind of question and by model cancel in the average (B2) | Exploratory, one case; expected beforehand, tested afterwards |
| Reading stored replies again, with missing types filled in from the tools' descriptions, at least halves the movement of single models between prompts and does better than credit at random (F1: all 26 prompts; F2: prompts that ask for the same form; F3: as F2, without filling in types) | **Not tested.** Our reader failed its blind check twice |
| The movement of models between prompts falls when replies are read leniently, on grades published by Dash (2026) | Description, results known before ([`notes/results_dash.md`](notes/results_dash.md)) |
| When the examples in the prompt are exchanged, the average shift of the other kinds of question misses the shift of one kind by more than 2 points (bAbI in HELM Classic) | **Passed** a frozen test (6.4 points, 5.8 to 7.0); expected beforehand, weak evidence |
| The same among the 11 kinds that never had an example of their own | **Passed by 0.02 points, not relied on**: second program undecided; carried by two kinds that ask the same question as two kinds with examples (without them 1.4 points) |
| On the questions that came in with MMBench 1.1, a model lies more (or less) than 2 points from where its result on the questions that stayed puts it | **Not settled**: undecided in a frozen test (1.98 points, 1.61 to 2.46) |
| One family of questions (where is a person?) carries the movement: −19.0 points against +0.4 for the other 16 kinds | Exploratory, found afterwards |
| A model's new-version score predicts its old-version score within 2 to 8 points; a plain line does as well as our method | Exploratory; the line is a known result |

**Question** (fixed 2026-12-26). When a benchmark is revised, what changes in the scores: for all models together, question by question, and model by model? And what does each change
allow a link between old and new scores to do? Until now the question was: can kept questions that changed still put two versions on one scale, how wrong is the result, and what fixes it?

**What we tested** (design v6; both critical reviews passed; rules for the leaderboard frozen on 2026-12-27, opened on 2026-12-28). Comparing two versions file by file shows which questions are identical. Under the same set-up (prompt, settings, tools, grader), those should predict the rest of the old test about as well as rerunning ten old models, for free (T1).
When the set-up changes, identical questions should move too (T2), and ten reruns should be better (T3). Opened data, exploratory, typical error of a group average in points: same set-up 0.8 against 0.9 for reruns (42 hosted models); changed set-up 3.7 against 1.4 (142 chat models; 3.4 against 0.9 without two collapsed runs) and 2.2 against 0.9 (134 open models).

**Opened once, 28 December 2026: the claim is not confirmed.** Five updates of the Berkeley Function-Calling Leaderboard (rules: [`notes/rules_v6_frozen.md`](notes/rules_v6_frozen.md); results: [`notes/results_v6.md`](notes/results_v6.md)).

| Case | What the maintainers changed | Models | Result |
|---|---|---|---|
| B1, October 2024 | 824 of 3,600 questions corrected, same prompt | 37 | T1 undecided: 4.4 points (−3.6 to 12.3) |
| B3, December 2024 | 293 of 3,623 corrected, same prompt | 63 | T1 undecided: 2.2 (−0.5 to 4.8) |
| B0, August 2024 | Temperature 0.7 to 0.001, some words of the prompt | 34 | T2 fails (+0.8), T3 fails (−0.5) |
| B2, December 2024 | Two passages of the prompt | 38, and 20 without them | T2 fails (−0.1), T3 fails (−1.2) |
| B4, August 2025 | Tool descriptions written in another form | 31, and 21 without it | T2 fails (0.0) |

Two more updates are description: B5 (a wrong language hint, put right) and B6 (nothing changed, full rerun).
**Seen already, without scores:** none of these changes of set-up shows when the question files are compared, and two show nowhere but in the code (`log.md`, R-078).
A second program, written from the text alone and without sight of the first, gives the same verdicts on every set compared (`results/second_program.csv`). A separate check rebuilt all five cases from the raw files.
*T3 could hardly hold:* the average did not move, so reruns had nothing to repair.

**What the average hides** (exploratory, one case, B2; R-093, R-094). Questions that want a tool call rose by 2.8 points, those that want none fell by 6.9; models without the new prompt stayed (+0.2, −0.1). The loss is broad (33 of 38 models) and mostly behaviour (more calls where none is wanted). More than half of the gain is form, and that part comes from three models: the leaderboard's reader often cannot read a call in a code block or in quotation marks, and counts it as wrong where a call is wanted and as right where none is.
11.0% of the pairs of models changed places (0.5% without the new prompt). New hypothesis: *a stable average can hide opposite movements by kind of question and by model, and part of the movement is whether the grader can read the reply.*
**The test on reading replies was not held** (30 December 2026; [`notes/results_format.md`](notes/results_format.md); rules: [`notes/rules_format_frozen.md`](notes/rules_format_frozen.md); D-058 to D-062, D-067). It asked how much of the movement of single models between 26 prompts is left when every call they wrote is read again, on 40 models of November 2025.
- *Why not:* our reader had to agree with a blind reading of 1,000 replies before any score was opened. It failed on 29 December (18 errors among 300 replies, 9 allowed) and was repaired once. On 30 December it made 0 errors among 600 and 7 among 300, both within the limits, but 5 of the 7 are of one model (`CoALM-70B`), where 2 are allowed. The rules give no third check.
- *What it says about our question:* nothing. No score from the 26 prompts was computed for November or December 2025, and none will be.
- *What is left:* development numbers of nine other models (log, D-058 to A-043). They were used to build and repair the reader and are no evidence.
- *Not ours:* that much of the movement between prompts is only format has been shown by others in 2025 and 2026 (R-103). The closest preprint (12 models, multiple choice and school maths) also splits every change into format and answer and tests what is left for each model (R-104). The test would have added the control with credit at random, uncertainty over makers of models, tool calls, and what it means for a link.

**The same measure on the grades of another study** ([`notes/results_dash.md`](notes/results_dash.md); R-105). *A description, not a test.* We knew the results of Dash (2026) before we computed this, and both readings are that author's. Measured against the other models, the typical movement of a model between five prompts is 5.9 points with the strict reading, 2.0 with the lenient one, which reads again only what the strict one could not read, and 2.5 with as much credit at random. By themselves 5 of the 12 models move by more than 2 points with the strict reading and 1 with the lenient one; counted in squares, 95% of what is left is one model's. That most of the large changes are format is that author's finding; ours are only the control and the intervals over makers. These data do not show whether the movement is at least halved. These data do not show whether reading again does better than credit at random. These numbers do not replace our test on the leaderboard, which was not held: other tasks, another reader, and no prediction made before.

**Next: a second benchmark.** [`notes/plan_second_benchmark.md`](notes/plan_second_benchmark.md). Two questions about links. (1) Does reading again make a link better for single models? No public store can test it blindly: the best one has models from only 2.8 independent families, where we ask for 4 (D-065). The verdicts published with the closest preprint allowed a description only (above). (2) Does the shift of some kinds of question predict that of another kind? **Opened once, 30 December 2026** ([`notes/results_helm.md`](notes/results_helm.md); rules [`notes/rules_helm.md`](notes/rules_helm.md); D-068 to D-072): HELM Classic, 38 older models, bAbI with 20 kinds of question under three sets of five examples. It hardly does: off by 6.4 points, against 6.6 for no shift at all. First part passed, second by 0.02 points only and not relied on. MedCalc-Bench was recounted and is not used: 154 of its 433 changes reach a model, and three fifths of those are the same few reworded words (R-101).

**One model at a time, MMBench 1.0 to 1.1: opened once, 30 December 2026, undecided** ([`notes/results_mmbench.md`](notes/results_mmbench.md); rules [`notes/rules_mmbench.md`](notes/rules_mmbench.md); D-073 to D-075). From its result on the 2,509 questions that stayed, a model's result on the 708 that came in is missed by 1.98 points (1.61 to 2.46) once the noise of the questions is taken off; limit 2. We cannot say that this is because the questions are new: old questions taken away by whole wordings are missed by about as much. One answer file had no key for the test part; with it the result is the same.
On the revisions already open (exploratory, R-109) the miss was 2.3 to 7.6 points for new questions of another kind, 0.6 where new questions were made like the old ones (CIFAR-10.1), and 0.0 to 2.1 for whole scores with an unchanged set-up.

METR and tau stay closed: they cannot test this.

**Our own runs: pilot done, rules frozen, nothing bought** (D-056: the identical questions moved by less than 2 points in both B0 and B2; design 6d and 9; `log.md`, D-052 to D-056). Two real revisions, BIRD (questions to SQL) and three science subjects of AGIEval, each version under the old and the new prompt.
- *Pilot* (27 December 2026): 40 models, 1,600 answers, then 640 more to test the reader; 3.17 of the 5 dollars agreed. Its two prompts had different questions, so it says nothing about the movement we study.
- *What it changed.* Token limit 16,384 instead of 8,192 (77 of 1,600 answers had been cut off). One reader of ours for both prompts, because the official ones disagree with it on 22% of the AGIEval verdicts; so the runs test a changed *prompt*, not a whole set-up. Our reader failed its test twice (3.3% and 1.7% other letters with the old prompt, where 1% was allowed; in the second test none of them changed right or wrong). It is repaired, and a blind sample of the full run decides before any score by prompt is computed. 57 of 3,062 correct BIRD queries ask for today's date, so "now" is fixed for all queries.
- *Full run, not bought:* 27 models from 17 makers, those whose run costs at most 5 dollars. BIRD about 39 dollars, with AGIEval 52. Nobody has published answers per question on both versions (R-089), and free offers cover mainly the cheap models (R-090).
- *Order (D-055):* rules frozen, then the free leaderboard test, then the decision about money. If identical questions moved by less than 2 points in both B0 and B2, nothing is bought. Rules: `notes/rules_own_frozen.md`; tests: `R/own_tests.R`; both frozen before the leaderboard is opened.
- *Said beforehand:* T3 needs a movement of about 3 points on BIRD and about 5 on AGIEval; prompts alone may move scores by less.

**Why it matters.** Versions get compared as if their scores meant the same thing. If
the questions meant to connect them have shifted, the comparison is wrong and nobody
can tell.

**How we test it.** Take models that ran both MMLU and MMLU-Pro. Pretend half took only
the old test and half only the new one, link them through the kept questions, then check
against the truth, which we know because every model took both.

**What we found** (134 models on the first benchmark pair; full version in
[`notes/results_v2.md`](notes/results_v2.md))
- Going from 4 to 10 options makes a question 1.24 logits harder than leaving it alone.
- Linking through all kept questions makes newer models look 14.7 MMLU points worse than
  they are. In our split the true gap is small, so the sign flips; with a larger gap the link would understate it.
- Dropping outliers, fit audits and a guessing correction do not fix it.
- Using only unchanged questions, or rerunning 10 older models, comes within about 1.2 to
  2.4 points for a group average. Neither meets our 0.10-logit standard on both splits.
- In three small models run by us with one fixed prompt, the options carry the effect (0.92 to 0.98 logits). Not tested in large models.
- Exploratory: counting only the original four options removes about 87% of the shift.
- **Second pair** (GSM8K to GSM-Symbolic, 37 models, answers without working): new names and
  numbers make a problem 1.01 logits harder and put the link off by 1.25. We had predicted much
  less. Larger numbers explain about a third. With working shown the drop is only 3 points
  (89% to 86%), and scores are too high there to test a link.
- On the development data, rerunning older models worked in both pairs if the link has a slope (1 to 3 points for a group
  average) and ordered close models better than unchanged questions (78% against 55%). Neither held up later (see the table above).

**Data.** 6,482 MMLU questions reused in MMLU-Pro (388 unchanged, 4,798 with 10 options,
1,296 other). 179 models with verified runs on both tests; 134 score at least 35 on MMLU.
From August: a Rasch fit audit of six benchmarks and a corrected simulation grid.

**Tested with rules frozen first, mostly on the same benchmark and model families** ([`notes/results_v3.md`](notes/results_v3.md), rules frozen first)
- *142 unseen chat models.* The recipe (rerun 10 older models on 300 questions) is off by 1.2 and 2.3 points for a group
  average, inside the 2.5 limit. A plain shift through the same reruns did slightly better. For one model the error is 6 to 8 points, more than
  we had stated, and close pairs are not reliably ordered better. Most of these models come from known families. The main finding repeats (1.24 logits).
- *A light revision, MMLU-Redux.* We predicted a link within 0.10 logits through the kept questions. It was 0.19, and 0.13 of that
  is there even when nothing changes. A strict, repeated outlier screen makes it much worse; milder ones do not.
- *42 hosted models with working shown, 4 against 10 options.* The added options cost them about as much: 1.22 logits (1.01 to 1.44), 75% to 61%.
  All kept questions give a link that is off by 9 to 10 points. The recipe is off by 0.9 and 1.5 points, but fails its second test: unchanged
  questions order close pairs better, and probably link better here (0.2 and 0.7 points; they win 71% of redraws). They were off by 4.6 in the chat models.
  *Why:* where the two versions were run with different set-ups, the same models answered identical questions differently (−0.15 to −0.31 logits), and that is most of the error.
  With one set-up it is about 0.05. Which method to prefer when is exploratory. All errors are typical errors, not maximums.

- *LiveBench, the first real revision outside MMLU* (38 models). Two tasks replaced, the rest kept word for word. Kept questions were off by 2.4 and 5.0 points, the recipe by 5.2 and 3.5. Both miss
  the frozen limit of 4. The kept tasks measure something else than the removed ones; for questions of their own kind the error is 1.4 and 1.6.

**Working thesis** (not proven). Kept questions can link two versions only if three things hold: the questions did not change, they are asked the same way, and they measure the same skills as
what was removed. The first failed in frozen tests. The second and third each rest on one exploratory case. Rerunning older models covers the first two, but not the third when the skills differ between models.

**Tool.** [`R/link_versions.R`](R/link_versions.R) does the recipe on two answer tables and states its own error.

**S0: predict, then correct, on six sets we already own** (0 dollars, exploratory; [`notes/results_s0.md`](notes/results_s0.md)). Gate 1 **not passed**.
- *Averages.* A random sample of 300 old answers has a typical error of 1.2 to 2.2 points, as sampling theory predicts. A sample spread over difficulty does as well as correcting a prediction.
- *Single models failed.* The 95% intervals held for as few as 85% of the models. The repairs were tuned on the same data and are not results.
- *Three checks of our own* went against us: a plain line through the scores does about as well as our method; errors nearly double with only 8 to 17 new models; only six models in all our data are clearly odd, too few for any warning.
- *Withdrawn:* "5 old questions replace 14 to 121" (an unfair comparison) and the proposal to make single models the main question.

**Research and review, 2026-12-26** (`research_notes/Single model score linking evidence/`, outside this repository). The straight line between scores on two versions of a test has been known since 2019 for image benchmarks. Our kind of estimate has a textbook
name (small area estimation), and theory says a cheap error bar can hold on average over models but not for a named model. Nobody publishes a conversion between versions with an error bar. Free per-question results exist for agents, code, images and
judged answers (16 to 220 models each). A critical review of the direction advised: keep "why kept questions fail" as the spine, measure, and stop building methods.

**Plan.** Plan v5, agreed 2026-12-26: [`notes/research_plan_v5.md`](notes/research_plan_v5.md). For each revision measure noise, the common shift, how unevenly questions moved, and how differently models react. First on our data, then on free public
results held out by benchmark (the leaderboard above), then our own paid runs (above). The merged search lists 560 revisions, 14 of which we could run ourselves. The paper waits.
Earlier plans: [`notes/research_plan_v3.md`](notes/research_plan_v3.md), [`notes/research_plan_v4.md`](notes/research_plan_v4.md).

**Main risks**
1. The two tests used different prompts: MMLU gave examples from the question's own
   subject, MMLU-Pro gave the same five maths examples to everyone. This made little
   difference in three small models; larger ones were not tested.
2. The unchanged questions are not a random sample.
3. Only nine model families in the hosted set, and two of our own predictions failed (light revision, close pairs).
4. Three benchmarks, three pools of models, almost all short right-or-wrong questions. Many models are close relatives.
5. Part of the newest hypothesis is already published by others (R-103). Recheck before writing.
6. "Why not just rerun the models?" So rerunning is one of the methods we compare.

**Do not claim:** first to equate or link LLM benchmarks; that MMLU and MMLU-Pro are
"equated"; that more than 20 anchors adds nothing (tested, wrong).

**Rules.** Log every decision. Reseed before every `simdata()` call (bug in mirt 1.46.1). Freeze criteria before opening the main comparison. R for
results, Python for data. Use only the pinned MMLU-Pro release; today's differs. Never share question text.
