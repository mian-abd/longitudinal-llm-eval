# Same question, same difficulty? What unchanged questions can carry between two versions of a benchmark

*Design v6, draft 6, 2026-12-26. Nothing here is frozen. Plan: [`research_plan_v5.md`](research_plan_v5.md). Two reviewers rejected draft 1, asked for changes to draft 2, and signed drafts 3 to 5 on conditions, all of which are written in here. Section 11 lists the objections and what we did.*

## 1. Question

Fixed in the plan:

> When a benchmark is revised, what changes in the scores: for all models together, question by question, and model by model? And what does each change allow a link between old and new scores to do?

## 2. The claim we test

> Comparing two versions file by file shows which questions are identical. **Under the same set-up**, those questions predict the rest of the old test, the questions that were changed or removed, to within 2 points of what rerunning ten old models would give, at no cost. **When the set-up changes, identical questions move too.** The link inherits that movement, and the files of questions cannot show it.

*Set-up* means everything besides the question: prompt, examples, tools, harness, how the reply is read, grader, number of tries.

The practical rule, if the claim holds: *same set-up, use the identical questions, free; new set-up, first check how far they moved, or rerun old models.*

It can fail in both directions, and each failure is useful:
- identical questions may not speak for the rest even under one set-up (on LiveBench the rest is missed by almost 6 points, but ten reruns miss it by almost 5);
- identical questions may stay put when the set-up changes. Then the free link is safe everywhere.

What our own data say (exploratory; typical error of a group average in points, 200 divisions of the models by family; `results/rev_links.csv`):

| Set | Set-up | Identical share of the old version | All kept | Best of four screens | **Identical questions** | **10 old models rerun** | On the rest: **identical** | On the rest: **10 rerun** |
|---|---|---|---|---|---|---|---|---|
| MMLU to MMLU-Pro, 134 open models | changed | 3% | 15.4 | 15.4 | 2.2 | 0.9 | 2.2 | 0.9 |
| The same, 142 chat models | changed | 3% | 16.7 | 14.4 | 3.7 | 1.4 | 3.7 | 1.4 |
| The same without two collapsed runs | changed | 3% | 16.3 | 13.8 | 3.4 | 0.9 | 3.4 | 0.9 |
| 4 to 10 options, 42 hosted models | same | 34% | 9.5 | 4.3 | 0.8 | 0.9 | 1.1 | 1.2 |
| LiveBench, November 2024, 38 models | same | 74% | 1.4 | 1.8 | 1.4 | 0.7 | 5.8 | 4.8 |
| SWE-bench to Verified, 19 systems | same | 22% | 0.6 | 0.6 | 0.6 | 0.6 | 0.7 | 0.7 |
| MMLU to MMLU-Redux, 134 open models | same | 93% | 0.7 | 0.2 | 0.1 | 0.1 | 0.4 | 0.7 |

*The rest* is the part of the old version without an identical question in the new one. On the whole score a high identical share makes the free link right by overlap (Redux), so the test uses the rest.

The first four rows are **one kind of change on one benchmark**. The last three have copied or rescored answers. That is why new data are needed.

## 3. The record of changes

A label for each **question**, from comparing the two public files by program:

| Label | Meaning |
|---|---|
| identical | Text, options, key, files **and any shared material the question uses** (tool descriptions, databases, examples and system text shipped with the benchmark) are the same |
| prompt | Wording, options, numbers, language or input files differ |
| key | Only the accepted answer differs |
| scoring | Its own tests or grading rule differ |
| removed / added | In one version only |

- *Same* means equal after removing differences in white space. Where there are no shared IDs, questions are matched one to one on their text, exact matches first, then similarity above a limit; we report the result for two limits.
- For the whole revision: set-up **same** or **changed**; answers **rerun**, **rescored** (same answers, new grading) or **copied**.
- φ is the share of kept questions touched. It is computed before a set is listed as eligible.
- **Audit of the logs.** For every revision found we compare what the release notes say with what the files show: number of questions changed, removed, added, and changes the notes leave out.

## 4. What is measured

In points, and in logits of (right + ½)/(wrong + ½) beside them.

- **M1. Parts of the shift.** old − new = (change of kept questions) + w_R (removed − kept) − w_A (added − kept). An identity, not a finding. Per label.
- **M2. Unevenness of questions.** σ_d²: covariance over questions between models of different families.
- **M3. Spread of models.** τ²: covariance of a model's distance from the line across two halves of the questions, slope by instrument, G − 2, divided within subject, with its sign. For the whole score and for identical and touched questions apart, beside the plain distance.
- **M0. Nothing changed.** *Swap test*: each kept pair exchanges its two forms with probability one half, the same for all models; removed and added questions are pooled and dealt again. For σ_d the swap is drawn for each family and question. If questions were only removed or only added, which ones is drawn at random.
- **Models enter** if they are at least 2 points above chance on the old version. In the function-calling set, where some entries are answered by doing nothing, they must be right on at least 2% of the entries that need a call. **The new score never leaves a model out**, because a collapse is part of the change. Broken runs are found by incomplete files and by failed calls (more than 5%), not by score. Two chat models collapsed on MMLU-Pro; results are shown with and without them.

M1 to M3 are description, with intervals, without pass or fail.

## 5. The links compared

Models are divided by family: "old" models are used on the old version only, "new" ones on the new version only. We predict the old-version average of the new models and compare with the truth.

| Link | Uses |
|---|---|
| L0 | The new score read as an old one |
| L1 | All kept questions |
| L2 | Kept questions after a screen: 2.7 robust SD once; 1.645 repeated; outer 20% cut on each side; the mode of the differences |
| **L3** | **Identical questions** |
| **L4** | **A line through 10 old models rerun on the new version**, drawn at random with as many families as possible; 20 draws per division, squared errors averaged over draws and divisions. 5, 20 and all old models are shown beside it without a verdict |

- **A plain line, no scale model.** On the old models we fit old score against score on the anchor questions (logit scale) and apply it to the new models' score on the same anchors. With nothing changed this is off by 0.0 to 1.1 points (1.4 on LiveBench, where tasks were exchanged). The Rasch link we used before is off by 0.2 to 2.7 points with nothing changed, and by up to 19 when the new models are stronger. It is shown as a check only.
- **Matched control:** L3 with the old form asked again of the new models, where such runs exist; otherwise the same answers.
- **Two targets.** The *whole* old score, and the *rest*: the average of the old questions that have no identical question in the new version. For the rest, L3 is a line from the identical questions. L4 is drawn twice: from the whole new score, and from the new questions without an identical old one, if there are at least 100. T1 uses the smaller of the two errors, so the paid way is given its best form. L3 uses all old models, L4 only ten.
- **Same kinds of question.** Both links use only the kinds of question (in the function-calling set: a call is wanted, no call is wanted) that make up at least 5% of what is predicted. The plain mean over all questions is shown beside, without a verdict.
- **Error:** root mean square over 200 fixed divisions by family, or all balanced ones if there are fewer. The same with the weaker half as old and the stronger half as new is shown, signed, next to its control, without a verdict.

## 6. Data

**6a. Opened already.** Used to choose limits; exploratory: MMLU to MMLU-Pro (134 open, 142 chat), 4 to 10 options (42 hosted), MMLU to Redux (134), GSM8K to GSM-Symbolic (37, 45), LiveBench (38), LiveCodeBench v5 to v6 (28), SWE-bench to Verified and Lite (24, of which 19 enter).

**6b. Checks of the program.** CIFAR-10 to 10.1 (slope 1.62 for our 30 of the 34 classifiers; published 1.7).

**6c. Free, not opened.** Nobody working on this study has seen their scores. Programs that prepare them print counts only.

*Berkeley Function-Calling Leaderboard (BFCL).* The maintainers publish every model's answer and verdict for each dated update, and the code version behind it. Three updates were full reruns. We use the **single-turn part**, 3,600 entries: 12 categories graded by comparing the call with accepted answers or by checking that no call was made. Left out by their files alone: the multi-turn part (its simulated tools and grader changed each time); the 310 entries graded by running code or outside services (identical in both cases; a variant with them is shown, without a verdict); and *live relevance* (rebuilt in B2 only, left out of both to keep one set).

| Case | From, to | What the maintainers changed | Record (files only) | Models that enter | Tests |
|---|---|---|---|---|---|
| **B1** | 4 October to 21 October 2024 | A round of corrections to questions and accepted answers. The prompt around the question stayed the same | 2,776 identical, 794 prompt, 30 key. Among entries that want a call: 1,662 identical, 823 in the rest | 37 of 55; 8 families, 5.5 effective | **T1** |
| **B2** | 21 October to 6 December 2024 | More corrections, and a paragraph of 63 words added to the shared prompt, where one more sentence was reworded | 3,318 identical, 253 prompt, 29 key, 23 added | 38 met the new prompt (11 families, 7.1 effective); 20 did not (6 families, 5.0 effective) | **T2, T3** on the 38; the 20 are a control |

- **Code versions.** Question files as of `c834e57` (unchanged in `f09f7a2`, the first version that can run all models of 4 October), `1fe2cde` and `d7e52e5`.
- **Set-up per model, without looking at scores.** The store gives the length of each prompt. On identical questions it is unchanged in B1 for 35 of 39 models with known length. In B2 it grew by 67 to 89 tokens for all 20 prompting models with known length and by 0 for the 17 that use native function calling (one more is mixed). For models without lengths the code decides: does its handler use the shared prompt?
- **Rule.** *Same set-up*: length unchanged on at least 95% of identical questions, or, if unknown, no change in the model's handler to what the model reads. *Changed*: length changed on at least 95%, or, if unknown, the handler uses the shared prompt. Others are left out. *Same set-up* also requires that **the way replies are read did not change**, by the handler's code and the release notes. The list of models is frozen with the rules.
- **How replies are read.** Between the two runs of B1 the shared reader began to strip backticks. A model is left out of B1 if the two versions clean more than 1% of its replies differently: five models, one of them with a quarter of its replies. In B2 a library upgrade changed how the function calls of five Gemini models arrive (whole numbers as `5.0`, then as `5`), which the grader treats differently; they are in neither group.
- **Same grader.** When a model gives the same reply to an identical question, the verdict must agree in at least 99% of cases, **for each model**; the program prints only the names that fail (one in each case, left out).
- **Really rerun.** The same reply comes back on 45% to 96% of identical questions in B1 (median model 76%) and on 32% to 83% in B2 (median 58%). A model is left out if more than 98% of its replies are the same, if its files are incomplete, or if more than 5% of its calls failed.
- **Kinds of question.** In B1, 40% of the identical questions want no call, against 1 of 824 in the rest. By the rule of section 5, T1 therefore uses the entries that want a call. B2 keeps all entries, since the shares are close (29% and 31%), and shows T2 for the two kinds apart: the new paragraph tells models to keep calling, so opposite movements could cancel.
- **Blocks of questions.** The 794 changed prompts come from 56 edits. Entries that met the same edited tool stay in one block (the tool most entries share), and so do the 142 Java and JavaScript entries, which met one rewording.
- **What T3 asks in B2.** The old score is 92% identical questions, so L3 can hardly fail through what the questions measure. T3 asks there only whether the movement is common enough to the models for ten reruns to repair it.
- **For the audit.** The new paragraph came with a change whose note speaks only of the multi-turn metric (#733), the rewording is noted as minor grammar (#747). Neither the question files nor the release notes tell a reader that the prompt of every single-turn question changed.
- 21 October is the end of B1 and the start of B2, so the two cases are not independent. The update of 13 November is skipped: 95% of its single-turn answers were copied from October.
- The maintainers' leaderboard shows totals. We have not looked at them; one reviewer knows some levels from before (register).

*Others, description only.*

| Revision | Models | Record (files only) | Shown |
|---|---|---|---|
| BFCL, June to August 2025 (version 3 to 4) | 60 | Single-turn questions almost all identical, full rerun | How far identical questions move when nothing was announced |
| BFCL, August to October 2024 | 35 | Prompt moved from the user to the system message for prompting models | Change of identical questions; 25 prompting models are too few for T2 |
| MMBench 1.0 to 1.1, English and Chinese | 220 | 2,948 and 3,217 questions, 2,509 identical, 439 removed, 708 added; pictures still to be compared. One case, one set of blocks for both languages, rotated copies kept together | Error of L3 and L4 on the removed questions; replies on kept questions are partly copied |
| METR time horizon 1.0 to 1.1 | 16 | 155 tasks kept, 40 with a new definition, 115 identical; harness changed for all | M1 |
| tau-bench to tau2-bench | about 30 | No task text survived (0 of 164) | M1, M3 |

**6d. Real revisions we run ourselves** (paid, not approved). We found no published results per question on both versions. Totals of 16 models on the new BIRD dev set are public on its card; who has seen them is in the register.

| Candidate | Record (files only) | |
|---|---|---|
| BIRD dev (questions to SQL), original to November 2025 | 1,534 kept, 564 touched, 970 identical | Same maintainers, announced as replacement |
| AGIEval 1.0 to 1.1, three Gaokao sciences | 543 kept, 223 touched, 320 identical, 65 added, 74 removed | Same maintainers, announced. Version 1.0 is the file at a commit named before the run; counts will be redone after that |
| MBPP to sanitized MBPP | 427 kept, 279 touched, 148 identical, 547 removed | Released together. Its three example tasks are part of the set-up and keep their old text in every arm |
| Others from the search (6e) | | |

Each model takes these arms:

| Arm | Questions | Set-up |
|---|---|---|
| A | Old version | Old official set-up |
| A again | Old version | The same, second run: noise |
| B | New version | New official set-up. If the maintainers never changed it, the OpenCompass configuration for chat models, pinned to a commit before any run |
| B again | Identical questions | As B, second run |
| B, old form | Old form of the touched questions, and the removed ones | As B |

| | Old set-up | New set-up |
|---|---|---|
| BIRD | `bird-bench/mini_dev`, `llm/src/prompt.py` | `birdsql/bird_mini_dev`, `baseline_inference/prompt_template.txt` (*official change*) |
| AGIEval | `ruixiangcui/AGIEval`, `src/dataset_loader.py`, zero-shot | OpenCompass `agieval_gen_5c79b4.py` (*harness swap*) |
| MBPP | `google-research/mbpp`, README | OpenCompass `sanitized_mbpp_mdblock_gen_a447ff.py` (*harness swap*) |

Arms differ only in the wording of the prompt and in how the answer is read. Token limit, temperature and tries are equal, the limit is high enough for reasoning, and old stop strings are dropped. Failed readings are counted per arm. Reasoning and other models are marked beforehand and shown apart. Verdicts are listed apart as *official change* or *harness swap*.

*Same set-up* compares both versions under B. *Changed set-up* compares A with B. So the change of questions and the change of set-up are crossed within one benchmark, for the same models.

**Models:** at least 12 families, at most 4 models each, about 40 in all, aiming at 10 effective families. (Our 42 hosted models had 5.4; families limit the precision, not questions.)

**6e. How revisions are found.** A registered search in three frames: arXiv; Hugging Face data sets and their change histories; GitHub change logs, harnesses, leaderboards and stores of results. A pair enters if (1) the new version is a named successor or correction meant to replace the old one; (2) both files are public without a gate and questions can be matched, or are stated to be all new; (3) for 6c at least 15 models have public results per question on both; for 6d it is text only and scored by a program; (4) it was public before the date of the search. Every pair is listed with φ and the reason for leaving it out.

## 7. Tests

One verdict per revision. Every eligible revision is listed, undecided ones included.

| | Statement | Number | Holds | Fails |
|---|---|---|---|---|
| **T1** | Same set-up: identical questions predict the rest of the old test as well as ten reruns | error(L3) − error(L4), on the rest | Upper 95% bound below 2 points | Lower 95% bound above 2 points |
| **T2** (check) | Changed set-up: identical questions move | Mean change of identical questions. In 6d: mean of the two A runs minus the mean of the two B runs | At least 2 points in size, and the 90% interval excludes 0 | The 90% interval lies inside ±2 points |
| **T3** | Changed set-up: ten reruns beat identical questions | error(L3) − error(L4), on the whole old score | At least 1 point, and lower 95% bound above 0 | Upper 95% bound below 1 point |

- Neither: undecided.
- T2 is a check, not a finding: that prompts move scores is known. **T3 is the verdict on changed set-ups.** With a changed set-up L3's error is this movement plus how well identical questions speak for the rest. Open is whether models move alike enough for ten reruns to repair it. So we show with T2 the spread between models around the common movement, question noise removed, and the share of models moving the same way.
- Printed beside every T1 verdict: error(L3) on the rest, the whole score, the identical share, and how far the identical questions moved. If they moved by 2 points or more, the label *same set-up* is in doubt and the verdict carries that note. In B1 the rest is a third of the entries that want a call, so 2 points on the rest are worth about 0.7 on the score over them.
- T2 and T3 use the models that met the new set-up, as they are: the link inherits all movement, whatever its cause. *Exposed minus control* is shown with its 90% interval. Only if that interval excludes 0, with the same sign, do we write that the *prompt* moved the questions. Otherwise we write that they moved between the two dates.
- B1 and B2 share models and the 21 October answers. They are two readings of one series, never counted as two confirmations and never averaged.
- No correction for several tests: each verdict answers its own question. "Both halves of the claim hold" needs T1 **and** T3. No sentence of the form "at least one test held".
- **What to expect** (power, from shapes built on opened answers). T1 on B1 can hold if the corrected questions are like the identical ones (power near 1), and will probably stay undecided if they test another skill; a clear failure needs a true difference of about 4 points. The corrected entries are mostly calls that choose among several tools (547 of 823, against 490 of 1,662 identical ones), and 142 are in Java or JavaScript (8 of the identical ones), so this is not an easy case. On B2, T2 finds a movement of 3 points with a power of about 0.8 to 1; T3 needs about 4 points for 0.75, so a movement of 2 to 3 points will probably leave T3 undecided.
- **Eligible.** At least 100 identical questions, at least 30 models, answers rerun; T1 also at least 100 questions in the rest. Otherwise description.
- **Standard errors:** a jackknife over families plus a jackknife over 20 blocks of questions (copies of one question, and entries with the same edit, stay in one block), t with effective families − 1. The 200 divisions are not independent and are never used as a standard error.
- The limits, 1 and 2 points, are chosen for what matters to a reader of a leaderboard, not tuned on 6a. On 6a the rules give: hosted T1 holds (−0.1; −1.1 to 0.9); chat models T2 holds (4.2; 2.0 to 6.3) and T3 holds (2.3; 0.6 to 3.9), and without the two collapsed runs 3.8 (1.8 to 5.8) and 2.4 (0.8 to 4.0); open models both undecided (2.5; −0.2 to 5.1 and 1.2; −0.1 to 2.5).
- The three statements are tested on the same models within a revision, so they are not independent evidence.

**Exact steps**, so that another program can be written from this text.

1. *Score logit* of a model on n questions with share right s: log((s n + ½)/((1 − s) n + ½)). Averages and errors are in points of share right, never in logits.
2. *Division*: every family goes to the old or the new side with probability one half; divisions with 40% to 60% of the models on the old side are kept, repeated ones dropped, 200 used (all, if there are fewer). The same divisions serve all links.
3. *Link*: least-squares line, on the old side, of the logit of the target score on the logit of the score with which the link reads models. L3 reads the old side on the old form of the identical questions and the new side on their new form. L4 reads rerun old models and the new side on the new version: all of it, or only the questions without an identical old one. If an old question has several new copies, the copies are averaged first.
4. *Error of a division*: mean over the new side of the predicted share right minus the mean of the true one. For L4: 10 old models, at first one from each family at random, then a second one from each, and so on; 20 draws, squared errors averaged.
5. *error(link)*: root mean square over divisions. For T1, error(L4) is the smaller of its two forms, chosen anew in each jackknife step.
6. *Jackknife over families*: each family is taken out of all divisions in turn; the divisions, and the random order of the other models, stay the same; divisions with fewer than 5 old or 3 new models left are skipped. *Jackknife over questions*: the blocks (section 6c) are dealt at random into 20 groups of about equal numbers of blocks; each group is taken out of both versions in turn. Each gives √((n − 1)/n · Σ(x − mean x)²); the two are added as squares.
7. *Interval*: estimate ± t(0.95; effective families − 1) × standard error. Effective families: (number of models)² / Σ(models per family)².
8. *Order*: first the rule for who enters, then the rule for kinds of question, then the divisions.

**Description only:** screens against the record (theory already says that screens fail once most kept questions are touched; we show by how much), M1 to M3, the audit of the logs, controlled forms such as translations.

**Main figure.** For each revision: error of L3 and of L4, same and changed set-up, beside the control.

## 8. Checks before anything is believed

1. Known numbers are reproduced: the CIFAR-10.1 line, leaderboard totals of each new set.
2. The swap test gives no shift and no spread at the stated rate.
3. A second program, written from this text by someone who has not seen the first, agrees.
4. A register says, row by row, who knew what before opening. Rows with known results count as replication.
5. No made-up data as evidence. Assembled mixtures of real answers are illustration only and stay out of the main figure.

## 9. The paid run (needs a named amount and the owner's yes)

About 10,300 answers per model for BIRD, AGIEval and MBPP; 40 models: about 410,000 answers. At 0.0003 to 0.001 dollars per answer: about 125 to 410 dollars. BIRD prompts carry a database schema and may cost more. A priced pilot of a few models on 50 questions per arm comes first. Its answers are used only for prices and for checking the scoring, never to look at the change of identical questions.

## 10. Known already, not our claim

- An anchor question should keep its text and place (textbooks on test linking).
- A shift shared by all anchors cannot be found from the anchors; screens assume that most questions did not move (Bechger and Maris 2015; Strobl et al. 2021; Halpin 2024).
- Prompts and harnesses change scores, question by question: arXiv 2608.21382 varies 26 harness settings on 12 open models with models and questions fixed; arXiv 2603.13285 splits question difficulty from sensitivity to the prompt. Neither separates a shift common to all models from movement of single models, and neither deals with versions or anchors. We found no study of how much of this movement is common to all models on identical questions, and what it does to a link between versions.
- Scores on rebuilt test sets lie on a line, and the kind of shift decides whether they do (Recht et al. 2019; Miller et al. 2021; Liu et al. 2023, to be read in full before citing).
- A 2026 position paper proposes one linked series when shifts are uniform and ranks stable, without data.

## 11. Objections and answers

| Objection | From | Answer |
|---|---|---|
| "No screen repairs it" is true by definition | Both, draft 1 | Accepted; description |
| Kinds of revisions cannot be assigned and go with pools | Field, draft 1 | Accepted; labels per question, comparisons within a benchmark |
| Most held-out rows are not blind | Both, draft 1 | Accepted; new runs |
| No test over so few revisions | Both, draft 1 | Accepted; verdict per revision |
| Wrong control, bootstrap, model rule, METR's horizon | Both, draft 1 | Accepted |
| Drop the repeated screen | Statistics, draft 1 | Not accepted; reviewer agreed. The mode was added |
| "One harness for all" makes "identical questions stay put" true by construction | Both, draft 2 | Accepted; arms A and B |
| "Identical questions beat altered ones" is a textbook rule | Field, draft 2 | Accepted; the rival is now ten reruns |
| tau-bench has no identical question | Field, draft 2 | Accepted; description |
| Four of our six candidates fail our own rule | Field, draft 2 | Accepted; replaced |
| The test of spread by label cannot be decided | Both, draft 2 | Accepted; description |
| The minimum over screens, margins, standard errors, equivalence test | Statistics, draft 2 | Accepted as proposed |
| The record must cover shared material | Field, draft 2 | Accepted |
| The Rasch link fails with nothing changed | Ours | Plain line instead |
| Copied answers | Statistics, draft 1 and 3 | Out of all three tests |
| T1 passes by overlap: the old score already contains the identical questions | Field, draft 3 | Accepted; T1 is judged on the rest, limit 2 points |
| T2 is known | Field, draft 3 | Accepted; a check, T3 is the verdict |
| On the rest, reruns read through the whole new score share the blind spot of the identical questions, so T1 could not fail | Statistics, draft 4 | Accepted; L4 may also use the new questions alone, and the better one counts |
| T3 could not fail | Statistics, draft 4 | Accepted; limit of 1 point |
| The reader of replies changed inside B1, hidden by a pooled check | Field, draft 5 | Accepted; checked per model, six models out |
| Four xLAM models met the new prompt; five Gemini models had their calls read anew | Field, draft 5 | Accepted; the first moved to the exposed group, the second left out |
| Identical questions that want no call say little about calls | Field, draft 5 | Accepted; same kinds of question for both links |
| Few edits lie behind many changed entries | Field, draft 5 | Accepted; one block per edit |
| Leaving models out by their new score selects on the outcome | Statistics, draft 4 | Accepted; old version only |
| Second run of B missing; official change and harness swap mixed; ten reruns not defined exactly | Statistics, draft 3 | Accepted |
| Second harness could be picked to please | Both, draft 3 | Accepted; named in 6d |

## 12. Known weak points

- "Identical" in the file is not "unseen": newer models may know the old version from training.
- Hosted models change behind the same name. In 6d all arms of one model are run within a few days, in mixed order. In BFCL the runs are 17 days and 6 weeks apart; the control models in B2 show how much that alone moves. They are mostly function-calling versions of the same models, so they answer in another way than the exposed ones.
- MBPP alone is weak (power 0.69 with no true difference; BIRD 0.95, AGIEval 0.85).
- Two benchmarks in 6d are in Chinese or SQL; scoring must be checked by hand on a sample.
- Ten reruns also cost money: 10 × the size of the new version. The comparison is free against paid, and the price is shown.
