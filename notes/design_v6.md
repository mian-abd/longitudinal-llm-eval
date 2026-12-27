# Same question, same difficulty? What unchanged questions can carry between two versions of a benchmark

*Design v6, draft 3, 2026-12-26. Nothing here is frozen. Plan: [`research_plan_v5.md`](research_plan_v5.md). Two reviewers rejected draft 1 and asked for changes to draft 2; section 11 lists the objections and what we did.*

## 1. Question

Fixed in the plan:

> When a benchmark is revised, what changes in the scores: for all models together, question by question, and model by model? And what does each change allow a link between old and new scores to do?

## 2. The claim we test

> Comparing two versions file by file shows which questions are identical. **Under the same set-up**, those questions link old and new scores about as well as rerunning ten old models, at no cost. **When the set-up changes, identical questions move too.** The link inherits that movement, and the files cannot show it.

*Set-up* means everything a model meets besides the question: prompt, examples, tools, harness, grader, number of tries.

The practical rule, if the claim holds: *same set-up, use the identical questions, free; new set-up, first check how far they moved, or rerun old models.*

It can fail in both directions, and each failure is useful:
- identical questions may not speak for the rest even under one set-up (LiveBench hints at this);
- identical questions may stay put when the set-up changes. Then the free link is safe everywhere.

What our own data say (exploratory; typical error of a group average in points, 200 divisions of the models by family; `results/rev_links.csv`):

| Set | Set-up | Kept questions touched | All kept | Best of four screens | **Identical questions** | **10 old models rerun** | Identical questions, nothing changed |
|---|---|---|---|---|---|---|---|
| MMLU to MMLU-Pro, 132 open models | changed | 94% | 15.2 | 15.1 | 2.2 | 1.0 | 1.1 |
| The same, 140 chat models | changed | 94% | 16.3 | 13.8 | 3.4 | 0.9 | 1.0 |
| 4 to 10 options, 42 hosted models | same | 66% | 9.5 | 4.3 | 0.8 | 0.9 | 0.6 |
| LiveBench, November 2024, 38 models | same | 0% | 1.4 | 1.8 | 1.4 | 0.7 | |
| MMLU to MMLU-Redux, 134 open models | same | 2% (key) | 0.7 | 0.2 | 0.1 | 0.1 | 0.1 |

The first three rows are **one kind of change on one benchmark**. The last two have copied or rescored answers. That is why new data are needed.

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
- **Models enter** if their score is at least 2 points above chance on both versions and their run is complete. (Two chat models fall out. They had moved τ from 2.9 to 4.9.)

M1 to M3 are description, with intervals, without pass or fail.

## 5. The links compared

Models are divided by family: "old" models are used on the old version only, "new" ones on the new version only. We predict the old-version average of the new models and compare with the truth.

| Link | Uses |
|---|---|
| L0 | The new score read as an old one |
| L1 | All kept questions |
| L2 | Kept questions after a screen: 2.7 robust SD once; 1.645 repeated; outer 20% cut on each side; the mode of the differences |
| **L3** | **Identical questions** |
| **L4** | **A line through 10 old models rerun on the new version** (as many families as possible) |

- **A plain line, no scale model.** On the old models we fit old score against score on the anchor questions (logit scale) and apply it to the new models' score on the same anchors. With nothing changed this is off by 0.0 to 1.1 points (1.4 on LiveBench, where tasks were exchanged). The Rasch link we used before is off by 0.2 to 2.7 points with nothing changed, and by up to 19 when the new models are stronger. It is shown as a check only.
- **Matched control:** L3 with the old form asked again of the new models, where such runs exist; otherwise the same answers.
- **Error:** root mean square over 200 fixed divisions by family. The same with the weaker half as old and the stronger half as new is shown, signed, next to its control, without a verdict.

## 6. Data

**6a. Opened already.** Used to choose limits; exploratory: MMLU to MMLU-Pro (132 open, 140 chat), 4 to 10 options (42 hosted), MMLU to Redux (134), GSM8K to GSM-Symbolic (37, 45), LiveBench (38), LiveCodeBench v5 to v6 (28), SWE-bench to Verified and Lite (24).

**6b. Checks of the program.** CIFAR-10 to 10.1 (slope 1.62 for our 30 of the 34 classifiers; published 1.7).

**6c. Free, not opened.**

| Revision | Models | Record (files only) | Tests |
|---|---|---|---|
| MMBench 1.0 to 1.1, English and Chinese | about 220 | 10,995 and 12,175 rows (each question in rotated copies). 9,482 rows kept, all identical in text; the rest removed or added. Pictures still to be compared | T1 |
| METR time horizon 1.0 to 1.1 | 16 | 155 tasks kept, 40 with a new definition (φ = 0.26), 115 identical; harness changed for all | Description, declared now: 16 models cannot decide T2 |
| tau-bench to tau2-bench | about 30 | No task text survived (0 of 164) | Description |

**6d. Real revisions we run ourselves** (paid, not approved). Nobody has published results per question, so nobody can know the outcome.

| Candidate | Record (files only) | |
|---|---|---|
| BIRD dev (questions to SQL), original to November 2025 | 1,534 kept, 564 touched, 970 identical | Same maintainers, announced as replacement |
| AGIEval 1.0 to 1.1, three Gaokao sciences | 543 kept, 223 touched, 320 identical, 65 added, 74 removed | Same maintainers, announced |
| MBPP to sanitized MBPP | 427 kept, 279 touched, 148 identical, 547 removed | Released together |
| Others from the search (6e) | | |

Each model takes these arms:

| Arm | Questions | Set-up |
|---|---|---|
| A | Old version | Old official set-up |
| A again | Old version | The same, second run: noise |
| B | New version | New official set-up. If the maintainers never changed it, a second public harness named beforehand |
| B, old form | Old form of the touched questions, and the removed ones | As B |

*Same set-up* compares both versions under B. *Changed set-up* compares A with B. So the change of questions and the change of set-up are crossed within one benchmark, for the same models.

**Models:** at least 12 families, at most 4 models each, about 40 in all, aiming at 10 effective families. (Our 42 hosted models had 5.4; families limit the precision, not questions.)

**6e. How revisions are found.** A registered search in three frames: arXiv; Hugging Face data sets and their change histories; GitHub change logs, harnesses, leaderboards and stores of results. A pair enters if (1) the new version is a named successor or correction meant to replace the old one; (2) both files are public without a gate and questions can be matched, or are stated to be all new; (3) for 6c at least 15 models have public results per question on both; for 6d it is text only and scored by a program; (4) it was public before the date of the search. Every pair is listed with φ and the reason for leaving it out.

## 7. Tests

One verdict per revision. Every eligible revision is listed, undecided ones included.

| | Statement | Number | Holds | Fails |
|---|---|---|---|---|
| **T1** | Same set-up: identical questions link about as well as ten reruns | error(L3) − error(L4) | Upper 95% bound below 1 point | Lower 95% bound above 1 point |
| **T2** | Changed set-up: identical questions move | Mean change of identical questions, beyond the change between two runs | At least 2 points in size, and the 90% interval excludes 0 | The 90% interval lies inside ±2 points |
| **T3** | Changed set-up: ten reruns beat identical questions | error(L3) − error(L4) | Lower 95% bound above 0 | Upper 95% bound below 0 |

- Otherwise: undecided.
- **Eligible.** T1: at least 100 identical questions, at least 30 models; answers may be copied (then the noise of a second run is missing, which is said). T2 and T3: at least 100 identical questions, at least 30 models, answers rerun.
- **Standard errors:** a jackknife over families plus a jackknife over 20 blocks of questions, t with effective families − 1. The 200 divisions are not independent and are never used as a standard error.
- The limits, 1 and 2 points, are chosen for what matters to a reader of a leaderboard, not tuned on 6a. On 6a the rules give: hosted T1 undecided (0.0; −1.1 to 1.2); chat models T2 holds (3.8; 1.8 to 5.8) and T3 holds (2.3; 0.5 to 4.1); open models both undecided.
- The three statements are tested on the same models within a revision, so they are not independent evidence.

**Description only:** screens against the record (theory already says that screens fail once most kept questions are touched; we show by how much), M1 to M3, the audit of the logs, controlled forms such as translations.

**Main figure.** For each revision: error of L3 and of L4, same and changed set-up, beside the control.

## 8. Checks before anything is believed

1. Known numbers are reproduced: the CIFAR-10.1 line, leaderboard totals of each new set.
2. The swap test gives no shift and no spread at the stated rate.
3. A second program, written from this text by someone who has not seen the first, agrees.
4. A register says, row by row, who knew what before opening. Rows with known results count as replication.
5. No made-up data as evidence. Assembled mixtures of real answers are illustration only and stay out of the main figure.

## 9. The paid run (needs a named amount and the owner's yes)

About 9,000 answers per model for BIRD, AGIEval and MBPP; 40 models: about 350,000 answers. At 0.0003 to 0.001 dollars per answer: about 105 to 350 dollars. BIRD prompts carry a database schema and may cost more. A priced pilot of a few models on 50 questions per arm comes first. Its answers are used only for prices and for checking the scoring, never to look at the change of identical questions.

## 10. Known already, not our claim

- An anchor question should keep its text and place (textbooks on test linking).
- A shift shared by all anchors cannot be found from the anchors; screens assume that most questions did not move (Bechger and Maris 2015; Strobl et al. 2021; Halpin 2024).
- Prompts and harnesses change scores. What is not known: whether they move identical questions *together*, by how many points, and what that does to a link between versions.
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
| Copied answers | Statistics, draft 1 | Kept out of T2 and T3. Allowed in T1, where the open question is whether identical questions speak for the rest, not whether they move |

## 12. Known weak points

- "Identical" in the file is not "unseen": newer models may know the old version from training.
- Hosted models change behind the same name. All arms of one model are run within a few days, in mixed order.
- Two benchmarks in 6d are in Chinese or SQL; scoring must be checked by hand on a sample.
- Ten reruns also cost money: 10 × the size of the new version. The comparison is free against paid, and the price is shown.
