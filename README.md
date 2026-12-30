# Toward Longitudinal Comparability in LLM Evaluation

Linking benchmark variants with validated anchor items.

When a benchmark ships a "v2," scores on v1 and v2 are not on the same scale,
yet they are routinely compared as if they were. This project tests whether the
questions kept across a revision (the anchors) can link old and new scores, with the
linking methods of educational measurement. In the cases studied so far they mostly
cannot, and fit audits do not rescue them.

> **Status, 2026-12-30.** Evidence so far: three benchmarks (MMLU, GSM8K, LiveBench) and five updates of one public leaderboard for function calling.
> One result passed tests fixed beforehand: kept questions that changed break a link. The recipes below worked in some cases and failed in others.
> The test of our main claim, opened once on 28 December 2026, **did not confirm it** ([results](notes/results_v6.md)). The one planned after it **was not held**, because our reader of replies failed its blind check twice ([why](notes/results_format.md)). The third, on kinds of question, **passed its first part**, as expected; its second part passed by a hair and does not support more ([results](notes/results_helm.md)). The fourth, on new questions and single models, **did not decide** ([results](notes/results_mmbench.md)). Plan: [`notes/research_plan_v5.md`](notes/research_plan_v5.md).
> Short version: [`context.md`](context.md). Everything done, step by step: [`log.md`](log.md).

## The test of our main claim: not confirmed

*Same question, same difficulty?* Comparing two versions of a benchmark file by file shows which questions are identical. The claim we tested:

```mermaid
flowchart TD
    A["Two versions, compared<br/>question by question"] --> B{"Did the set-up change?<br/>(prompt, tools, grader)"}
    B -->|"No"| C["Link through the identical<br/>questions: free"]
    B -->|"Yes"| D["Identical questions move too:<br/>rerun old models"]
```

A first look at data we had already opened, so it is a reason to test the claim and not evidence for it. Under one set-up the free link did about as well as rerunning ten old models, except on LiveBench, where whole tasks were exchanged.
After a change of set-up it was two to four times worse.

![Error of links through all kept questions, identical questions, and ten reruns, for seven revisions](figures/v6_links.png)

**The test.** The [Berkeley Function-Calling Leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html) corrected its questions several times, reran its models and publishes every answer. Five of its updates fit the two halves of the claim. We chose the models and questions from file comparisons, prompt lengths, copied replies and the code that asks and reads them, without looking at a score.

```mermaid
flowchart TB
    subgraph same["Same set-up: is the free link good enough? (T1)"]
        direction LR
        B1["<b>B1</b>, 4 to 21 Oct 2024<br/>824 of 3,600 questions corrected<br/>37 models"]
        B3["<b>B3</b>, 6 to 29 Dec 2024<br/>293 of 3,623 corrected<br/>63 models"]
    end
    subgraph other["Changed set-up: do identical questions move? (T2, T3)"]
        direction LR
        B0["<b>B0</b>, 25 Jul to 11 Aug 2024<br/>temperature 0.7 to 0.001<br/>34 models"]
        B2["<b>B2</b>, 21 Oct to 6 Dec 2024<br/>two passages of the prompt<br/>38 models, 20 without them"]
        B4["<b>B4</b>, 14 Jun to 26 Aug 2025<br/>tools described in another form<br/>31 models, 21 without it"]
    end
    subgraph none["No test, only description"]
        direction LR
        B5["<b>B5</b>, to 3 Nov 2025<br/>a wrong hint taken back<br/>81 models"]
        B6["<b>B6</b>, to 16 Dec 2025<br/>nothing changed, all rerun<br/>72 models"]
    end
    same ~~~ other ~~~ none
```

| | Same set-up: B1, B3 | Changed set-up: B0, B2, B4 | B5, B6 |
|---|---|---|---|
| Question | Is the free link within 2 points of ten reruns? | Do identical questions move, and are ten reruns better? | How far do questions move when one hint, or nothing, changes? |
| Verdict | Yes, by fixed rules | Yes, by fixed rules | None, description |

**Files do not show everything.** In August 2025 the 150 Java and JavaScript questions of this leaderboard were renamed. The code that builds the prompts no longer recognised them and told every model that their tools are written in Python, until a fix in November. The question files look identical throughout. We found it because the published prompt lengths changed. In December 2024 the notes mention a grammar correction to the shared prompt, but not that a paragraph was added. In August 2025 the program that reads the replies changed as well, which touches only the models that met the new prompt; four of them had to leave the test for it.

**Rules first.** The rules, with checksums of the programs and of all prepared answers, were frozen on 27 December 2026: [`notes/rules_v6_frozen.md`](notes/rules_v6_frozen.md). The data were opened once, on 28 December 2026. A second program, written from the text without sight of the first, gives the same verdicts ([`results/second_program.csv`](results/second_program.csv)), and a separate check rebuilt the numbers of all five cases from the raw files. The full design is in [`notes/design_v6.md`](notes/design_v6.md).

### What came out

![The frozen tests on the function-calling leaderboard, case by case](figures/v6_bfcl.png)

- **Same set-up (T1): not settled.** Undecided in both cases. Identical questions were not shown to do as well as ten reruns.
- **Changed set-up (T2, T3): the claim fails.** On average over the models, identical questions stayed within 2 points in all three cases, and the free link was less than 1 point worse than ten reruns in both cases that count. T3 could hardly hold here: with no movement of the average, reruns have nothing to repair.

### What the average hides

*Exploratory: looked at after the opening, one case (B2), no verdict.* Between October and December 2024 two passages of the shared prompt changed. The questions below did not.

![Change of every model on identical questions, October to December 2024](figures/v6_b2_models.png)

- **Two opposite movements cancel.** Scores rose by 2.8 points (0.4 to 5.1) on questions that want a tool call and fell by 6.9 (4.1 to 9.7) on questions that want none. The 20 models that did not meet the new prompt moved by 0.2 and 0.1. The loss is broad: 33 of 38 models. The gain is not: 20 of 38 rose, and without the five largest gains 0.3 points are left.
- **The loss is mostly behaviour.** Models made more calls where none was wanted. Eleven models can be compared with themselves: −10.0 points with the shared prompt, 0.0 through their maker's own interface.
- **More than half of the gain is form, and that part comes from three models.** The leaderboard's reader often cannot read a call in a code block (99% unreadable when the block is labelled `json` or `python`). It counts such a reply as wrong where a call is wanted, and as *right* where none is wanted. In December more replies could be read.
- **Places change.** 11.0% of all pairs of models swapped places, against 0.5% without the new prompt. One model went from place 29 to 3 of 38 (+20 points), mostly because the grader could now read its replies.

So: a stable average does not mean that nothing changed. Compare models only within one dated run. Full results, with everything that speaks against them: [`notes/results_v6.md`](notes/results_v6.md).

### Does it go away when the replies are read again? Not tested: our reader failed twice

If part of a model's movement is only that the grader could not read its reply, stored replies can be read again for free. The same leaderboard asked 200 questions under 26 prompts and published every reply. The test would have asked, on 40 models whose scores under these prompts we had not seen, how much of the movement of single models is left when every call they wrote is read. Before any score, other readers write down by eye what 1,000 replies say, and our program must agree.

```mermaid
flowchart LR
    A["Replies of 9 models,<br/>August 2025:<br/>development"] --> C["<b>Rules frozen</b><br/>28 December 2026"]
    C --> D["Blind check 1:<br/><b>not passed</b><br/>18 errors in 300, 9 allowed"]
    D --> F["<b>One repair</b>, signed by<br/>both reviews. No score from<br/>these prompts seen"]
    F --> G["Blind check 2:<br/><b>not passed</b><br/>7 errors in 300, 9 allowed;<br/>0 in 600, 6 allowed;<br/>most for one model: 5, 2 allowed"]
    G --> E["<b>Test not held.</b><br/>No score from these<br/>prompts was opened"]
```

**The test was not held.** The program that reads the replies failed its first blind check (18 errors among 300 replies, 9 allowed) and was repaired once; in the second check it made 7 errors among 300 and 0 among 600 (9 and 6 allowed), with at most 5 of the 300 for one model (2 allowed) and at most 0 of the 600 for one model and form (1 allowed). By the rules there is no third check, and no score from these 26 prompts was opened for November or December 2025.

Details: [`notes/results_format.md`](notes/results_format.md). Rules: [`notes/rules_format_frozen.md`](notes/rules_format_frozen.md).

- **What went wrong.** Both totals were within the limits. But our reader misread five of the eight replies of `CoALM-70B` among the 300, and two errors are allowed for one model. In these replies it mixes up the brackets of its calls. A person can still read them; our reader kept a stray bracket as part of a value, or found no call. The model had five errors in the first check too. The repair mended those five, but not these other layouts.
- **Why we do not leave that model out.** It would change the rules after seeing the outcome. The limit for a single model was there for this case: a model that our reader cannot read would seem to move between prompts when only the reading does.
- **What is not ours.** That much of the movement between prompts is only format or grading has been shown by others in 2025 and 2026 ([`log.md`](log.md), R-103). The closest work ([Dash 2026](https://doi.org/10.20944/preprints202611.0378.v1); 12 models, multiple choice and school maths) also fixed a strict and a lenient reading in advance, splits every change into format and answer, and tests what is left for each model. The test would have added the control with credit at random, uncertainty over makers of models, tool calls, and what it means for comparing old and new scores.
- **Next.** Do kinds of question move differently on a second benchmark? Tested below.

### The same measure on the grades of another study

*A description, not a test.* We knew the results of Dash (2026) before we computed this, and both readings are that author's. Measured against the other models, the typical movement of a model between five prompts is 5.9 points with the strict reading, 2.0 with the lenient one, which reads again only what the strict one could not read, and 2.5 with as much credit at random. By themselves 5 of the 12 models move by more than 2 points with the strict reading and 1 with the lenient one; counted in squares, 95% of what is left is one model's. That most of the large changes are format is that author's finding; ours are only the control and the intervals over makers. These data do not show whether the movement is at least halved. These data do not show whether reading again does better than credit at random. These numbers do not replace our test on the leaderboard, which was not held: other tasks, another reader, and no prediction made before.

Paper: [Dash 2026](https://doi.org/10.20944/preprints202611.0378.v1). All numbers and limits: [`notes/results_dash.md`](notes/results_dash.md). Written down beforehand: [`notes/describe_dash.md`](notes/describe_dash.md).

### Do all kinds of question move together? On bAbI no, because one family of questions moved

When a set-up changes, the average may hide that some kinds of question gain while others lose. We saw that once (above) and tested it on other data: 38 older models in the public store of HELM Classic answered the same 1,000 questions of bAbI three times, each time with five other examples in the prompt. Rules frozen and pushed first ([`notes/rules_helm.md`](notes/rules_helm.md)), opened once, on 30 December 2026.

![Change of each kind of question from the first to the third set of examples](figures/helm_kinds.png)

```mermaid
flowchart TD
    A["38 models, 1,000 questions of 20 kinds,<br/>the same under three sets of examples"] --> B["For each kind: how far does the average shift<br/>of the other 19 kinds miss its own shift?"]
    B --> P["<b>First part: passed</b><br/>typical miss 6.4 points (5.8 to 7.0), limit 2<br/>expected beforehand, weak evidence"]
    P --> Q["<b>Second part: passed by 0.02 points</b><br/>11 kinds that never had an example of their own<br/>second program: undecided"]
    Q --> W["<b>We do not lean on the second part.</b><br/>Two of the 11 ask the same question as two kinds<br/>that had examples. Without them: 1.4 points"]
```

- **What moved is one family.** Four kinds that ask where a person is fell by 19 points from the first to the third set of examples; the other 16 moved by +0.4 on average. The third set has no such example.
- **What it means for a link.** On bAbI the average shift of the other kinds was hardly a better forecast for one kind than no shift at all (off by 6.4 and 6.6 points). This suggests that questions connecting two versions should include the kinds whose presentation changed. We have not tested that.
- **What speaks against it.** By an earlier rule of ours the test would have been stopped, because a development set was too noisy; we changed that rule before opening it. The grouping of the four kinds was found afterwards. Part of the fall is the form of the reply. The models are old. That examples like the question help is known.

All numbers and limits: [`notes/results_helm.md`](notes/results_helm.md).

### How far off is one model on questions that came in later? On MMBench our test did not decide

A link is right on average. For one model it can still be wrong. We asked how far, on a benchmark whose version 1.1 kept 2,509 questions, dropped 439 and added 708. Rules frozen and pushed first ([`notes/rules_mmbench.md`](notes/rules_mmbench.md)), opened once, on 30 December 2026, with 134 models of 41 makers.

```mermaid
flowchart LR
    A["One model's result on<br/>the 2,509 questions that stayed"] --> B["Line fitted on models<br/>of all other makers"]
    B --> C["Its expected result on<br/>the 708 new questions"]
    C --> D["Typical distance from the<br/>real one, noise taken off:<br/><b>1.98 points (1.61 to 2.46)</b>"]
    D --> E["Limit set beforehand: 2 points<br/><b>Undecided</b>"]
```

- **We cannot say that new questions as such move a single model.** Looked at afterwards: old questions, taken away by whole wordings, are missed by about as much (1.7 to 1.9 points); taken away one by one, by almost nothing (0.2).
- **All models together moved much more:** the new questions are 17 points harder, and the same model gets about 2 points less on version 1.1 than on 1.0. The two scores are not on one scale, though the order of the models hardly changes.
- **One answer file was faulty.** We found it after the opening. With the right key the result is the same.

All numbers, checks and limits: [`notes/results_mmbench.md`](notes/results_mmbench.md).

The same measure on every revision we have opened (exploratory, apart from MMBench):

![Typical distance of one model from where its other result puts it, for the exchanged questions and the whole score](figures/single_models.png)

### Our own runs: nothing bought

A leaderboard shows what its maintainers happened to change. In our own runs we would ask every model both versions under both prompts, so the change of questions and the change of prompt can be told apart. Two real revisions: BIRD (questions to SQL) and three science subjects of AGIEval. The rules, with the rule for what is bought, were frozen on 27 December 2026, before the leaderboard was opened: [`notes/rules_own_frozen.md`](notes/rules_own_frozen.md).

```mermaid
flowchart LR
    P["<b>Pilot, done</b><br/>40 models, 1,600 answers<br/>prices, lengths, scoring"] --> F["<b>Rules frozen</b>, with the<br/>rule for what is bought"]
    F --> L["Leaderboard opened,<br/>free"]
    L -->|"identical questions moved<br/>by 2 points or more"| R["<b>Full run, needs a budget</b><br/>27 models, both benchmarks<br/>about 52 dollars"]
    L ==>|"they moved less:<br/>0.8 and 0.1 points"| N["<b>Nothing is bought</b>"]
    R --> S["Blind second reading<br/>of a sample"]
    S -->|"at most 1% wrong<br/>with each prompt"| G["Scores by prompt:<br/>T1, T2, T3"]
    S -->|"more"| X["Repair the reader,<br/>test on other answers"]
    X --> S
```

The pilot gave the two prompts different questions, so it says nothing about our question. It did find three things that would have spoiled the full run: a token limit that was too low, official answer readers whose verdict differs from a blind second reading on 21% of 1,067 AGIEval answers, and a reader of our own that failed its first two tests and is repaired. Details: [`log.md`](log.md), D-052 to R-091.

![Replies cut off at 8,192 tokens in the pilot, and how many of them ended with more room](figures/v6_pilot.png)

## The research in one picture

```mermaid
flowchart TD
    Q["A benchmark gets a new version.<br/>Old and new models never took the same test."] --> A{"Link through what?"}
    A -->|"Kept questions"| K["Did the kept questions change?"]
    A -->|"Models that take both"| R["Rerun 10 older models<br/>on 300 new questions"]
    K -->|"Very few"| K1["Usable, but still off by<br/>1 to 2 points"]
    K -->|"Most of them"| K2["Off by 9 to 15 points.<br/>Screens repair little<br/>or only part of it"]
    K -->|"Known which did not"| K3["Link through those only:<br/>typical error 0.2 to 4.6 points"]
    R --> R1["Group average off by 0.9 to 2.3 points<br/>on three MMLU sets, 3.5 and 5.2 on LiveBench"]
    K2 -.->|"often better"| R
```

How it is tested:

```mermaid
flowchart LR
    D["Development data<br/>134 models"] --> F["Rules frozen<br/>and pushed"]
    F --> C1["142 further chat models,<br/>most from known families<br/><b>recipe passed for groups</b>"]
    F --> C2["MMLU-Redux, a light revision<br/><b>prediction failed</b>"]
    F --> C4["LiveBench, outside MMLU<br/><b>both links missed the limit<br/>on one of two splits</b>"]
    F --> C3["42 hosted models, showing working<br/><b>shift confirmed; recipe passed<br/>for groups, failed on close pairs</b>"]
```

## Results so far

**1. When most kept questions changed in the same direction, a link through them is off by about that change.** Most questions reused in MMLU-Pro went from 4 to 10
options, which makes them 1.24 logits harder. Linking through them makes newer models look about 15 points worse than
they are. The same happens in 142 more models whose answers were not opened until the rules were fixed.

**2. Rerunning 10 older models on 300 questions worked for group averages on the MMLU sets.** The recipe and its limit of 2.5 points were
[frozen in public](notes/analysis_rules_v3.md) first, then tested on those 142 models. It passed for group averages: off by 1.2 points
between older and newer models and 2.3 between model families. Even simpler links through the same reruns did as well. It later missed its limit on LiveBench (result 8), and one shift was off by 5.7 points on GSM8K without working. Three more limits: most of the 142 belong to
families we had seen before, the error for a single model is 6 to 8 points, and it was not reliably better than unchanged questions at
ordering close pairs.

![Typical link error by method, development and unseen models](figures/v3_link_error.png)

**3. Kept questions work only while very few of them changed.** This comes from a resampling exercise on MMLU and is exploratory. The chart shows the *extra* error, on top of the 1 to 2 points that
a link through kept questions has anyway. It passes 0.10 logits when about one question in ten has changed.

![Link error by share of kept questions that changed](figures/v3_changed_share.png)

**4. A strict outlier screen can hurt.** With no question changed at all, repeatedly dropping questions beyond 1.645 robust standard
deviations puts the link off by about 6 points (0.56 logits) between model families. Milder screens do no harm, but none of the five we
tried rescues the link when 94% of the questions changed. Where a third of them were left alone (42 hosted models), the strict screen removed more than half of the error, and still left about 4 points.

![Error after a light revision and with no change](figures/v3_light_revision.png)

**5. The harder part is the added options, not the questions.** Counting only the original four options,
the changed questions look like the unchanged ones. Exploratory: this removes about 87% of the shift, in models scored by likelihood only.

![Accuracy on the same questions in three scorings](figures/anchor_shift_accuracy.png)

**6. Hosted models that show their working lose about as much.** 42 low-cost hosted models (none of them a frontier model) answered the same
questions with 4 and with 10 options. Accuracy fell from 75% to 61%, a shift of 1.22 logits (1.01 to 1.44), while unchanged
questions asked twice stayed at 65%. Measured the same way in every set, the added options cost 16 and 17 points in the two earlier sets and 15 here. Linking through all kept questions was off by about 9 to 10 points. Rerunning 10 models was off by 0.9 and
1.5 points, but **our prediction that it would also order close models better than unchanged questions failed**. Here the
unchanged questions came closer (0.2 and 0.7 points), though not beyond doubt: when models and questions are drawn again they win 71% of the time.

![Accuracy of 42 hosted models before and after options were added](figures/v3_modern_models.png)

**So which link should you use?** By our frozen rules the recipe is recommended for settings like the 142 chat models, for group averages only.
Comparing across our three MMLU sets is exploratory: the typical error was 0.9 to 2.3 points for rerunning 10 older models and 0.2 to 4.6 for
unchanged questions. Single draws can be worse. Unchanged questions did well where both versions were asked in exactly the same way.

**7. A question can stay the same while the test does not** (exploratory). In the two larger sets the old and new versions were run with
different examples and templates. The same models then lost 2.5 and 4.2 points on *identical* questions, and that explains most of the error of
a link through unchanged questions. With one set-up it nearly disappears.

![Link error through unchanged questions, split into two causes](figures/v3_why_unchanged.png)

**8. Kept questions only speak for questions of their own kind.** Our first real revision outside MMLU is LiveBench, which swapped two of
its tasks in November 2024 and kept the rest word for word. We expected kept questions to work here, and **by our frozen limit of 4 points they did not**:
off by 2.4 points between older and newer models but 5.0 between families. Rerunning 10 models missed the limit too (5.2 and 3.5). The kept tasks were code and
typos, the removed ones mostly word puzzles. For more questions of the *same* kind, the error is 1.4 and 1.6 (exploratory). Comparing the two scores directly would be off by more than 20.

![LiveBench link error, by what is predicted](figures/v3_livebench.png)

**How big must the bridge be?** From the development data:

![Error by number of rerun models and questions](figures/v3_bridge_size.png)

Another prediction failed: we expected a light revision (MMLU to MMLU-Redux) to link within 0.10 logits through its kept questions. It was
off by 0.19 between older and newer models, and most of that (0.13) appears even when nothing changes. All outcomes,
including the ones that went against us, are in [`log.md`](log.md).

## Latest: predict, then correct (exploratory)

Instead of asking every model everything, predict its answers, ask a few old questions, and correct. We tested this on six sets of data we already had (three benchmarks, three pools of models), with
[rules written first](notes/s0_rules.md), on data already analysed. **It did not pass our own gate**, so no new models were asked. Three later checks of our own and a critical review also went against
our conclusions. Full results: [`notes/results_s0.md`](notes/results_s0.md).

```mermaid
flowchart LR
    N["New models' results<br/>on the new version"] --> P["Predict their answers<br/>to the old version"]
    O["Old models' results<br/>on the old version"] --> P
    P --> S["Ask each new model<br/>a few old questions"]
    S --> A["Average of all new models<br/><b>passed</b>, but a plain, well-spread<br/>sample does about as well"]
    S --> M["Each single model<br/><b>failed</b>: error bars too narrow<br/>on 4 of 6 sets"]
    M -.-> R["Repair tuned on the same data:<br/>not a result"]
```

**The average.** A random sample of 300 old answers has a typical error of 1.2 to 2.2 points for the group average, as sampling theory predicts. All kept questions together were off by 3 to 16.

![Error of the average with 300 answers](figures/s0_average.png)

**Single models.** Once the common shift is known, a model's new-version score predicts its old-version score with a typical error of 2 to 8 points. A plain line through the scores does about as well as our method, and that line has been known since 2019 for image benchmarks. On two of six sets a model's own 5 to 15 answers do not improve on it. Exploratory.

![Error for single models, with and without the new version's results](figures/s0_worth.png)

## Use it on your own benchmark

```bash
Rscript R/link_versions.R old.csv new.csv 2
```

Two files with columns `model, question, correct`. Models in both files form the bridge. It prints old-version scores
for the new models, the likely error of the group average, roughly how many more models to rerun for the target (here 2 points),
and whether the kept questions changed, or that there are too few shared models to tell. Tested on multiple-choice data only; do not rely on its output for single models.

## Where things are

| | |
|---|---|
| Current plan (draft) | [`notes/research_plan_v5.md`](notes/research_plan_v5.md) |
| Earlier plan and frozen rules | [`notes/research_plan_v3.md`](notes/research_plan_v3.md), [`notes/analysis_rules_v3.md`](notes/analysis_rules_v3.md) |
| First two benchmark pairs | [`notes/results_v2.md`](notes/results_v2.md) |
| Function-calling leaderboard | [`notes/results_v6.md`](notes/results_v6.md), charts `Rscript R/figures_bfcl.R real`, `Rscript R/figures_b2.R` |
| Charts above | `Rscript R/figures_v3.R` |
| Predict, then correct | [`notes/results_s0.md`](notes/results_s0.md), method in [`notes/s0_method.md`](notes/s0_method.md) |
| Our own runs: models, prices, programs | [`results/own_models.csv`](results/own_models.csv), [`results/own_price_total.csv`](results/own_price_total.csv), [`python/own_prompts.py`](python/own_prompts.py), [`python/own_run.py`](python/own_run.py), [`python/own_full.py`](python/own_full.py), [`R/own_tests.R`](R/own_tests.R) |
| Question text | Never stored here; result tables hold IDs and counts only |

---

## Earlier work, August 2026

*The rest of this page describes the first phase. Its simulation results were corrected on 2026-12-25
(`log.md`, X-004).*

The pipeline has two stages:

1. **Fit audit.** Fit a Rasch (1PL) model per benchmark and compute infit and
   outfit mean-square statistics per item. Items whose response patterns are
   inconsistent with the model are unfit to serve as anchors.
2. **Linking.** Using fit-passing shared items, estimate the transformation
   `theta* = A·theta + B` by the Stocking–Lord and Haebara characteristic-curve
   methods.

Analysis conventions, definitions, and pre-registered decision criteria are in
[`notes/research_plan.md`](notes/research_plan.md). Exact versions and
checksums of every external input are in
[`notes/data_provenance.md`](notes/data_provenance.md).

---

## Repository layout

```
longitudinal-llm-eval/
├── R/                       Psychometric analysis (mirt, equateIRT)
│   ├── verify_equateirt.R      toolchain check against the equateIRT tutorial
│   ├── benchmark_timings.R     time a Rasch fit on one real benchmark
│   ├── sim_insurance.R         single-cell known-truth pipeline validation
│   ├── sim_grid.R              anchors × models × shift grid (3 run modes)
│   └── threshold_interpretation.R  threshold grid vs the sqrt(2/N) limit
├── python/                  Data preparation only (no psychometrics)
│   ├── prep_tinybenchmarks.py  lb.pickle -> six per-benchmark response CSVs
│   └── environment.yml         conda environment `psy`
├── csv/                     Response matrices (gitignored, regenerable)
├── data/                    Raw external downloads (gitignored)
├── results/                 Tables and summaries; small files committed
│   └── fits/                Cached fitted models (gitignored, regenerable)
├── figures/                 Figures; committed selectively
├── notes/                   Decisions, provenance, run logs, interpretations
├── renv.lock                R package pins
└── README.md
```

All psychometric modelling is done in R with `mirt` and `equateIRT`. Python is
used only for extracting and reshaping data. This split is deliberate: the
Python IRT libraries do not compute infit/outfit or characteristic-curve
equating.

---

## Setup

### R

R 4.5.1 for Apple Silicon. Either run the signed installer from
<https://cran.r-project.org/bin/macosx/big-sur-arm64/base/R-4.5.1-arm64.pkg>,
or use [rig](https://github.com/r-lib/rig) so
that the genuine CRAN `R.framework` arm64 build is used and CRAN binary
packages remain ABI-compatible:

```bash
brew install --cask rig
rig add release
rig default 4.5.1
R --version   # expect: aarch64-apple-darwin
```

Fortran is required for any source-build fallback. Install the official
`gfortran-14.2-universal.pkg` from
<https://cran.r-project.org/bin/macosx/tools/> (it installs to `/opt/gfortran`).
Homebrew's `gcc`/`gfortran` is ABI-incompatible with CRAN R and produces
`library not found for -lgfortran` errors.

Restore the exact package versions:

```bash
Rscript -e 'renv::restore()'
```

### Python

```bash
brew install --cask miniforge
conda env create -f python/environment.yml
conda activate psy
python -c "import platform; print(platform.machine())"   # expect: arm64
```

---

## Acquiring the data

### tinyBenchmarks (RQ1)

395 models × 28,659 items across six benchmarks. Roughly 86 MB.

```bash
git clone https://github.com/felipemaiapolo/tinyBenchmarks.git data/tinyBenchmarks
conda activate psy
python python/prep_tinybenchmarks.py
```

This writes six response matrices to `csv/` and validates every shape against
its expected value, failing loudly on any mismatch. Expected output:

| Benchmark | Shape (models × items) |
|---|---|
| arc | 395 × 1172 |
| hellaswag | 395 × 10042 |
| winogrande | 395 × 1267 |
| gsm8k | 395 × 1319 |
| truthfulqa | 395 × 817 |
| mmlu | 395 × 14042 |

TruthfulQA correctness is not natively binary and is thresholded at ≥ 0.5; the
script verifies that all other benchmarks are already 0/1 so the same threshold
is a no-op for them.

### Fantastic Bugs (RQ2)

**Do not use a bare `snapshot_download`.** The dataset includes a ~40 GB
`raw/long.pkl` that is only needed for their LLM-judge pipeline. Acquisition
must restrict to `data/*.parquet`, `raw/*_results*.pkl`, and
`raw/model_info.csv` (~385 MB). See `notes/data_provenance.md` for the pinned
revisions.

---

## Running the analyses

Scripts are ordered by dependency. Every script writes its outputs to disk and
prints a `PASS:` line on success; nothing exists only in the console.

```bash
# 0. Verify the toolchain reproduces a known equating result.
#    Must return A = 1.21061, B = -0.14242.
Rscript R/verify_equateirt.R

# 1. Validate the full two-stage pipeline against known ground truth.
Rscript R/sim_insurance.R

# 2. Simulation grid. Always run the smoke mode first.
Rscript R/sim_grid.R smoke        # 108 replications, seconds
Rscript R/sim_grid.R full         # 7,200 replications, ~3 min at 8 workers
Rscript R/sim_grid.R threshold    # 3,200 replications at 600-1600 models
Rscript R/threshold_interpretation.R

# 3. Time a Rasch fit on a real benchmark and cache the model.
Rscript R/benchmark_timings.R arc
```

Long runs should be wrapped so that the machine stays awake and the full
console output is captured:

```bash
set -o pipefail
caffeinate -i Rscript R/sim_grid.R full 2>&1 | tee notes/sim_grid_full.log
```

---

## Reproducibility

- **Package versions** are pinned in `renv.lock`; run `renv::snapshot()` after
  any installation and commit the lockfile.
- **Input versions** are pinned by commit SHA, dataset revision, and file
  checksum in `notes/data_provenance.md`. Package pins alone are insufficient,
  because upstream datasets change.
- **Seeds** are set in every stochastic script. Parallel loops use
  `future.seed = TRUE`. In simulations, item-parameter seeds are separated from
  response seeds so that response data can be regenerated without disturbing
  the item design.
- **Cached fits** carry sidecar metadata (matrix dimensions, checksums of the
  input and retained item names, package versions, estimation settings). A
  cache is reused only when every field matches; otherwise the model is refit.
  File existence alone is never treated as evidence of validity.
- **Large artifacts are not committed.** Response matrices, fitted models, and
  raw downloads are regenerable from the pinned inputs and the scripts above.
  Summary tables and figures are committed.

---

## Verified checkpoints

| Check | Expected | Observed |
|---|---|---|
| equateIRT tutorial, mean-mean test1→test2 | A = 1.21061, B = −0.14242 | A = 1.210612, B = −0.1424233 |
| Simulated single-cell recovery (shift 0.5) | B ≈ −0.5 within 2 SE | Stocking–Lord B = −0.538 (SE 0.082) |
| Stocking–Lord vs Haebara agreement | close | Δ = 0.0004 logits |
| Simulation grid | no failed replications | 7,200 replications, 0 failures |
| tinyBenchmarks extraction | 28,659 items total | all six shapes matched |

**Precision finding.** RMSE of the equating constant B tracks `sqrt(2/N)`, the
sampling limit for the difference between two independently drawn ability
distributions, plus a penalty that shrinks with more anchors: about 45, 29, 17
and 7 percent at 5, 10, 20 and 40 anchors. Against the gap between the specific
models being compared, error has no such floor and keeps falling as anchors are
added. This corrects an earlier statement that more than 20 anchors buys nothing.
See `notes/threshold_interpretation.md` and `results/anchor_count_targets.csv`.

---

## Licensing of inputs

| Source | License | Note |
|---|---|---|
| tinyBenchmarks | MIT | |
| Fantastic Bugs | MIT | |
| EvalPlus | Apache-2.0 (HumanEval+ data MIT) | |
| MMLU-Redux 2.0 | CC BY 4.0 | |
| metabench | **CC BY-NC-SA 4.0** | Non-commercial, share-alike; fine for academic use, restricted for redistribution |
