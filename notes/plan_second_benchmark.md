# Plan for a second benchmark (draft 2, 29 December 2026)

*Status: a plan, not rules. No replies are downloaded and no score has been looked at. It is written before the test on the function-calling leaderboard is opened ([`rules_format_frozen.md`](rules_format_frozen.md)), so that its result cannot shape it. Draft 1 rested on a store in which half of the replies we needed do not exist; both reviews found this.*

## 1. Why, and what for

Our question is what a change in a benchmark does to the scores, and what a link between old and new scores can still do. Two statements from our own data need a test on other data:

1. **Reading.** Part of the movement of single models after a change of the prompt is only whether the grader can read the reply. If so, reading stored replies again makes a link better for single models, for free.
2. **Kind of question.** The same change of the set-up shifts different kinds of question by different amounts. If so, a link through questions of one kind errs for another kind. (Exploratory so far: one case each on LiveBench and on update B2.)

**What others have shown already** (search of 29 December 2026). That much apparent sensitivity to prompts disappears under a better reader or judge: Hua et al. 2025 (arXiv 2509.01790), Lyu 2026 (2610.20639), Psychias et al. 2026 (2612.11906), Format Sensitivity Index 2026 (2607.09665), Brittlebench 2026 (2603.13285, abstract read only), and closest a preprint of about November 2026, "Prompt-Robustness Tests Mostly Measure Format Compliance" (12 models, 800 questions, 5 prompts, rules fixed in advance), which we know from a search summary only. That questions used for a link must represent the content of the whole test is in the textbooks (Klein and Jarjoura 1985). We present neither as ours.

*What we did not find:* a control with as much credit given at random; the movement left for each model with its uncertainty; how large the error from kinds of question is for language models. "Not found" is not "does not exist".

## 2. Stores

| Store | What is there | What speaks against it | Decision |
|---|---|---|---|
| **State of What Art** (Mizrahi et al. 2024) | 16 open models, 25 tasks of LMentry and BIG-Bench Hard, 175 to 240 rewordings of the instruction, graders that work by rules | Models of 2022 and 2023, only 11 of them on BIG-Bench Hard; contents of the file (405 MB) not checked | **First candidate for question 1** |
| **HELM Classic, three draws of examples** (Liang et al. 2022) | 38 models from 11 makers; the same questions three times, each time with other examples; raw replies | Models of 2020 to 2023, mostly without chat training; very short replies, so useless for question 1; no licence stated for the data | **First candidate for question 2** |
| To CoT or not to CoT (TAUR Lab 2024) | 14 models, 22 multiple-choice sets | Replies with examples exist for 10 models and 15 sets only. The authors changed prompts model by model so that replies could be read, and 52 of 308 cells have a copy from before a repair | Not for a test |
| VAR, KAF | Made to test readers | Models did not answer the same questions; some rows altered on purpose | Not for this |
| MedCalc-Bench | Two real versions | No replies published, 62 real changes (log, R-101) | No |

*Checked for HELM, from IDs only:* in nine runs of one model the test questions are the same in all three draws. In the runs for bAbI, BBQ, LSAT and TruthfulQA one draw of examples serves all kinds of question. In MMLU and RAFT every subject has its own examples, so there "the same change" does not exist and they cannot be used for question 2.

## 3. Question 1 on State of What Art

- *Comparison:* the same questions under many wordings of the same instruction. The same measure as in F1: typical movement of one model between prompts, relative to the others, without the noise of the questions.
- *Test G1:* passes if reading again at least halves the movement **and** it falls below what as much credit at random would leave. Judged only if the lower end of the official movement is above 1 point. Same form as F1, so the two can be compared but are never pooled.
- *Its bar is high:* to halve the movement, reading must cause more than three quarters of its variance.
- *Held out:* whole tasks, chosen by the kind of answer they ask for and before any score is seen. The reader is built on the others.
- *Reader:* sees question and reply, never the key or the official verdict. Blind check before any score, with the limits of the current rules, one repair at most. Compared is what was read, not only right or wrong; otherwise a misread answer that stays wrong goes unseen.

## 4. Question 2 on HELM Classic

- *Comparison:* two draws of examples are two set-ups. For every kind of question inside one benchmark: how well does the average shift of the other kinds predict its shift?
- *Test G2:* K = typical error of this prediction, in points, for the average over models, without the noise of the questions (which does not fall with more models, because all answer the same questions). Passes if K is above 2 points with its whole 90% interval, fails if below 2, otherwise undecided.
- *Weak point, said now:* bAbI has about 50 questions of each kind. Two reviews doubt that a verdict is likely. So first a table of the chance of a verdict for true errors of 1 to 6 points, with the numbers of kinds and questions the store really has.
- *Another way, free:* freeze G2 now for the next update of a public benchmark that changes its set-up and publishes all replies (the function-calling leaderboard, LiveBench). A real revision and nobody can have seen it; but it may never come.

## 5. Where the plan stops

| When | Condition | Then |
|---|---|---|
| Leaderboard test | F1 passes | G1 asks whether it holds on another benchmark |
| | F1 fails | G1 is held all the same, and the failure is named in the same sentence |
| | Undecided, too little movement, or not held | G1 is held and reported by itself |
| Check of the file, before any rule | Replies missing, models with other questions, or prompts that differ by model | The store is not used |
| The preprint, read in full | It has our control and speaks about links | G1 is dropped |
| Before the freeze | Chance of a verdict below one half | Described, not tested |
| Blind check | Fails twice | G1 is not held |

## 6. What we expect, said now

- G1: rewording an instruction asks for no new form, so reading may matter less than on the leaderboard. No pass is the likelier result.
- G2: no estimate.
- Both stores hold old models. No result here speaks for models of 2026. Authors have published averages for both, so "held out" means only that we have not looked.

## 7. Order of work

1. The leaderboard test is finished and reported.
2. The preprint is read in full.
3. With the owner's yes: the file of State of What Art (405 MB, licence CDLA-Permissive-2.0) is downloaded. First only file names, columns and counts: do all models have raw replies to the same questions under the same wordings?
4. Chance of a verdict for G1 and G2; go or stop.
5. Reader and measures on the development tasks, both reviews, rules and programs frozen and pushed.
6. Blind check, then each test once, not on the day of the freeze. Second program, separate check, results page.

No paid model runs, no accounts.
