# Same question, same difficulty? What unchanged questions can carry between two versions of a benchmark

*Design v6, draft 8, 2026-12-27. The rules for section 6c are frozen in [`rules_v6_frozen.md`](rules_v6_frozen.md), from draft 7; since then only the part on our own runs has changed (6d, 9, one bullet and steps 6 and 7 of section 7). Its rules are frozen in [`rules_own_frozen.md`](rules_own_frozen.md). Plan: [`research_plan_v5.md`](research_plan_v5.md). Two reviewers rejected draft 1, asked for changes to draft 2, and signed drafts 3 to 7 on conditions, all of which are written in here. Section 11 lists the objections and what we did.*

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
- **Files do not show everything.** A program can add to a question what its file does not contain. So we also compare the code that builds the prompt and, where they are published, the prompt lengths. In August 2025 this found 150 questions of one leaderboard that are identical in the files and were asked differently (section 6c, *the hint*).
- For the whole revision: set-up **same** or **changed**; answers **rerun**, **rescored** (same answers, new grading) or **copied**.
- φ is the share of kept questions touched. It is computed before a set is listed as eligible.
- **Audit of the logs.** For every revision found we compare what the release notes say with what the files show: number of questions changed, removed, added, and changes the notes leave out.

## 4. What is measured

In points, and in logits of (right + ½)/(wrong + ½) beside them.

- **M1. Parts of the shift.** old − new = (change of kept questions) + w_R (removed − kept) − w_A (added − kept). An identity, not a finding. Per label.
- **M2. Unevenness of questions.** σ_d²: covariance over questions between models of different families.
- **M3. Spread of models.** τ²: covariance of a model's distance from the line across two halves of the questions, slope by instrument, G − 2, divided within subject, with its sign. For the whole score and for identical and touched questions apart, beside the plain distance.
- **M0. Nothing changed.** *Swap test*: each kept pair exchanges its two forms with probability one half, the same for all models; removed and added questions are pooled and dealt again. For σ_d the swap is drawn for each family and question. If questions were only removed or only added, which ones is drawn at random.
- **Models enter** if they are at least 2 points above chance on the old version. In the function-calling set, where some entries are answered by doing nothing, the rule is instead that they must be right on at least 2% of the entries that need a call. **The new score never leaves a model out**, because a collapse is part of the change. Broken runs are found by incomplete files and by failed calls (more than 5%), not by score. Two chat models collapsed on MMLU-Pro; results are shown with and without them.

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
- **Two targets.** The *whole* old score, and the *rest*: the average of the old questions that have no identical question in the new version. For the rest, L3 is a line from the identical questions. L4 is drawn twice: from the whole new score, and from the new questions without an identical old one, if there are at least 100 (90 when a block is left out; in our own runs 90 in every step). T1 uses the smaller of the two errors, so the paid way is given its best form. L3 uses all old models, L4 only ten.
- **Same kinds of question.** Both links use only the kinds of question (in the function-calling set: a call is wanted, no call is wanted) that make up at least 5% of what is predicted. The plain mean over all questions is shown beside, without a verdict.
- **Error:** root mean square over 200 fixed divisions by family (2,000 in our own runs), or all balanced ones if there are fewer. The same with the weaker half as old and the stronger half as new is shown, signed, next to its control, without a verdict.

## 6. Data

**6a. Opened already.** Used to choose limits; exploratory: MMLU to MMLU-Pro (134 open, 142 chat), 4 to 10 options (42 hosted), MMLU to Redux (134), GSM8K to GSM-Symbolic (37, 45), LiveBench (38), LiveCodeBench v5 to v6 (28), SWE-bench to Verified and Lite (24, of which 19 enter).

**6b. Checks of the program.** CIFAR-10 to 10.1 (slope 1.62 for our 30 of the 34 classifiers; published 1.7).

**6c. Free, not opened.** Nobody working on this study has opened the scores in these files; who knows leaderboard levels from before is in the register. Programs that prepare them print counts only.

*Berkeley Function-Calling Leaderboard (BFCL).* The maintainers publish every model's answer and verdict for each dated update, and the code version behind it. The updates we use are reruns; models with copied answers are left out. We use the **single-turn part**, about 3,600 entries: 12 categories graded by comparing the call with accepted answers or by checking that no call was made. Left out by their files alone: the multi-turn part (its simulated tools and grader changed each time); the 310 entries graded by running code or outside services (identical in B1; a variant with them is shown, without a verdict); *live relevance* (rebuilt in B2); and the parts that version 4 added.

**Five cases with a verdict:**

| Case | From, to | What the maintainers changed | Record (files and code) | Models that enter | Tests |
|---|---|---|---|---|---|
| **B1** | 4 to 21 October 2024 | A round of corrections to questions and accepted answers. The prompt around the question stayed the same | 2,776 identical, 794 prompt, 30 key. Among entries that want a call: 1,662 identical, 823 in the rest | 37 of 55; 8 families, 5.5 effective | **T1** |
| **B3** | 6 to 29 December 2024 | Another round of corrections. The prompt stayed the same | 3,330 identical, 260 prompt, 33 key (26 of these only write 5 as 5.0) | 63 of 70; 12 families, 7.2 effective | **T1** |
| **B0** | 25 July to 11 August 2024, version 1 | Several things at once: sampling temperature 0.7 to 0.001 for most models, and other words in the prompt for Python entries | 1,317 identical, 47 scoring (JavaScript: the program that reads their values was rewritten), 23 key, 3 prompt | 34 (12 families, 6.9 effective). Only 4 kept their set-up, too few for a control | **T2, T3** |
| **B2** | 21 October to 6 December 2024 | More corrections, and a paragraph of 63 words added to the shared prompt, where one more sentence was reworded | 3,318 identical, 253 prompt, 29 key, 23 added | 38 met the new prompt (11 families, 7.1 effective); 20 did not (6 families, 5.0 effective) | **T2, T3** on the 38; the 20 are a control |
| **B4** | 14 June to 26 August 2025, version 3 to 4 | Almost no question. The shared prompt now prints the tool descriptions as indented JSON, OpenAI models moved to another interface, and *the hint* | 3,470 identical, 151 prompt (150 of them the hint), 1 key, 2 added | 31 met a changed set-up (9 families, 3.9 effective: 14 are built on Llama); 21 did not (9 families, 5.3 effective) | **T2** on the 31; the 21 are a control. T3 without a verdict (section 7) |

**Every update and its fate.** Whether answers were copied is read from fingerprints of the answer files.

| Update | Models in both | Fate |
|---|---|---|
| 20 to 25 July 2024 | 48 | Copied |
| 25 July to 11 August 2024 | 51 | **B0** (one model copied) |
| 11 August to 4 October 2024 | 35 | Rerun. Prompt moved from the user to the system message; 25 prompting models are too few. Description |
| 4 to 21 October 2024 | 55 | **B1** |
| 21 October to 13 November 2024 | 69 | 57 models copied (98% of replies or more). Left out |
| 21 October to 6 December 2024 | 67 | **B2** (13 November is skipped) |
| 6 to 29 December 2024 | 70 | **B3** |
| 29 December 2024 to 14 June 2025, nine updates | 91 to 116 | Copied |
| 14 June to 26 August 2025 | 60 | **B4** |
| 26 August to 3 November 2025 | 94 | **B5**: rerun, same set-up, but 150 of the 159 questions in the rest met one of two edits. Too few edits for T1; description |
| 3 November to 16 December 2025 | 78 | **B6**: rerun, and nothing changed (3 keys). It shows how far identical questions move when nothing happens |

- **Code versions.** Question files as of `56f2cb2` and `e8c9c5a` (B0), `c834e57` (unchanged in `f09f7a2`, the first version that can run all models of 4 October), `1fe2cde`, `d7e52e5`, `0cea216`, `1bb65c9`, `58f57e9`, `86d0374` and `f7cf735`.
- **Set-up per model, without looking at scores.** The store gives the length of each prompt. On identical questions it is unchanged in B1 for 35 of 39 models with known length. In B2 it grew by 67 to 89 tokens for all 20 prompting models with known length and by 0 for the 17 that use native function calling (one more is mixed). In B3 and B4 lengths are known for almost all models. For models without lengths the code decides: does its handler use the shared prompt?
- **Set-up in B0.** For most models the code decides, not the length. (1) The temperature was a default of the program that asks the questions (#574). It did not reach all. Four models had it fixed at 0 or 0.001 before and kept their set-up. The four Claude models with native function calling never send one, and `firefunction-v1` had 0: for them only the prompt changed, on 92% of the identical entries, so by the rule below they are *mixed* and leave. (2) The July answers to Python entries are those of 6 July, older than the question files of 25 July. In between *in Python* became *in Python 3 syntax* (#538). Prompt lengths differ on all Python entries and on none of the Java and JavaScript ones, which had been asked again. Usually by 1 to 4 tokens, but by +114 for one Cohere, +139 for one Claude and −12 for one Fireworks model. (3) Two entries grew out of line in 42% and 44% of the models (the next one in 11%), so their text was edited too; they count as *prompt*. (4) The July verdicts already use the answer keys corrected on 6 and 7 July: the score files store the key.
- **Edits that the files do not show.** The check of (3), an entry whose prompt length moves out of line in more than a quarter of the models, was run on every case. It finds none in B1, B2, B3, B5 and B6. In B4 it cannot decide, because the new form of the tools changes every length.
- **Rule.** *Same set-up*: length unchanged on at least 95% of identical questions, or, if unknown, no change in the model's handler to what the model reads. *Changed*: length changed on at least 95%, or, if unknown, the handler uses the shared prompt. Others are left out. *Same set-up* also requires that **the sampling settings did not change** and that **the way replies are read did not change**, by the handler's code and the release notes. A model whose settings changed for all entries has a *changed* set-up (B4: one Claude model, no temperature before, 0.001 after). The list of models is frozen with the rules.
- **How replies are read.** Between the two runs of B1 the shared reader began to strip backticks. A model is left out of B1 if the two versions clean more than 1% of its replies differently: five models, one of them with a quarter of its replies. In B2 a library upgrade changed how the function calls of five Gemini models arrive (whole numbers as `5.0`, then as `5`), which the grader treats differently; they are in neither group. In B4 version 4 stopped removing square brackets from both ends of a reply, which touches only models that met the new prompt. We read all replies of both dates both ways (`python/bfcl_readers.py`): four models are over 1% and leave (6.4%, 1.6%, 1.6%, 1.1%), one stays with 0.99%, most have none.
- **Same grader.** When a model gives the same reply to an identical question, the verdict must agree in at least 99% of cases, **for each model**; the program prints only the names that fail. One more model leaves in B1 and in B2, none elsewhere; we do not know the cause. In B4 two models failed at first: they are the two whose replies are read differently most often. With fewer than 100 equal replies the grading cannot be checked and the model leaves (seven in B0, one control in B4). This rule removes the models whose replies changed most, so it may make the movement in B0 look smaller than it was. The tests are shown once more, without a verdict, with the models put back that left by these two rules, in B0 also the five mixed ones, in B4 also the four of the reading rule.
- **Really rerun.** A model is left out if more than 98% of its replies are the same, if its files are incomplete, or if more than 5% of its calls failed. Share of identical questions on which the same reply came back:

| | B1 | B3 | B0 | B2, exposed | B2, control | B4, exposed | B4, control |
|---|---|---|---|---|---|---|---|
| Range | 45 to 96% | 45 to 98% | 10 to 83% | 32 to 83% | 17 to 97% | 7 to 87% | 39 to 97% |
| Median model | 76% | 87% | 59% | 58% | 83% | 41% | 88% |

- **Kinds of question.** In B1, 40% of the identical questions want no call, against 1 of 824 in the rest. By the rule of section 5, T1 therefore uses the entries that want a call. In B3 the shares are 32% and 24%, and both kinds stay. B0, B2 and B4 keep all entries, and T2 is shown for the two kinds apart: the new paragraph of B2 tells models to keep calling, so opposite movements could cancel.
- **Blocks of questions.** In B1, 726 of the 794 changed prompts come from 56 shared edits; the other 68 questions were reworded one by one. Each entry goes to the edited tool that most entries share, and the 142 Java and JavaScript entries, which met one rewording, form one block. Joining all tools that share an entry would put 350 of 824 in one block; T1 is shown that way too, without a verdict. In effective numbers the rest that T1 uses has 14.1 groups of edits in B1 (entries that want a call) and 7.3 in B3 (both kinds). In B5 it would be 2.0.
- **What T3 asks here.** The old score is 95% identical questions in B0, 92% in B2 and 96% in B4, so L3 can hardly fail through what the questions measure. T3 asks there only whether the movement is common enough to the models for ten reruns to repair it.
- **The hint.** The leaderboard's code adds to each tool description a sentence that names its language. When version 4 renamed the 150 Java and JavaScript entries, the code no longer knew them and wrote *Python 3* for all of them, from August until a fix on 3 November 2025 (#1241). The question files show no change; the prompt lengths of these entries changed, both times, for practically all models. So the same questions were asked with a right, a wrong and again a right hint, while 3,466 other questions stayed the same for the same models on the same days. We show the change of the 150 minus the change of the identical entries of the same kind (one tool, one call): right to wrong (B4, the 21 control models), wrong to right (B5, 81 models). The same contrast where the 150 did not change is a placebo (B3, B6). We write that the hint moved these questions only if both intervals exclude 0 with opposite signs. It stays one event and two edits, seen in different models, so it speaks for these 150 questions and not for hints in general.
- **For the audit.** B2: the notes mention a grammar correction to the shared prompt, not that a paragraph was added; it came with a change whose note speaks only of the multi-turn metric (#733, #747). B4: the notes speak of a refactoring of the code, not of a new form of the tool descriptions, nor of the hint. In each case a reader who compares the question files is not told that the prompt of single-turn questions changed.
- **The cases are not independent.** 21 October is the end of B1 and the start of B2, 6 December the end of B2 and the start of B3. 31 of the 37 models of B1 are in B3, and 110 of the 293 entries in the rest of B3 were in the rest of B1. B0 shares no run with the others.
- **B4 is close to the minimum of 30 models.** It has 31. Two were close calls, both made without a score: the Claude model above, whose prompt did not change, and `MiniCPM3-4B` with 0.99% of its replies read differently. B4 is shown once without the two (29), without a verdict.
- **DeepSeek in B4.** The names of two control models pointed to a new model from 21 August 2025; the files cannot show which one answered. Exposed minus control is shown once more without them.

*Others, description only.*

| Revision | Models | Record (files only) | Shown |
|---|---|---|---|
| BFCL, November to December 2025 (B6) | 72 | Nothing changed, full rerun | How far identical questions move by themselves. If by 2 points or more, *same set-up* cannot be trusted on this leaderboard, and the T1 sentences say so |
| BFCL, the hint (B4 control, B5) | 21 and 81 | 150 questions asked with a right, a wrong, a right hint | Their change minus that of identical questions of the same kind; placebo in B3 and B6 |
| BFCL, August to October 2024 | 35 | Prompt moved from the user to the system message for prompting models | Change of identical questions |
| MMBench 1.0 to 1.1, English and Chinese | 220 | 2,948 and 3,217 questions, 2,509 identical, 439 removed, 708 added; pictures still to be compared. One case, one set of blocks for both languages, rotated copies kept together | Error of L3 and L4 on the removed questions; replies on kept questions are partly copied |
| METR time horizon 1.0 to 1.1 | 16 | 155 tasks kept, 40 with a new definition, 115 identical; harness changed for all | M1 |
| tau-bench to tau2-bench | about 30 | No task text survived (0 of 164) | M1, M3 |

**6d. Real revisions we run ourselves** (paid; the pilot is done, the full run is not approved). The rules are in [`rules_own_frozen.md`](rules_own_frozen.md); where the two differ, that file counts. We found no published results per question on both versions. Totals of 16 models on the new BIRD dev set are public on its card; who has seen them is in the register.

| Candidate | Record (files only) | |
|---|---|---|
| BIRD dev (questions to SQL), file of 27 June 2024 to 6 November 2025 | 1,531 kept: 956 identical, 410 with another prompt, 165 with only another key. Three more (518, 701, 1131) are out of both versions: even the correct query runs longer than 30 seconds | Same maintainers, announced as replacement |
| AGIEval 1.0 to 1.1, three Gaokao sciences, questions with one right answer | 582 old questions: 320 identical, 262 in the rest (215 prompt, 9 key, 38 removed); 64 added, not asked. 35 physics questions with several right answers are out. 66 of the 582 stand in 32 sets with the same text | Same maintainers, announced. Version 1.0 is the file at a commit named before the run. **The law exam (JEC-QA) is out:** all its 1,012 kept questions are identical and its 988 dropped ones have several right answers, so law would have to predict science |
| MBPP to sanitized MBPP, *waits* | 427 kept, 279 touched, 148 identical, 547 removed | Released together, so weak as a revision; few identical questions for T1; and the programs that models write need a sealed place to run, which we do not have |
| MedCalc-Bench to its verified version, only after a recount | 667 identical, 433 touched, but the 433 count changed explanations that no model sees | T1 only: no documented change of set-up. Enters if at least 100 questions in the rest come from at least 5 effective groups (calculators) |
| *Out* | MMLU-Pro corrected in place (11,340 identical, 692 touched): one side of a pair already opened, and most changes are spaces or punctuation. SWE-bench Pro to Verified (629 and 102): needs sandboxes. WMDP: hazardous subject | |

**BIRD comes first**: its new prompt is documented by the maintainers, and T3 needs the money most. AGIEval sciences come second.

Each model takes these arms:

| Arm | Questions | Set-up |
|---|---|---|
| A | Old version | Old official set-up |
| B | New version, without added questions | New official set-up. If the maintainers never changed it, the OpenCompass configuration for chat models, pinned to a commit before any run |
| B, old form | Old form of the questions with another prompt, and the removed ones | As B |
| A, new form | New form of the questions with another prompt | As A |
| Repeats | 200 questions, the 5 cheapest models that reason before answering and the 5 cheapest that do not | A and B once more, only to measure noise; they enter no verdict |

Questions with only another key are not asked twice; the same reply is graded with both keys. With all four cells T1 can be read under both prompts. **The deciding number for T1 is the mean of the two**: on opened answers it has 0.5 to 0.7 of the variance of one of them. The two extra cells are 21% of the answers on BIRD and 29% on AGIEval; without them there is no T1.

| | Old set-up | New set-up |
|---|---|---|
| BIRD | `AlibabaResearch/DAMO-ConvAI` at `faf7546`, `bird/llm/src/gpt_request.py`: tables as code, question as a comment | `snowflakedb/ArcticTraining` at `ac49f99`, `projects/arctic_text2sql_r1/data_preprocessing/process_dataset.py`, named as its source on the card of the new version (*official change*) |
| AGIEval | `ruixiangcui/AGIEval`, `src/dataset_loader.py`, zero-shot, with its system message | OpenCompass `agieval_gen_5c79b4.py` (*prompt of another harness*) |

**Arms differ only in the wording of the prompt.** Each benchmark has one reader of ours for both prompts (`read_sql`, `read_agi_strict` in `python/own_prompts.py`), and that reading decides. So these runs test a *changed prompt*, which is narrower than a changed set-up, and we say so in every sentence about them. The official readers are shown beside it without a verdict; if they lead to another verdict, the same sentence says it. The choice was made after the pilot's shares for both prompts together were known (the official AGIEval readers find 60% right, ours 80%) and before any share was computed by prompt. Verdicts are listed apart as *official change* (BIRD) or *prompt of another harness* (AGIEval).

- *Token limit:* 16,384, or the most a model's provider allows if that is less (four models: 4,000 to 8,192), the same for both prompts of a model. Temperature 0, no stop strings, one try for every reply.
- *Cut-off replies.* (1) A reply that hits the limit is wrong; this decides. (2) T2 and T3 must give the same verdict without the pairs that were cut off in either arm, otherwise *undecided*. (3) If more than 5% of the pairs of identical questions are lost that way, T2 and T3 get no verdict on that benchmark. (4) The result with every cut-off reply counted as right is printed beside it. In simulations on opened answers the truth lay between (1) and (2) to within 0.1 points, unless right replies are cut off more often than wrong ones; then it lay outside by at most 0.7 points (T2) and 0.5 (T3) at 4% of the pairs. The result without the model of Liquid, whose limit is 8,192, is shown and has no veto.
- *Missing replies.* If a model never answers a question in one of its cells, the question leaves that model in all cells. The first parts count, as many as at least 24 models from 15 makers have answered to 95%; then a model with more than 5% of these replies missing leaves and is not replaced. Below 24 models or 15 makers there is no verdict.
- *What is bought is one decision*, committed before the first answer. No sample is drawn and no reply graded until the buying is closed, and nothing is bought after that.
- *Order.* The questions are dealt into ten parts of equal make-up. No model starts a part before all have finished the one before; within a part every model gets its prompts in its own random order. All cells of a model go to the same provider at the same precision on the same days. If a provider has to be changed midway, all cells of that model are asked again or the model leaves, decided before any score by prompt is computed.
- *Grading of SQL:* the rows of the query are compared as a set with the rows of the correct query, as in the official code; read-only, 30 seconds, limited memory. 57 of the 3,062 correct queries ask what day it is, so "now" is one fixed moment for all queries. If a reply holds several queries, the last one counts, with both prompts.
- *Values in the new BIRD prompt* come from the original's search for matching values, rebuilt with SQLite's search in place of Lucene (log R-084).
- *Blind second reading.* Before any score by prompt is computed, a random sample of the full run is read a second time without knowing model, prompt or key: per prompt 300 BIRD and 600 AGIEval replies that a program cannot vouch for, and 300 and 50 that it can (one closed query, or a bare letter), weighted back to all replies. Only differences that change right or wrong count. Our reader passes if at most 1% are wrong with each prompt and the 90% interval of the difference between the prompts lies inside ±1 point. If it fails, it is repaired and tested on other replies; without a repair there is no new sample. One exception, once per benchmark: if only the width of the interval failed, a second sample of the same size is drawn and both are judged together. (A good reader with 0.5% errors fails on AGIEval by bad luck about half the time; with the second look it passes in 88 of 100 cases, and a reader that is truly 1 point off passes in 8 to 11 of 100, on BIRD in 2 to 6, or 17 if all its errors sit among the simple replies.) A sample judges the reader as it was when the sample was drawn. After three failed rounds there is no verdict on that benchmark. A round is bound to what our reader finds in this benchmark's replies: if a repair for the other benchmark changes a reading here, a new sample is read, and only failed rounds count. Every round is published. A long reply is shown without its middle; where the two readings then differ, it is read whole before it counts. What the pilot showed: log X-030 and R-087.
- *Analysis frozen as well.* The program of the tests, `R/own_tests.R`, is written and frozen with the rules, before the leaderboard is opened. No reply is graded and no test computed if it, or any other file named in section 10 of the rules, has another checksum.
- *New version* means its questions with an old counterpart. The 64 questions that AGIEval added are not asked, so L4 reads the new side on the rest of the new version.
- Failed readings and cut-off replies are counted per arm. Reasoning and other models are marked beforehand and shown apart.

*Same set-up* compares both versions under B. *Changed prompt* compares A with B. So the change of questions and the change of prompt are crossed within one benchmark, for the same models.

**Models:** 20 makers with 2 models each took part in the pilot. **Every model whose full run costs more than 5 dollars leaves** (log D-054; the rule was 20 dollars before; both look at the pilot's prices and at no score). 27 models from 17 makers remain, ten makers with two and 7 with one, 15.5 effective families. The claim covers models below that price, and the text says so. Prices are read again on the day of buying: whoever is above 5 dollars then leaves, nobody enters. **At least 24 models from 15 makers** must remain. Models built on Llama count as Llama. More families help, more models of the same family do not: simulations from our opened answers (142 chat models, 134 open models) give T3 at a movement of 3 points a power of 0.39 and 0.86 with 12 families of 4 (48 models, 1,000 questions), and 0.89 and 0.93 with 20 families of 2 (40 models); all four are slightly too high, the table below is corrected. The list is fixed by rule before any run: the two cheapest general chat models of each maker that accept a temperature. On 27 December 2026 the price list of one reseller had 24 makers with at least two.

Power, from real answers of 140 chat models (142 without two that collapsed) and 134 open models (chat / open), questions chosen so that the share right is the pilot's (BIRD 47%, AGIEval 75%). T1 is the mean of both prompts; *hard*: the corrections change nothing in what is measured; *likely*: three in ten changed questions behave like another question. BIRD: databases that move differently (sd 1.7 points); if they move alike, T2 is about .05 and T3 about .16 higher.

| Design | Dollars | T1, hard | T1, likely | T2 at 3 points | T3 at 3 points | T3 at 5 points |
|---|---|---|---|---|---|---|
| **27 models, BIRD** | **39** | .93 / .85 | .99 / .97 | .89 / .89 | .69 / .75 | .99 / 1 |
| 30 models, BIRD | 52 | .97 / .89 | 1 / .99 | .90 / .90 | .72 / .77 | .99 / 1 |
| 35 models, BIRD | 105 | .99 / .96 | 1 / 1 | .91 / .90 | .76 / .80 | 1 / 1 |
| 30 models, 60% of BIRD | 31 | .78 / .64 | .97 / .92 | .87 / .87 | .61 / .67 | .98 / 1 |
| **27 models, AGIEval** | **13** | .52 / .47 | .91 / .84 | .72 / .87 | .20 / .26 | .66 / .68 |
| 30 models, AGIEval | 20 | .60 / .54 | | .74 / .86 | .20 / .32 | .71 / .73 |

T1 needs both benchmarks to *hold in our own runs*: about .48 / .40 in the hard case and .90 / .81 in the likely one.

**Said beforehand.** (1) The runs change only the prompt, so the movement may be smaller than after a change of the whole set-up. At 2 points T3 on BIRD has only 0.2 to 0.5. (2) On AGIEval, where about three of four answers are right, T3 will probably stay *undecided* below a movement of 5 points; AGIEval is there for T1 and T2. It may even get no verdict on T2 and T3: from the pilot we expect 3.7% of its pairs to be lost to the token limit, and the rule stops at 5%, which is exceeded with a probability of about 16% (BIRD: 3.0% and 7%). (3) The figures come from multiple-choice answers and may be off by 0.1 for BIRD and 0.2 for AGIEval. The runs cannot say anything about small movements, about prompt changes in general (each benchmark is one change), or about single models.

**6e. How revisions are found.** A registered search in three frames: arXiv; Hugging Face data sets and their change histories; GitHub change logs, harnesses, leaderboards and stores of results. A pair enters if (1) the new version is a named successor or correction meant to replace the old one; (2) both files are public without a gate and questions can be matched, or are stated to be all new; (3) for 6c at least 15 models have public results per question on both; for 6d it is text only and scored by a program; (4) it was public before the date of the search. Every pair is listed with φ and the reason for leaving it out. Result of 26 December 2026: 598 rows, 560 after merging, 254 of them version steps of two test harnesses. 23 pairs pass (1) to (3) for 6c; 13 of them are updates of leaderboards or versions of MMLU already in this design. 14 pairs with at least 100 identical and 100 touched or removed questions pass for 6d. For 298 the search could not settle one of the points.

## 7. Tests

One verdict per revision. Every eligible revision is listed, undecided ones included.

| | Statement | Number | Holds | Fails |
|---|---|---|---|---|
| **T1** | Same set-up: identical questions predict the rest of the old test as well as ten reruns | error(L3) − error(L4), on the rest | Upper 95% bound below 2 points | Lower 95% bound above 2 points |
| **T2** (check) | Changed set-up: identical questions move | Mean change of identical questions, old minus new, every model counted once. In 6d: A minus B | At least 2 points in size, and the 90% interval excludes 0 | The 90% interval lies inside ±2 points |
| **T3** | Changed set-up: ten reruns beat identical questions | error(L3) − error(L4), on the whole old score | At least 1 point, and lower 95% bound above 0 | Upper 95% bound below 1 point |

- Neither: undecided.
- T2 is a check, not a finding: that prompts move scores is known. **T3 is the verdict on changed set-ups.** With a changed set-up L3's error is this movement plus how well identical questions speak for the rest. Open is whether models move alike enough for ten reruns to repair it. So we show with T2 the spread between models around the common movement, question noise removed, and the share of models moving the same way.
- Printed beside every T1 verdict: error(L3) on the rest, the whole score, the identical share, and how far the identical questions moved. If they moved by 2 points or more, the label *same set-up* is in doubt and the verdict carries that note. In B1 the rest is a third of the entries that want a call, so 2 points on the rest are worth about 0.7 on the score over them.
- T2 and T3 use the models that met the new set-up, as they are: the link inherits all movement, whatever its cause. *Exposed minus control* is shown with its 90% interval. Only if that interval excludes 0, with the same sign, do we write that the *new prompt* (B2) or the *new set-up* (B4) moved the questions. Otherwise, and always in B0, we write that they moved between the two dates.
- The cases are readings of one leaderboard. They are never counted as separate confirmations and never averaged. For each statement we write one of three sentences. *Holds on this leaderboard*: no eligible case fails and at least two hold. *Does not hold on this leaderboard*: at least one fails. *Not settled*: anything else. The sentence always gives the count, "in x of y eligible cases, undecided in z". T1 has two cases (B1, B3), T3 has two (B0, B2), T2 has three (B0, B2, B4). The sentence for T3 also names B4 as *not eligible*, with its number.
- No correction for several tests: each verdict answers its own question. "Both halves of the claim hold" needs T1 **and** T3. No sentence of the form "at least one test held".
- **In our own runs (6d)** T2 and T3 get one sentence per benchmark, because each is one change of prompt. That sentence is the verdict itself: *holds*, *does not hold* or *not settled*. T1 gets one sentence over both benchmarks, with the count; *holds* needs both. If only one benchmark was bought, the sentence names it and says no more. At least 24 models from 15 makers are needed instead of 30 models. The jackknife for T1 is taken on the mean of the two prompts, leaving the same family or block out of both; each prompt alone is shown without a verdict.
- **What to expect** (power, from shapes built on opened answers). T1 on B1 (37 models, 5.5 effective families, 14 effective groups of corrected entries): the power to find *holds* is about 0.8 to 0.95 if the corrected entries measure what the identical ones do, about 0.6 if they come from other subjects, and near 0 if they test a clearly different skill; then the verdict will be *undecided*. *Fails* needs a true difference of about 4 points for a power of 0.7 and 5 points for 0.9. These figures come from MMLU answers in the same shape and are somewhat optimistic, because identical questions were not rerun in them. The corrected entries are mostly calls that choose among several tools (566 of 823, against 895 of 1,662 identical ones), and 142 are in Java or JavaScript (8 of the identical ones), so this is not an easy case.
  - *B3, T1* (63 models, 7.2 effective families, about 7 effective groups of edits): *holds* has a power of about 0.95 if the corrected entries measure what the identical ones do, 0.8 if the entries that want no call test another skill, 0.7 if the corrected entries come from other subjects. *Fails* has 0.35 to 0.7 at a true difference of 3 points and 0.8 or more at 4.
  - *B0* (34 models, 6.9 effective families): T2 has a power of about 0.3 at a movement just under 2 points and 0.95 at 3. T3 has about 0.05 at 2 points, 0.3 at 3, 0.9 at 5 and 0.95 or more above 6.
  - *B2*: T2 has about 0.5 at 2 points and 0.9 at 3. T3 has about 0.1 at 2 points, 0.4 at 3 and 0.98 at 5.
  - *B4, T2* (3.9 effective families): about 0.2 at 2 points and 0.6 to 0.8 at 4 or more.
  - All figures come from MMLU answers in the same family shapes; larger movements were made by swapping the two forms of questions that had moved the other way. **So at a movement of 3 points T3 holds in both B0 and B2 with a probability of only about 0.1. Unless prompts moved scores by about 5 points, "not settled" is the likely sentence for T3.** We say so before opening.
- **Eligible.** At least 100 identical questions, at least 30 models, answers rerun; T1 also at least 100 questions in the rest (90 when a block is left out), from at least 5 effective groups of edits, (Σn)²/Σn²: fewer edits cannot be called *the rest of the test*. T1 and T3 also need at least half of the divisions to remain when any one family is taken out. This leaves B4 without a verdict on T3: without the models built on Llama only a third remain, and simulations gave T3 almost no power there. Otherwise description.
- **Standard errors:** a jackknife over families plus a jackknife over 20 blocks of questions (copies of one question, and entries with the same edit, stay in one block), t with effective families − 1; for T1 with the smaller of effective families and effective groups of edits, minus 1. How blocks fall into the 20 groups is chance, so the question variance is averaged over 20 such deals (5 for numbers without a verdict). The 200 divisions are not independent and are never used as a standard error.
- The limits, 1 and 2 points, are chosen for what matters to a reader of a leaderboard, not tuned on 6a. On 6a the rules give: hosted T1 holds (−0.1; −1.1 to 0.9); chat models T2 holds (4.2; 2.0 to 6.3) and T3 holds (2.2; 0.6 to 3.9), and without the two collapsed runs 3.8 (1.7 to 5.9) and 2.4 (0.8 to 4.0); open models both undecided (2.5; −0.2 to 5.2 and 1.2; −0.1 to 2.6).
- The three statements are tested on the same models within a revision, so they are not independent evidence.

**Exact steps**, so that another program can be written from this text.

1. *Score logit* of a model on n questions with share right s: log((s n + ½)/((1 − s) n + ½)). Averages and errors are in points of share right, never in logits.
2. *Division*: every family goes to the old or the new side with probability one half; divisions with 40% to 60% of the models on the old side are kept, repeated ones dropped, 200 used (all, if there are fewer: B1 has only 96); 2,000 in our own runs. The same divisions serve all links.
3. *Link*: least-squares line, on the old side, of the logit of the target score on the logit of the score with which the link reads models. L3 reads the old side on the old form of the identical questions and the new side on their new form. L4 reads rerun old models and the new side on the new version: all of it, or only the questions without an identical old one. If an old question has several new copies, the copies are averaged first.
4. *Error of a division*: mean over the new side of the predicted share right minus the mean of the true one. A predicted logit y is turned back by 1/(1 + e^(−y)). For L4: 10 old models, or all if the old side has fewer; at first one from each family at random, then a second one from each, and so on; 20 draws, squared errors averaged.
5. *error(link)*: root mean square over divisions. For T1, error(L4) is the smaller of its two forms, chosen anew in each jackknife step.
6. *Jackknife over families*: each family is taken out of all divisions in turn; the divisions, and the random order of the other models, stay the same; divisions with fewer than 5 old or 3 new models left are skipped. *Jackknife over questions*: the blocks (section 6c) are dealt at random into 20 groups of about equal numbers of blocks; each group is taken out of both versions in turn; the variance is averaged over 20 deals, in our own runs over 100. BIRD has its 11 databases as blocks, each left out once, without dealing. In AGIEval every question is a block, but questions whose old or new texts are the same up to spaces and punctuation form one (column `unit` of `pairs_agieval.csv`). Each gives √((n − 1)/n · Σ(x − mean x)²); the two are added as squares.
7. *Interval*: estimate ± t(0.95; df) × standard error, with df = effective families − 1. Effective families: (number of models)² / Σ(models per family)². For the numbers on the rest (T1), df = min(effective families, effective groups of edits in the rest) − 1, the groups being the blocks of section 6c, counted among the old questions of the rest after the rule for kinds. On BIRD df = min(effective families, effective databases) − 1 for T2 and T3 too, the databases counted among the identical questions: 9.7 effective databases, so 8.7 degrees of freedom.
8. *Divisions that remain* (rule in *Eligible*): for each family, the share of the divisions of step 2 that still have at least 5 old and 3 new models without it; the smallest share counts, and exactly half is enough.
9. *Order*: first the rule for who enters, then the rule for kinds of question, then the divisions.

**Description only:** screens against the record (theory already says that screens fail once most kept questions are touched; we show by how much), M1 to M3, the audit of the logs, controlled forms such as translations.

**Main figure.** For each revision: error of L3 and of L4, same and changed set-up, beside the control.

## 8. Checks before anything is believed

1. Known numbers are reproduced: the CIFAR-10.1 line, leaderboard totals of each new set.
2. The swap test gives no shift and no spread at the stated rate.
3. A second program, written from this text without sight of the first, agrees.
4. A register says, row by row, who knew what before opening. Rows with known results count as replication.
5. No made-up data as evidence. Assembled mixtures of real answers are illustration only and stay out of the main figure.

## 9. The paid run (needs a named amount and the owner's yes)

A pilot of 1,600 answers (all 40 models, ten questions per prompt and benchmark, 27 December 2026) measured lengths and prices. Its questions differ between the prompts and none is identical in both versions, so it says nothing about the movement we study. Shares right are printed only for both prompts together.

| Models | | Answers | Estimate | 90% range |
|---|---|---|---|---|
| **27, at most 5 dollars each** | **BIRD** | **104,814** | **39 dollars** | **32 to 46** |
| | AGIEval | 43,038 | 13 | 10 to 17 |
| | BIRD + AGIEval | 147,852 | 52 | 45 to 60 |
| 35, at most 20 dollars each | BIRD + AGIEval | 191,660 | 142 | 123 to 164 |
| all 40 | BIRD + AGIEval | 219,040 | 294 | 248 to 343 |

Whether anything is bought is decided after the leaderboard has been opened, by the table in section 2 of the rules.

The range comes from drawing the pilot's questions again, the same ones for all models. The repeats add about 1 dollar. Per model: `results/own_price.csv`, totals: `results/own_price_total.csv`, program: `python/own_price.py`. Nine of the 40 models are on temporary discounts. The program sends every request with the price of the day of buying as the most it may cost, so a model that gets dearer later refuses instead of costing more; and it sets the worst price of a request aside before sending it, so the agreed amount cannot be passed. A trial with the settings of the full run worked for all 40 models (`python/own_full.py try`).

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
| The updates of December 2024 and summer 2025 fit our own rule and were not listed | Field, draft 6 | Accepted; five cases instead of two, and the fate of every update |
| The opening program could run twice, on other answers, or lose a verdict in a crash | Statistics, draft 6 | Accepted; checksums, one opening, verdicts saved first |
| Version 4 reads replies in another way, only for models that met the new prompt | Field, draft 7 | Accepted; both readers run on all replies, four models leave. It also explains two failures of the check of equal replies |
| Too few equal replies to check the grading | Field, draft 7 | Accepted; at least 100 |
| Five models of B0 met a changed prompt on 92% of the entries only | Field, draft 7 | Accepted; mixed, they leave |
| B0 has no control and several changes at once | Field, draft 7 | Withdrawn after debate: T2 and T3 never use the control, and no rule could be named that excludes B0 and keeps B2 and B4. Its sentences name no cause |
| Sampling settings belong to the set-up | Field and statistics, draft 7 | Accepted; it is also why B0 counts |
| Were the July answers graded with an old key? | Field, draft 7 | Checked: the score files store the new key |
| The hint was compared with all other questions | Field, draft 7 | Accepted; same kind only, and a placebo |
| T3 on B4 depends on one family | Statistics, draft 7 | Accepted; half of the divisions must remain. B4 has no verdict on T3 |
| "Both must hold" gets harder with every case | Statistics, draft 7 | Accepted; no failure and at least two hold, with the count |
| The checksums could be rewritten, and the date guard saw only the day the rules were added | Statistics, draft 7 | Accepted; checksums of whole stores stand in the frozen rules, last change counts |
| How blocks are dealt into groups can flip a verdict (7 of 100 deals in one opened set) | Second program | Accepted; averaged over 20 deals |
| Leaving models out by their new score selects on the outcome | Statistics, draft 4 | Accepted; old version only |
| Second run of B missing; official change and harness swap mixed; ten reruns not defined exactly | Statistics, draft 3 | Accepted |
| Second harness could be picked to please | Both, draft 3 | Accepted; named in 6d |
| Official readers of the two prompts differ in strictness and could fake or hide a movement | Field, own runs | Accepted; one reader for both prompts decides, the runs test a changed *prompt* |
| Our reader failed its own test twice | Field, own runs | Repaired; the deciding test is a blind sample of the full run before any score by prompt |
| The test of the reader could be repeated until it passes, was not tied to one version of the reader, and could never pass on BIRD | Both, own runs | Accepted; no new sample without a repair, checksum of the reader, 300 simple BIRD replies |
| Scores could be computed with an empty analysis file | Field, own runs | Accepted; the programs of the tests stand in the rules with their checksums |
| Does the run have to cost 142 dollars? | Owner, own runs | No; eight dear models leave, 39 dollars, power for T3 at 3 points .69 to .75 instead of .76 to .80 |
| A reply to a question with a new key was graded with one key only | Found while writing the analysis | Repaired; both keys, checked in the self-test |
| AGIEval holds 32 sets of questions with the same text, counted as independent | Statistics, own runs | Accepted; one set, one block |
| The second benchmark was to be bought only after T1 had held | Field, own runs | Accepted; both are asked for together, T1 plays no part, one decision before the first answer |
| The program of the tests could still be changed after the leaderboard, and its lock compared no checksum | Both, own runs | Accepted; frozen with the rules, all checksums compared |
| "Within 2 points" will be read as a statement about one model | Field, own runs | Accepted; the sentences speak of the typical error for the average of a group |
| A bought benchmark without a verdict was left out of the sentence on T1 | Statistics, own runs | Accepted; it counts as *not settled* |
| Repairs of the shared reader could use up the rounds of a benchmark that had passed, and block both for good | Statistics, own runs | Accepted; only failed rounds count, a round is bound to the readings of its own benchmark |
| If one of two bought benchmarks can never be asked, the other could never be graded | Field, own runs | Accepted; it is named at the closing with the reason and gets no verdict |
| Which program counts if only the random draws make them differ? | Field, own runs | The first; both intervals are shown |
| Cut-off replies counted as wrong could make a movement | Both, own runs | Accepted; higher limit, same verdict without them, no verdict above 5% |
| Pilot counts by prompt were read as an effect of the prompt | Field, on its own earlier note and our text | Withdrawn; the prompts had different questions |
| Five models cost half of the money and add almost no power | Statistics, own runs | Accepted; rule on price, 35 models |
| T3 on AGIEval has little power because the questions are easy | Statistics, on its own earlier figure | Accepted; said beforehand |

## 12. Known weak points

- "Identical" in the file is not "unseen": newer models may know the old version from training.
- Hosted models change behind the same name. In 6d all arms of one model are run within a few days, in mixed order. In BFCL the runs are 17 days to 10 weeks apart; the control models in B2 and B4, and all models in B6, show how much that alone moves. They are mostly function-calling versions of the same models, so they answer in another way than the exposed ones.
- MBPP alone is weak (power 0.69 with no true difference; BIRD 0.95, AGIEval 0.85).
- The benchmarks in 6d are in Chinese or SQL; the reading and grading of replies is checked by a blind second reading of a sample.
- Ten reruns also cost money: 10 × the size of the new version. The comparison is free against paid, and the price is shown.
