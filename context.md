# Context

*One page. Everything done, step by step: [`log.md`](log.md). All results by date: [`notes/results_by_date.md`](notes/results_by_date.md). Plan: [`notes/research_plan_v5.md`](notes/research_plan_v5.md). The longer page that stood here until 30 December 2026 is in the history of this file.*
Last updated: 2026-12-31.

**Now:** the small addition to the finished draft is done (D-099, D-100): a converted score with an interval built from the errors of newer models of other developers, or a refusal, checked backward in time. On two pools inside one run the 90% intervals contained 94% (MMBench, plus or minus 4.8 points) and 91% (HellaSwag, 3.6) of models released some months earlier; the old models lie off the line all the same, by 1.6 and 1.0 points. Exploratory, no change of version, part of MMBench seen before: [`notes/results_convert.md`](notes/results_convert.md), R-138. The draft with this addition is signed by both reviews and waits for the owner. There is no next question: the one chosen on 30 December is withdrawn (D-098). No paid run is approved. The reviews advise not to hold the draft any longer.

**Question** (fixed 2026-12-26). When a benchmark is revised, what changes in the scores: for all models together, question by question, and model by model? And what does each change allow a link between old and new scores to do?

**Why it matters.** Versions get compared as if their scores meant the same thing. If the questions meant to connect them have shifted, the comparison is wrong and nobody can tell.

## Working thesis

What a revision does to a link depends on what was changed, and on whether one asks about all models together or about one model.

| What was changed | All models together | One model |
|---|---|---|
| **The kept questions** (options, wording) | The link through them breaks: off by about 15 points on MMLU to MMLU-Pro. **Passed** frozen tests on MMLU (134 open and 42 hosted models); by its frozen table also broken on GSM8K, for answers without working only. Running ten older models again repairs it on MMLU (**passed**), not within our limit on LiveBench (**failed**) | A line forecasts one model within 2 to 8 points; exploratory |
| **Prompt or settings** | Hardly anything on the function-calling leaderboard, under 1 point in 3 cases: our main claim **failed**. Elsewhere averages did move: 2.5 and 4.2 points on MMLU, up to 3.5 on bAbI, 7.9 on GSM8K (known fault); exploratory | On the same leaderboard 1.6 to 3.5 times as far from the forecast as the textbook error expects (3 updates), without a change 0.3 to 1.2 times (6 comparisons); exploratory. The same MMLU questions at two places, HELM and the first Open LLM Leaderboard: 1.8 points (0.7 to 5.2), **undecided** at a limit of 1.5 |
| **The pool the questions come from** (kind, source) | One kind of question hardly forecasts the shift of another: bAbI, **passed**, weak evidence. Kept questions of LiveBench missed the limit, one case | MMLU-Pro: 3 to 4 times as far on questions of other sources, even with 5,222 of them; exploratory. Inside MMLU it is as much between science and the humanities (about 3 points), and nothing between random halves; exploratory. MMBench: added questions missed by 2.0 points, **undecided**. HellaSwag, ActivityNet to WikiHow: 1.9 points, **above the limit** of 1.5, narrowly; the reason (source, subject, length, few topics) stays open |
| **Questions only, set-up kept** (a few to all of them) | Whether identical questions link as well as ten reruns: **undecided**, twice, on the function-calling leaderboard (T1) | Whole scores: 0.2 to 1.2 times the expected error (17 comparisons, in 6 of them old answers were used again); exploratory. For the untouched questions alone, bars that know which questions are shared did not always hold |

So a link through kept questions, with the usual error bar for one model, **assumes** three things: **the kept questions did not change; both versions are asked, run and graded the same way; the kept questions come from the same pool as those they stand for.** The evidence differs:
1. *Unchanged questions:* breaking this breaks the link for averages; frozen tests on MMLU **passed**.
2. *Same way of asking and grading:* **not confirmed for averages** (failed in 3 of 3 cases) and **not settled for single models** (undecided). We keep it as a precaution, and what we have on it is exploratory.
3. *Same pool:* **above the limit** in one test (HellaSwag), narrowly, which does not settle it.

We do not know that the list is complete. A broken assumption does not always show either: on GSM8K the bars held although every question had been rewritten, but with 100 old questions those bars were 7 to 8 points wide on each side and could hardly fail.

Numbers and limits: [`notes/results_error_bars.md`](notes/results_error_bars.md).

**How much evidence there is.** Ten benchmarks or leaderboards; MMLU counts several times. Most questions are short and graded right or wrong. The models of the large makers are missing from several sets.

## Claims and their status

| Claim | Status |
|---|---|
| Kept questions that changed break a link (about 15 points on MMLU to MMLU-Pro; 1.24 logits per question) | **Passed** frozen tests on MMLU: 134 open models (14.7 points; rules and result published in one commit) and 42 hosted ones (8.8 points). On 142 unseen chat models 15 points, a number named beforehand without a limit |
| Ten options cost hosted models about as much (1.22 logits) | **Passed** a frozen test |
| Rerunning 10 older models links group averages within 2.5 points | **Passed** on MMLU, 142 chat models (1.2 and 2.3; not robust: with whole families drawn again the second is above 2.5 in 12 to 40% of cases, `results/rerun_families.csv`). On the 42 hosted models the limit was met (0.9 and 1.5), but the rule also asked for the order of close pairs and **failed** as a whole. **Failed** its limit on LiveBench |
| Reruns order close pairs of models better than unchanged questions | **Failed** |
| A light revision (MMLU-Redux) links within 0.10 logits through kept questions | **Failed** (0.19) |
| Kept questions link LiveBench within 4 points | **Failed** on one of two splits |
| Predict-then-correct gives honest intervals for single models | **Failed** (S0, rules A2 to A4) |
| Screens for odd questions cannot repair a link through changed questions | **Corrected**: true where 94% changed; where a third were left alone, a strict screen removed more than half of the error (9.5 to 4.3 points) |
| Set-up differences explain the error of unchanged questions; kept questions were a poor forecast for other kinds | Exploratory, one case each |
| Same set-up: identical questions predict the rest of the old test within 2 points of ten reruns (T1) | **Not settled** on the function-calling leaderboard: undecided in 2 of 2 cases (4.4 and 2.2 points worse, wide intervals) |
| When the set-up changes, identical questions move by 2 points or more on average (T2, a check) | **Failed** in 3 of 3 cases on that leaderboard (0.8, 0.1, 0.0 points) |
| When the set-up changes, ten reruns link better than identical questions (T3) | **Failed** in 2 of 2 eligible cases on that leaderboard (−0.5, −1.2 points) |
| After a change of the prompt, opposite movements by kind of question and by model cancel in the average (B2) | Exploratory, one case; expected beforehand, tested afterwards |
| Reading stored replies again, with missing types filled in from the tools' descriptions, at least halves the movement of single models between prompts and does better than credit at random (F1: all 26 prompts; F2: prompts that ask for the same form; F3: as F2, without filling in types) | **Not tested.** Our reader failed its blind check twice |
| The movement of models between prompts falls when replies are read leniently, on grades published by Dash (2026) | Description, results known before ([`notes/results_dash.md`](notes/results_dash.md)) |
| When the examples in the prompt are exchanged, the average shift of the other kinds of question misses the shift of one kind by more than 2 points (bAbI in HELM Classic) | **Passed** a frozen test (6.4 points, 5.8 to 7.0); expected beforehand, weak evidence |
| The same among the 11 kinds that never had an example of their own | **Passed by 0.02 points, not relied on**: second program undecided; carried by two kinds that ask the same question as two kinds with examples (without them 1.4 points) |
| On the questions that came in with MMBench 1.1, a model lies more (or less) than 2 points from where its result on the questions that stayed puts it | **Not settled**: undecided in a frozen test (1.98 points, 1.61 to 2.46) |
| From ActivityNet to WikiHow in HellaSwag, one model typically misses its forecast by more than 1.5 points beyond the noise | **Above the limit** in a frozen test, narrowly (1.90 points, 1.57 to 2.35); expected. By its rules it cannot support the third assumption: the second arm had too few topics for a verdict, and the reason stays open ([`notes/results_hellaswag.md`](notes/results_hellaswag.md)) |
| The same MMLU questions, asked, run and graded at two places: one model typically misses its forecast by more, or less, than 1.5 points | **Not settled**: undecided in a frozen test (1.79 points, 0.73 to 5.19). The range comes from one maker's two models; seen afterwards, no verdict ([`notes/results_two_places.md`](notes/results_two_places.md)) |
| The same when one organisation repeats its run with the same program (MMLU, ten makers, at least 35% right) | **Below the limit** in the same test, not by much (0.57 points, 0.26 to 1.36). Not shown to differ from the row above |
| The same on GSM8K, HELM to the leaderboard | **Above the limit** (10.6 points), expected from a known fault of the leaderboard's stop rule; weak evidence |
| Of two models 1 to 2 points apart on one pool, about one pair in four stands the other way round on the other (random parts: 1 to 3 in a hundred) | Exploratory, HellaSwag, found afterwards |
| One family of questions (where is a person?) carries the movement: −19.0 points against +0.4 for the other 16 kinds | Exploratory, found afterwards |
| A model's new-version score predicts its old-version score within 2 to 8 points; a plain line does as well as our method | Exploratory; the line is a known result |
| Intervals from the errors of newer models of other developers contain models released some months earlier about as often as announced (90%): 94% on MMBench at plus or minus 4.8 points, 91% on HellaSwag at 3.6. The old models still lie 1.6 points above and 1.0 below the line | Exploratory; two pools inside one run, no change of version; part of MMBench seen before ([page](notes/results_convert.md)) |
| Whole scores with an unchanged set-up: the usual error bar was wide enough for single models. It was too narrow in two of three updates of the leaderboard that changed prompt or settings, and on the questions of other sources in MMLU-Pro | Exploratory (83 comparisons, [`notes/results_error_bars.md`](notes/results_error_bars.md)) |

## Where things stand

- **Opened, each once:** the function-calling leaderboard (28 December), bAbI, MMBench, HellaSwag and the test on two places (30 December). **Not held, for good:** the test on reading replies again (our reader failed its blind check twice; no score from those prompts for November or December 2025 was opened).
- **Our own runs:** a pilot for 3.17 dollars; rules frozen; nothing bought, because the condition set beforehand was not met (D-056).
- **Closed:** METR and tau; they cannot test this.
- **Read (R-119):** the closest papers in full and a second search. None holds a single model's miss against its error bar on revised questions or another pool.
- **Now (D-087, A-069):** the paper draft is written, outside this repository; fifth version (A-069), set in a conference template with nine pages of main text, signed by both reviews on 30 December 2026. All charts have one look (`R/figures_paper.R`, D-090). No further test comes before it (D-084). The second assumption goes in as a precaution: a frozen test on averages that failed, one on single models that ended undecided.
- **Then:** the finished paper, built on this table, with every test that failed.

**Tool.** [`R/link_versions.R`](R/link_versions.R) links two answer tables through models that took both versions and states its own error. For group averages only.

**How we work.** Rules, limits and programs are attacked by two reviews, frozen and pushed; data are opened once; a second program and separate checks follow; everything is reported.
