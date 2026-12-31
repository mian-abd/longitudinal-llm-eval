# Toward Longitudinal Comparability in LLM Evaluation

When a benchmark gets a new version, scores on the old and the new one are compared as if they were on one scale. **What really changes in the scores: for all models together, question by question, and model by model? And can old and new scores still be linked?**

We answer with public results of real revisions: MMLU to MMLU-Pro and MMLU-Redux, GSM8K to GSM-Symbolic, LiveBench, LiveCodeBench, SWE-bench, CIFAR-10.1, MMBench 1.0 to 1.1, and seven updates of the Berkeley Function-Calling Leaderboard. HellaSwag, whose questions come from two pools, and MMLU and GSM8K at two places (HELM and the first Open LLM Leaderboard) serve as tests of single assumptions.

> **Status, 30 December 2026.** What passed tests whose rules were public before the data were opened: *kept questions that changed break a link* and *ten older models run again repair it for group averages* (both on MMLU; the second missed its limit on LiveBench), and *other kinds of question are a poor forecast for one kind* (weak evidence). On single models, one came out above its limit, narrowly: *in HellaSwag a model typically misses its forecast from ActivityNet to WikiHow by more than 1.5 points* (1.9; the reason stays open). The newest one, *the same MMLU questions at two places*, ended **undecided** (1.8 points, 0.7 to 5.2). **Our main claim was not confirmed.** The rest of the picture for single models is exploratory.
> One page: [`context.md`](context.md). Every step and decision: [`log.md`](log.md). All results by date: [`notes/results_by_date.md`](notes/results_by_date.md).

## What to do with it

*A **link** is a rule that turns a score on one version into a score on the other. **Kept questions** are those that stand in both versions.*

- **You compare across versions:** do not subtract. Draw a line through models that took both versions, as Recht et al. (2019) and Miller et al. (2021) did for image models, and say what was changed between them.
- **You keep a benchmark:** as a precaution, leave prompt, settings and grader alone when questions change, or run both. Do not link through kept questions that were edited. Publish the answers per question; without them nobody can check a link.
- **You read an error bar:** it covers more questions of the same kind, asked in the same way. A lead of 1 or 2 points on one pool of questions may not hold on another: on HellaSwag about one such pair in four stood the other way round.

## What we see so far

![One point per model: MMLU-Pro in two random halves, MMLU-Pro by source, HellaSwag by source](figures/one_model.png)

*One point is one model. **Top:** its accuracy on a second set of questions against its accuracy on a first, with the line through all models. **Bottom:** how far it lies from the prediction made by the models of all other makers. Grey band: the usual 95% interval, computed from the number of questions. Red triangles: models outside it. Between random halves of MMLU-Pro (a, one split) nearly all models land inside. Between its questions from MMLU and those from other sources (b) about half do, and between the two sources of HellaSwag (c) 69%. With every maker counting the same it is 97, 38 and 84%. Exploratory, except that (c) shows the data of a frozen test, which was decided on the size of the miss and not on these shares.*

```mermaid
%%{init: {'theme': 'neutral', 'flowchart': {'wrappingWidth': 460, 'nodeSpacing': 18}}}%%
flowchart LR
    R["A benchmark<br/>is revised"] --> A["All models<br/>together"]
    R --> B["Question<br/>by question"]
    R --> C["Model<br/>by model"]
    A --> A1["Edited kept questions: link off by 9 to 15 points"]
    A --> A2["Ten older models run again: within the limit<br/>on MMLU, not on LiveBench"]
    B --> B1["Other kinds of question: a poor forecast<br/>on LiveBench and bAbI"]
    C --> C1["Another pool: 1.9 points on HellaSwag (narrowly<br/>above the limit), 2 to 3 on MMLU-Pro (exploratory)"]
    C --> C2["Changed prompt or settings: 1.5 to 4.9 points,<br/>unchanged 0.1 to 1.2 (exploratory)"]
    C --> C3["Same questions at two places: undecided"]
```

### 1. All models together: kept questions that changed break the link

Most questions that MMLU-Pro took over from MMLU got ten options instead of four. Linking the two versions through them makes newer models look about 15 points worse than they are. **This passed tests fixed beforehand**: on 134 open models (14.7 points; rules and result were published together, see the table below) and on 42 hosted models that show their working (8.8 points, with two thirds of the kept questions changed). On 142 further models nobody here had looked at it was 15 points; that number was named beforehand, without a limit. Running ten older models on 300 new questions instead was off by 1.2 to 2.3 points on those 142, inside its limit. It missed its limit on LiveBench.

![Error of a group average by way of linking, on three groups of models](figures/group_average.png)

*Dashed line: 2.5 points, the limit fixed beforehand for reruns in (b) and (c). The recipe for reruns was chosen on (a).*

### 2. Question by question: other kinds of question can be a poor forecast

On LiveBench the questions that stayed were about code and typos, the ones that left mostly word puzzles, and the link through them missed our limit. On bAbI, where only the examples in the prompt were exchanged, the average shift of the other kinds of question forecast the shift of one kind hardly better than "no shift" (off by 6.4 and 6.6 points). A stable average can also hide opposite movements: on the function-calling leaderboard one change of the prompt raised scores by 2.8 points where a tool call was wanted and lowered them by 6.9 where none was (one case, exploratory).

On that leaderboard a changed prompt moved the average of all models by less than 1 point, three times. That is not the rule: on identical questions averages moved by 2.5 and 4.2 points on MMLU and by up to 3.5 on bAbI when examples or scoring changed ([details](notes/results_error_bars.md)).

![Change of every model on identical questions, October to December 2024](figures/one_update.png)

*One point is one model, the red diamond is the mean, and the number of questions is in brackets. Two passages of the prompt were rewritten; the models in (b) did not meet that change.*

### 3. Model by model: a stable average can hide models that moved

*Exploratory, except for the two frozen tests at the end.* Take out what moves all models alike, and ask how far one model still lies from its forecast, compared with what the textbook error expects. The function-calling leaderboard gives the fairest look, because its models answered nearly the same questions again at every update:

![Change of each model on identical questions, for seven updates of one leaderboard](figures/updates_models.png)

*One point is one model, the red diamond is the mean, and the number of models is in brackets. "Not affected": models in the same update that did not meet the change. The mean change is under 1 point everywhere; single models moved further after a changed prompt or settings than without one (exploratory). In points beyond the noise of the questions: [table](notes/results_error_bars.md).*

Set against what the textbook formula expects:

- **Prompt or settings changed: 1.6 to 3.5 times the expected error** (3 updates). In two of them, models that did not meet the change serve as a control: those that met it missed about four times as much (90% limits 1.3 to 12 and 2.7 to 7.4). The third, August 2024, is weak: its 3.1 rests on one maker (1.3 without it), and only 5 of 34 models lie outside their bar.
- **Not changed: 0.3 to 1.2 times** (6 comparisons). Under 1 is normal here: the formula counts a question asked twice as two.
- **Questions of another kind or source** are the second case. In MMLU-Pro, 95% bars around the forecast from the MMLU questions held 38% and 43% of the real results on the others when every maker counts alike, 52% and 41% when every model does; on HellaSwag, below, 84% and 69%. More questions from the same sources do not repair it. It need not be another source: inside MMLU, science questions forecast one model's result on the humanities no better (about 3 points off, beyond the noise of the questions).

![Typical miss by number of questions](figures/floor.png)

*Red: the forecast is for questions of the other sources, or for CIFAR-10.1 in (c). Blue: for other questions of the first set. Dashed: what the formula expects.*

**A frozen test of this second case, on HellaSwag, came out above its limit, narrowly.** Its questions come from ActivityNet and from WikiHow, and every model answered both in one run. From the first to the second, one model typically misses its forecast by 1.9 points beyond the noise of the questions (1.57 to 2.35, limit 1.5; 355 models). Random halves show nothing. Of two models 1 to 2 points apart on ActivityNet, about one pair in four stands the other way round on WikiHow, against 1 to 3 in a hundred between random parts (looked at afterwards). **This does not show that the source is the reason:** groups of topics inside WikiHow miss each other by 1.1 to 1.3 points too, and the planned comparison inside ActivityNet had too few topics for a verdict. Details: [`notes/results_hellaswag.md`](notes/results_hellaswag.md).

![Typical miss of one model between groups of questions, HellaSwag](figures/hellaswag.png)

*Black: the frozen test, with its limit as a dashed line. White: shown beside it, without a verdict.*

**A frozen test of the first case ended undecided.** On MMLU, asked, run and graded by two organisations (HELM and the first Open LLM Leaderboard), the typical miss for one model was 1.8 points, but it could be anywhere from 0.7 to 5.2; the limit was 1.5 (20 models of 10 makers scored). So it is not settled for single models whether asking, running and grading must stay the same. When the leaderboard repeated its own runs with the same version of its program, the typical miss for models of ten makers was under 1.5 points, but not by much (0.6; 0.3 to 1.4). The two results are not shown to differ. More: [`notes/results_two_places.md`](notes/results_two_places.md).

![The same questions at two places, one point per model](figures/evaluators.png)

*Dashed: equal scores. The two models marked in (a) are of one maker and carry the wide range; this was seen afterwards.*

The formula is not wrong: it assumes questions from one pool, and says so. All 83 comparisons, what others have shown before, and what may not be concluded: [`notes/results_error_bars.md`](notes/results_error_bars.md).

## Every test with rules fixed first

Rules and limits were pushed before the data were opened, and each set was opened once. *One exception:* for the 134 open models the rules were written before the comparison was run, but went online in the same commit as the result, so nobody can check the order from here. In the newer tests the programs were frozen too, and a second program had to agree. Between freeze and opening lay a day for the function-calling leaderboard, and minutes to hours for the others.

| Asked | Data | Verdict |
|---|---|---|
| Kept questions that changed break a link (error beyond 0.10 logits) | MMLU to MMLU-Pro, 134 open models | **Passed**: −1.06 logits, 14.7 points |
| The same | 4 to 10 options, 42 hosted models | **Passed**: −0.82 logits, 8.8 points |
| The same, for milder changes (new names and numbers) | GSM8K to GSM-Symbolic, 37 hosted models, answers without working | **Broken too**: −1.25 logits, 10 points; we had predicted a mild shift |
| Ten options make a question harder (over 0.10 logits) | 134 open models; 42 hosted models | **Passed** twice (1.24; 1.22) |
| The harm falls as models get better | 134 open models | **Not supported** (−0.09, −0.20 to 0.01) |
| Some way of linking stays within 0.10 logits on both splits | 134 open models | **None did**; ten reruns came closest (0.09 and 0.12), screens for odd questions failed by far |
| Ten reruns link group averages within 2.5 points | MMLU to MMLU-Pro, 142 chat models; 42 hosted models | **Passed** on the first (1.2 and 2.3), but not robust: with whole families of models drawn again the second number is above 2.5 in 12 to 40% of cases (`R/rerun_families.R`). Met on the second (0.9 and 1.5), but the rule there also asked for the next line but one, so **as a whole it failed** |
| The same within 4 points | LiveBench, 38 models | **Failed** (5.2 and 3.5) |
| Reruns order close pairs of models better than unchanged questions | 142 chat models; 42 hosted models | **Passed** on the first, not robust; **failed** on the second |
| The error we stated for ten reruns is right within half to one and a half times | 142 chat models | **Yes** for averages; for single models it was twice as large as stated |
| A light revision links within 0.10 logits | MMLU-Redux | **Failed** (0.19 and 0.11) |
| Dropping odd questions is no better there | MMLU-Redux | **Supported** |
| Kept questions link within 4 points | LiveBench | **Failed** on one of two splits (2.4 and 5.0) |
| They come closer than reading the new questions as the old ones | LiveBench | **Passed** (against 22 to 24 points) |
| Same set-up: identical questions do as well as ten reruns | Function calls, 2 updates | **Undecided**, twice |
| Changed set-up: identical questions move by 2 points on average | Function calls, 3 updates | **Failed**, three times |
| Changed set-up: ten reruns do better | Function calls, 2 updates | **Failed**, twice |
| Reading stored replies again halves the movement between prompts | Function calls, 26 prompts | **Not held**: our reader failed its blind check |
| The other kinds of question miss the shift of one kind by more than 2 points | bAbI, 38 models | **Passed** (6.4), expected; a stricter second part passed by 0.02 and is not relied on |
| On added questions a model lies more, or less, than 2 points from its forecast | MMBench 1.0 to 1.1, 134 models | **Undecided** (1.98, 1.61 to 2.46) |
| From ActivityNet to WikiHow a model misses its forecast by more than 1.5 points | HellaSwag, 355 models | **Above the limit**, narrowly (1.90, 1.57 to 2.35), expected; by its rules it cannot support "same pool" as an assumption |
| Asked, run and graded at another place, a model misses its forecast by more, or less, than 1.5 points | MMLU, HELM to the first Open LLM Leaderboard, 20 models | **Undecided** (1.79, 0.73 to 5.19) |
| The same when the leaderboard repeats its own run (control) | MMLU, 25 models | **Below the limit**, not by much (0.57, 0.26 to 1.36) |
| The same as the first on another benchmark | GSM8K, 21 models | **Above the limit** (10.6), expected from a known fault of the leaderboard's stop rule; weak evidence |

## How a test is done here

```mermaid
%%{init: {'theme': 'neutral'}}%%
flowchart LR
    A["Old results, already open:<br/>find a pattern"] --> B["Rules, limits and programs<br/>written and attacked<br/>by two reviews"]
    B --> C["<b>Frozen and pushed</b>"]
    C --> D["Data opened<br/>once"]
    D --> E["Second program and<br/>separate checks"]
    E --> F["Reported,<br/>whatever it says"]
```

## Use it on your own benchmark

```bash
Rscript R/link_versions.R old.csv new.csv 2
```

Two files with columns `model, question, correct`. Models in both files form the bridge. It prints old-version scores
for the new models, the likely error of the group average, roughly how many more models to rerun for the target (here 2 points),
and whether the kept questions changed, or that there are too few shared models to tell. Tested on multiple-choice data only; do not rely on its output for single models.

**For single models** there is a second program. It needs one more table, `model, developer`, because models of one developer resemble each other and must not predict each other:

```bash
Rscript R/check_one_model.R first.csv second.csv developers.csv limit=1.5
```

It predicts each model's result on the second set from its result on the first, through the models of all other developers, and prints the typical error beyond the noise of the questions (K) with its interval, how many results the usual 95% interval really holds, a control with random halves, and the models that look broken. It gives back every number for single models in our main table to within 0.01 points (`Rscript R/check_one_model.R known`). It checks a link on models that took both sets; it does not give an error bar for a new model.

**For a model that can no longer be run**, `Rscript R/convert_score.R old.csv new.csv developers.csv guess=25` turns its old score into a new one with an interval, or refuses. Exploratory: on two pools inside one run, not on a change of version, the 90% intervals contained 94% (MMBench, plus or minus 4.8 points) and 91% (HellaSwag, 3.6) of models released some months earlier. That does not show that it holds in general: [limits](notes/results_convert.md).

## Where things are

| | |
|---|---|
| One page, claims and their status | [`context.md`](context.md) |
| Everything done, with every decision | [`log.md`](log.md) |
| Results | [by date](notes/results_by_date.md), [error bars](notes/results_error_bars.md), [two places](notes/results_two_places.md), [HellaSwag](notes/results_hellaswag.md), [MMBench](notes/results_mmbench.md), [bAbI](notes/results_helm.md), [function calls](notes/results_v6.md), [replies read again](notes/results_format.md), [grades of another study](notes/results_dash.md), [predict, then correct](notes/results_s0.md), [converted scores](notes/results_convert.md), [first two pairs](notes/results_v2.md) |
| Frozen rules | [MMLU-Pro](notes/analysis_rules_v3.md), [function calls](notes/rules_v6_frozen.md), [replies](notes/rules_format_frozen.md), [bAbI](notes/rules_helm.md), [MMBench](notes/rules_mmbench.md), [HellaSwag](notes/rules_hellaswag.md), [two places](notes/rules_two_places.md), [our own runs, not bought](notes/rules_own_frozen.md) |
| Plan and design | [`notes/research_plan_v5.md`](notes/research_plan_v5.md), [`notes/design_v6.md`](notes/design_v6.md) |
| **Check one of our tests yourself** (nobody outside the project has yet) | [`notes/check_it_yourself.md`](notes/check_it_yourself.md) |
| Setup, data, how to run everything again | [`notes/setup_and_data.md`](notes/setup_and_data.md) |
| Question text and replies | Never stored here; tables hold IDs and counts only |
