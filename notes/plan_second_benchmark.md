# Plan for a second benchmark (draft 3, 29 December 2026)

*Status: a plan, not rules. No replies are downloaded and no score has been looked at. It is written before the test on the function-calling leaderboard is opened ([`rules_format_frozen.md`](rules_format_frozen.md)), so that its result cannot shape it. Draft 1 rested on a store in which half of the replies we needed do not exist; both reviews found this. Draft 3 holds the changes both asked for.*

> **Update, same day, after both reviews had signed: question 1 stops for this store.** The stop in section 5 needs only the names of the models. The paper's table gives them: of the 11 largest, which took BIG-Bench Hard, six are built on LLaMA, two on T5 and one each on Falcon, MPT and StarCoder. They count for 2.8 families of equal size, and at least 4 are needed. All 16 models on LMentry count for 2.9. The file is therefore not downloaded and no reader is built. Question 1 has no store at present; section 3 stays as the design for one that has replies of models from at least four independent families under several wordings. Question 2 is not touched: 40 models have all four HELM benchmarks, and the replies, settings and question lists we would need are about 150 MB.

> **Second update, same day: the closest preprint has been read in full.** It has no control with credit at random and says nothing about links between versions, so the condition in section 5 does not apply. It does bring data for question 1: its author publishes the strict and the lenient verdict for every model, prompt and question (Zenodo 23780599, 5.3 MB, CC BY 4.0), without the replies. The 12 models count for 5.5 families, above our limit of 4. *But we have read its table of results, so this can only be a description and never a test.* What it could add is our measure and our control on a second benchmark, with a reader that is not ours. The author also announces two further runs, one with harder questions and one larger; rules frozen before one of them appears would be blind, though perhaps too weak. What we will compute on the published verdicts, and the conditions for such a test: [`describe_dash.md`](describe_dash.md).

> **Third update, 30 December 2026.** The leaderboard test was not held, because our reader failed its blind check twice ([`results_format.md`](results_format.md)). The description on the published verdicts is done ([`results_dash.md`](results_dash.md)). Question 1 now needs new data and a reader that passes its check. Question 2 needs no reader of ours and comes next.

> **Fourth update, same day.** Question 2 is answered as far as bAbI can: opened once, first part passed, second part passed by 0.02 points and not relied on ([`results_helm.md`](results_helm.md); log, A-051 to D-072). This plan is finished, except for question 1, which has no data.

## 1. Why, and what for

Our question is what a change in a benchmark does to the scores, and what a link between old and new scores can still do. Two statements from our own data need a test on other data:

1. **Reading.** Part of the movement of single models after a change of the prompt is only whether the grader can read the reply. If so, reading stored replies again makes a link better for single models, for free.
2. **Kind of question.** The same change of the set-up shifts different kinds of question by different amounts. If so, a link through questions of one kind errs for another kind. (Exploratory so far: one case each on LiveBench and on update B2.)

**What others have shown already** (search of 29 December 2026). That much apparent sensitivity to prompts disappears under a better reader or judge: Hua et al. 2025 (arXiv 2509.01790), Lyu 2026 (2610.20639), Psychias et al. 2026 (2612.11906), Format Sensitivity Index 2026 (2607.09665), Brittlebench 2026 (2603.13285, abstract read only), and closest Dash 2026 (preprint, 4 November 2026, doi 10.20944/preprints202611.0378.v1; read in full on 29 December). It asked 12 models 800 questions under 5 prompts, with a strict and a lenient reading fixed in advance: seven strong models hardly moved, and most of the large changes of five weaker ones were format. That questions used for a link must represent the content of the whole test is in the textbooks (Klein and Jarjoura 1985). We present neither as ours.

*What we did not find:* a control with as much credit given at random; intervals over makers of models; how large the error from kinds of question is for language models. "Not found" is not "does not exist".

## 2. Stores

| Store | What is there | What speaks against it | Decision |
|---|---|---|---|
| **State of What Art** (Mizrahi et al. 2024) | 16 open models, 25 tasks of LMentry and BIG-Bench Hard, 175 to 240 rewordings of the instruction, graders that work by rules | Models of 2022 and 2023, only 11 of them on BIG-Bench Hard; contents of the file (405 MB) not checked | **First candidate for question 1** |
| **HELM Classic, three draws of examples** (Liang et al. 2022) | 38 models from 11 makers; the same questions three times, each time with other examples; raw replies | Models of 2020 to 2023, mostly without chat training; very short replies, so useless for question 1; no licence stated for the data | **First candidate for question 2** |
| To CoT or not to CoT (TAUR Lab 2024) | 14 models, 22 multiple-choice sets | Replies with examples exist for 10 models and 15 sets only. The authors changed prompts model by model so that replies could be read, and 52 of 308 cells have a copy from before a repair | Not for a test |
| VAR, KAF | Made to test readers | Models did not answer the same questions; some rows altered on purpose | Not for this |
| MedCalc-Bench | Two real versions | No replies published, 62 real changes (log, R-101) | No |

*Checked for HELM on 30 December 2026, for all 38 models (log, R-106):* the same questions and the same prompts for every model in each of the three draws, no reply missing, no prompt cut, a stored official verdict for every reply. No stop of section 5 applies.

*Checked before that, from IDs only:* in nine runs of one model the test questions are the same in all three draws. In the runs for bAbI, BBQ, LSAT and TruthfulQA one draw of examples serves all kinds of question. In MMLU and RAFT every subject has its own examples, so there "the same change" does not exist and they cannot be used for question 2.

## 3. Question 1 on State of What Art

- *Comparison:* the same questions under many wordings of the same instruction. The same measure as in F1: typical movement of one model between prompts, relative to the others, without the noise of the questions. Every task has its own wordings, so the movement is computed inside each task and then averaged over the held-out tasks, all with equal weight. The interval adds two variances: leaving out one family of models and leaving out one task. Models built on the same base count as one family.
- *Test G1:* passes if reading again at least halves the movement **and** it falls below what as much credit at random would leave. Judged only if the lower end of the official movement is above 1 point. Same form as F1, so the two can be compared but are never pooled.
- *What G1 can say:* it tests the wider statement (reading again removes at least half of the movement) with a new reader. It is not a second test of our repair for tool calls, which also fills in types. A pass here after a fail or no verdict there does not make that repair count; both results are always named together.
- *The two parts are graded differently and are kept apart:* BIG-Bench Hard (exact match, 15 tasks, 11 models) decides; LMentry (a tolerant grader, 10 tasks, 16 models) is shown beside. The grading code for BIG-Bench Hard is not published. We rebuild it and compare it with the published averages, on the development tasks before the freeze and on the held-out tasks after it; if they do not agree, the test is not held.
- *Which rows count:* only rewordings that the authors marked as correct. The three tasks of logical deduction stay together. The LMentry task on all words from a category belongs to development, because the authors' README prints two scores for it as an example and one review has seen them.
- *Its bar is high:* to halve the movement, reading must cause more than three quarters of its variance.
- *Held out:* whole tasks, chosen by the kind of answer they ask for and before any score is seen. The reader is built on the others.
- *Reader:* sees the reply and, from the question, only the list of allowed answers; it never works out an answer, and never sees the key or the official verdict. Blind check before any score, with the limits of the current rules, one repair at most. Compared is what was read, not only right or wrong; otherwise a misread answer that stays wrong goes unseen.

## 4. Question 2 on HELM Classic

> **Replaced on 30 December 2026 by the frozen rules in [`rules_helm.md`](rules_helm.md)** (log, D-068, D-069). What differs from this section: K speaks for these 20 kinds and three draws only, with another interval; a pass must hold without the kind that moves most and has a second part; bAbI's own noise decides whether there is a verdict.

- *Comparison:* two draws of examples are two set-ups. For every kind of question inside one benchmark: how well does the average shift of the other kinds predict its shift?
- *Test G2, one benchmark decides: bAbI*, because it has the most kinds (about 20). BBQ, LSAT and TruthfulQA are for development and are shown beside. (BBQ split into questions with and without a knowable answer is nearest to B2, but two kinds and three draws leave 2 degrees of freedom: a pass would need a K of about 4.5.)
- *The number:* K = typical error of this prediction for one change of examples, in points, from all three draws, for the average over the 38 models at hand, without the noise of the questions (which does not fall with more models, because all answer the same questions). It speaks for this table of models, not for others; leaving out one maker at a time is shown beside. Passes if K is above 2 points with its whole 90% interval, fails if it is below 2 with its whole interval, otherwise undecided.
- *Interval:* kinds times draws gives (20 − 1) × (3 − 1) = 38 degrees of freedom; chi-square, then the noise is taken off.
- *Chance of a verdict, by formula alone.* It hangs on s, the spread between questions of one kind in how much a question's average over models changes between two draws. s is not known; it is measured on the three development benchmarks.

| s, points | Pass at a true K of 3 | at 4 | Fail at a true K of 0 | at 1 | Pass likelier than not from K |
|---|---|---|---|---|---|
| 10 | 85% | over 99% | over 99% | 90% | 2.6 |
| 15 | 67% | 98% | 85% | 55% | 2.8 |
| 20 | 48% | 92% | 50% | 31% | 3.0 |
| 30 | 25% | 63% | 20% | 14% | 3.7 |

- *Weak points, said now:* with s above 20 the test could confirm but hardly refute. A few examples cannot show all 20 kinds, so K may only say that a kind gains from an example of its own. Kinds with and without one in the draw are therefore shown apart. New examples are a change of the set-up, not a revision of the questions.
- *Another way, free, only after the leaderboard test is reported:* freeze G2 for the first later update that keeps at least 20 models from 8 makers and publishes their replies to the same questions, and whose code shows a changed set-up. The rules name the boards, the kinds of question, the limit and an end date. Only the first such update counts. The function-calling leaderboard and LiveBench are where the idea came from, so this would be a new revision and not a new benchmark. The first has published no new results since December 2025.

## 5. Where the plan stops

| When | Condition | Then |
|---|---|---|
| Leaderboard test | F1 passes | G1 asks whether it holds on another benchmark |
| | F1 fails | G1 is held all the same, and the failure is named in the same sentence |
| | Undecided, too little movement, or not held | G1 is held and reported by itself |
| Check of the files, before any rule | Replies missing, models with other questions, prompts that differ by model, or no exact rule for the official verdict | The store is not used for that question |
| Check of the files, G1 | The 11 models of BIG-Bench Hard count for fewer than 4 families of equal size (families by base model; 11² divided by the sum of the squared sizes) | Described, not tested; no reader is built for a test |
| The preprint, read in full | It has our control and speaks about links | G1 is held as a replication and called one |
| Before the freeze, G2 | With s from the development benchmarks: chance to pass at a true K of 4 points, or to fail at a true K of 0, below one half | Described, not tested |
| Before the freeze, G1 | Chance of a verdict below one half, drawing families and tasks anew from the development tasks | Described, not tested |
| Blind check | Fails twice | G1 is not held |

## 6. What we expect, said now

- G1: rewording an instruction asks for no new form, so reading may matter less than on the leaderboard. No pass is the likelier result.
- G2: one opened case, update B2 of the leaderboard, gave +2.8 and −6.9 points for its two kinds; it was picked because it was large. The opened cases B0, B2 and B4 are used beside the formula for the chance of a verdict.
- Both stores hold old models. No result here speaks for models of 2026. Authors have published averages for both, so "held out" means only that we have not looked.

## 7. Order of work

1. The leaderboard test is finished and reported.
2. The preprint is read in full.
3. With the owner's yes: the file of State of What Art (405 MB, licence CDLA-Permissive-2.0) is downloaded. First only file names, columns and counts: do all models have raw replies to the same questions under the same wordings, and is the rule of the official grader given exactly? On the development tasks our copy of it is compared with the published averages; on the held-out tasks only after the freeze. Its README, `paraphrases accuracies` and `metric results` hold scores and stay closed, except to the program that compares averages. It opens the development tasks before the freeze and the held-out tasks after it, before any number of G1, and prints only whether they agree within a limit named in the rules.
4. With the owner's yes: the files of HELM Classic for the four benchmarks. First IDs only, for all 38 models: the same questions and the same examples in each draw? How many questions of each kind? Then the replies of the three development benchmarks. bAbI stays closed.
5. Reader and measures on the development tasks; then the chance of a verdict for G1 and G2; go or stop. Both reviews, rules and programs frozen and pushed.
6. Blind check, then each test once, not on the day of the freeze (the waiting day was dropped on 30 December 2026, D-071). Second program, separate check, results page.

No paid model runs, no accounts.
