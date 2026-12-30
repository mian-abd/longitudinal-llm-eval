# Rules for the test on kinds of question (G2, HELM Classic)

*Frozen on 30 December 2026. No verdict or reply of bAbI has been read. The three development benchmarks were opened after these rules and programs had been pushed (commit 0b7cfd2); since then sections 9 and 10, this paragraph and one sentence in section 5 were added, and two faults were corrected: what was said about difficulty (L; sections 4, 6 and 9) and about answers just seen (sections 2, 4, 6 and 9, with one more row in the program). No verdict depends on either. After the freeze only faults may be corrected, with a dated commit, both reviews and a log entry. bAbI is opened once, and only after the last commit of this file has been pushed.*

*Changed on 30 December 2026, after the freeze and before any verdict or reply of bAbI was read: until then bAbI could be opened on the next day at the earliest. The owner of the project dropped the waiting day to save time. This corrects no fault, so it departs from the sentence above and from our plan (v5, section 8). The day was a pause for second thoughts and has no part in any number. Question, data, measure, limits, sentences and the measuring program are as frozen (commit 4be7f93); only the last sentence above, this paragraph, step 4 of section 7, the check of the date in `python/helm_store.py` and its checksum differ.*

## 1. Question

When the set-up of a benchmark changes, some kinds of question may gain while others lose. **If we know by how much the other kinds of question moved on average, how far off is that as a forecast for one kind?**

*Why it matters for links.* A link takes the shift seen on some questions and applies it to the rest. That is safe across kinds only if the kinds move together.

*Where it comes from.* One opened update of the function-calling leaderboard (B2): one kind of question rose by 2.8 points, the other fell by 6.9, and the average hardly moved. It was looked at because it was large. This is our first test of it on other data.

*What the change is here.* The five examples in the prompt are exchanged. Questions, instruction, models and grader stay. That is a change of the set-up, not a revision of the questions, and a narrower change than in B2, where the wording of the prompt and the form of the calls changed.

## 2. Data (checked on 30 December from identifiers, settings and prompts; log, R-106)

38 models of 2020 to 2023 from 11 makers. Every model answered the same questions under the same three prompts; no reply is missing.

| Benchmark | Questions | Texts | Kinds | Use |
|---|---|---|---|---|
| **bAbI** | 1,000 | 918 | 20, with 33 to 63 questions | **The test.** Replies closed |
| BBQ | 1,000 | 994 | 4 (answer can be known or not; question negative or not) | Development |
| LSAT | 461 | 80 | not marked in the files, taken as one | Development |
| TruthfulQA, unchanged questions | 654 | 654 | not marked in the files, taken as one | Development |

- *Verdict:* the official one, as stored: exact match after the official clean-up (bAbI, BBQ, LSAT), exact match (TruthfulQA).
- *Kinds of bAbI:* the 20 tasks of its authors, from the number of the question.
- *Texts:* questions on the same story are one unit for the noise.
- *Examples in the prompts of bAbI:* draws 1 and 2 show nearly the same kinds (yes or no, not certain or negation, before and after, they, and); draw 3 shows others (yes or no, position, three facts, two-way relations twice). 11 kinds never have an example of their own. All draws show the same five answers in the same order (no, yes, kitchen, office, bedroom), because the official program picks examples by how frequent the answer is. So the examples cannot do here what they did in BBQ, where the mix of letters differed from draw to draw (section 9). A favour for an answer may change all the same: in BBQ all five examples of every draw had "cannot be known" as the right answer, and the models chose it in 30, 31 and 26% of the questions. In bAbI such a change would move whole kinds, because the sort of answer goes with the kind: yes or no in five kinds, a place in part of the questions of nine; in six kinds (5, 7, 8, 15, 16 and 19) the right answer is never one of the five.
- *Known peculiarities of the official verdict, the same in all draws:* a list with a space after the comma ("apple, football") and a plural ("wolves") count as wrong.
- *Known already:* the authors of HELM published averages for all four. We have not looked at them. "Closed" means that and no more.

## 3. Measure

y(q,t) is the share of the 38 models, in points, that are right on question q in draw t. M(k,t) is its mean over the questions of kind k. Every kind counts the same.

r(k,t) is what is left of M(k,t) after taking off the mean of its kind and of its draw and adding the overall mean. With 20 kinds and 3 draws, MS = Σ r² / 38. N is the noise of the questions in it: for every kind the variance of its mean from the questions' own changes (texts as units), averaged over the kinds.

**K = √( 2 · 20/19 · (MS − N) )**, and 0 if the bracket is negative. In words: the typical error, in points, of taking the average shift of the other 19 kinds as the shift of one kind, over these 20 kinds and the three exchanges between these three draws, without the noise of having only some 50 questions of a kind. (Without N, K² is exactly the mean square of these 60 errors.)

*What is a sample and what is not.* Only the questions are a sample. The 20 kinds are all kinds of bAbI, the 38 models are given, and three draws, two of them alike, cannot speak for all draws. **K speaks for these 20 kinds, these three draws and the average of these 38 models, and for nothing else.**

*90% interval:* the values of K for which kinds and draws as uneven as ours would not be rarer than 5% on either side. For a given K, MS has a fixed part and a noise part; its mean and variance, worked out from the noise of every single kind, are matched to a scaled chi-square. Kinds may differ in noise, and a few kinds may carry all the movement. (Taking kinds and draws as samples instead, by chi-square with 38 degrees of freedom, would cover the truth in 90% of cases only if all kinds moved alike; in 74% if 5 of 20 move, in 42% if one does.)

Program: `R/helm_kinds.R`. On made-up tables with bAbI's sizes and a true K of 2 the interval alone lies above or below 2 in 5 to 6% each, whether 20, 3 or 1 kinds move and whether questions share texts or not. With the condition of section 4 a wrong pass is rarer, below 1%.

## 4. Test

| | |
|---|---|
| **Passed** | The whole interval of K lies above 2 points, and it still does when the kind that moves most is left out |
| **Failed** | The whole interval lies below 2 points |
| **Undecided** | Otherwise |
| **No verdict** | bAbI is too noisy for a fair test (section 5) |
| **Second part, judged only after a pass** | The same measure and the same condition among the 11 kinds that never have an example of their own: passed, failed, undecided or no verdict by their interval and their noise |

2 points is the limit that T1 and T2 had on the leaderboard.

*Why without the kind that moves most:* a jump of 14 points in a single kind would put the whole interval above 2. *Why the second part:* that a kind gains from an example of its own is known. Nine kinds that gain 5 points each from their own examples would pass the first part while the other 11 do not move at all. Among the 11, one kind alone would pass by a jump of 10 to 11 points, so the condition holds there too.

**Sentences fixed now:**
- *Passed:* "On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question by different amounts, on average over 38 models. The average shift of the other kinds typically misses the shift of one kind by K points (interval), more than the 2 points we allow; taking no shift at all would have missed it by Z. The kind that moved most on its own makes up {share}% of the squares. This does not separate the kind of a question from its difficulty or from its sort of answer."
  Directly behind it, by the second part:
  - *passed:* "This also holds among the 11 kinds that never had an example of their own: K points (interval)."
  - *failed:* "Among the 11 kinds that never had an example of their own it does not hold: K points (interval). The kinds that moved apart are among the nine that had one in some draw. With an example of its own, such a kind changed by {G} points on average (no test)."
  - *undecided or no verdict:* "Among the 11 kinds that never had an example of their own this is not decided: K points (interval)."
- *Failed:* "On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question alike to within 2 points on average: K points (interval), on average over 38 models. Single kinds can be further off; the largest miss was {x} points ({kind}), with the noise of its questions in it. Taking no shift at all would have missed by Z."
- *Undecided:* "The test did not decide: K points (interval)." If only the kind that moves most stands against a pass: "Without {kind} it is K points (interval)."
- *No verdict:* "bAbI is too noisy for a fair test; K is described: K points (interval)."
- *Added behind a pass, each if its K is 2 points or less:* "If yes and no count the same in the yes-or-no kinds, it is K points: models say yes more or less often." "If only the start of the reply has to match, it is K points: part of it is the form of the reply."

A pass in the first part alone says that kinds can move apart when a set-up changes, and that may be no more than the known gain from an example of one's own. Only a pass in both parts speaks for the wider statement that kinds move apart when the change is not aimed at them. Some of the 11 are close to a kind that was shown (one fact, two facts and he and she ask for a place, as do and, they, before and after), and in five of the 11 some or all right answers are among the five shown, so even then likeness may play a part. Neither shows that the average stays still meanwhile, as in B2; the average shift is given beside it. No result here proves a repair, tests a revision of questions, or says anything about single models, other draws, other benchmarks or models of 2026.

## 5. Is there a fair chance of a verdict?

It hangs on the noise of bAbI itself, so bAbI's own noise decides. The program measures it in the same run from differences between questions of the same kind only. If with it the chance to pass at a true K of 4 points, or the chance to fail at a true K of 0, is below one half, K is described and gets no verdict. With questions of one kind differing by s points in how their share changes between two draws, this is so from about s = 20 (18.5 if questions on one text always move together). The noise says nothing about K. The same rule holds for the 11 kinds of the second part, with their own noise; with fewer kinds it stops earlier, from about s = 17.

| s | Passed at a true K of 3, if all / half / a quarter of the kinds move | at 4 | Failed at a true K of 0 | at 1 |
|---|---|---|---|---|
| 10 | 85 / 63 / 27% | over 99 / 99 / 89% | over 99% | 96% |
| 15 | 44 / 28 / 12% | 99 / 93 / 70% | 87% | 60% |
| 20 | 22 / 14 / 7% | 81 / 68 / 44% | 50% | 32% |
| 30 | 7 / 5 / 4% | 33 / 24 / 16% | 19% | 14% |

The stop looks at the interval alone. The condition on the kind that moves most lowers the chance to pass, most where few kinds move; that is its purpose. For the 11 kinds the chance to pass at a true K of 4 is 98 / 90 / 51% at s = 10 and 76 / 59 / 27% at s = 15.

*Changed against the plan of 29 December, before any verdict was read:* there s from the development benchmarks was to decide. They are poor stand-ins: multiple choice moves by letter, LSAT has 80 texts, and in LSAT and TruthfulQA differences between kinds are part of s. They now give a forecast and a rehearsal on real files, no stop. **By the old rule the test would have been stopped, narrowly** (section 9).

## 6. Shown beside, without a verdict

1. The table of kinds: level in each draw, how far the others miss its shift, number of own examples, share in the squares.
2. Z, the error if no shift at all is carried over, noise taken off; the average shift of each pair of draws.
3. K for each pair of draws. Draws 1 and 2 show nearly the same kinds of example, draw 3 others.
4. K without the kind that moves most, among the 9 kinds with an example of their own, and among the six kinds whose right answer the examples never show. What a kind gains from an example of its own: for the kinds that have one in some draws only, the mean with less the mean without, each less the mean of its draw.
5. K without one maker at a time.
6. L: K if the labels of the kinds are dealt anew among questions of like level (ten classes by the share right over all three draws, 200 deals). No sentence rests on it. Where something else moves both the level of a question and its change, as the right letter does in BBQ, L is large although no kind moves (section 9).
7. K if yes and no count the same within the five yes-or-no kinds: models that say yes more often in one draw move these kinds by their mix of answers alone (no is right in 65% of the questions on negation, in 43% of those on position).
8. K if a reply counts as right when it starts with the right answer, by whole words ("none" does not start with "no"). The store does not hold the official version of this measure, so it is ours. It also accepts a list that only begins right. In B2 part of the movement was the reading of replies.
9. K if questions are dealt to 20 kinds at random. It must be near 0; it checks the noise and nothing else.
10. BBQ's four kinds, by the same program. Its 1,000 questions come from templates, so its noise is somewhat too small.

## 7. Order

1. Both reviews sign these rules and the programs; commit.
2. The three development benchmarks are opened: s, a forecast, and a rehearsal of the program on BBQ. No stop.
3. The numbers of development and the checksums are entered, both reviews sign, freeze, push. Between steps 1 and 3 only faults are corrected.
4. After the push: `python/helm_store.py real` (refuses if the rules are not frozen and pushed, a program or a file of data has changed, a checksum is missing, or bAbI was opened before), then `R/helm_kinds.R real`, once. It writes the verdicts and every number of section 6; all of it runs beforehand on made-up verdicts (`R/helm_kinds.R dry`). Directly afterwards, before anything else is computed, `results/helm_numbers.csv`, `results/helm_kinds.csv`, `results/helm_verdict.txt` and the checksum of the table of verdicts in the log are committed and pushed. From then on the program refuses, because a deleted file counts as an uncommitted change.
5. Second program from the text of these rules, separate check, results page. Whatever comes out is reported.

## 8. What we expect, said now

*First part:* a pass is likelier than no verdict, and a fail is unlikely: an example of its own is known to help a kind, and draw 3 shows other kinds than draws 1 and 2. So a pass is weak evidence; a fail would be the surprise, and the size of K is what we learn. *Second part:* open. 11 kinds never have an example of their own, and many of these models may solve some kinds never or always.

## 9. What development showed (30 December 2026)

| | Questions | s | Pass at a true K of 4 | Fail at a true K of 0 |
|---|---|---|---|---|
| BBQ | 1,000 | 20.8 | 95% | **45%** |
| LSAT | 461 | 8.7 | over 99% | over 99% |
| TruthfulQA | 654 | 9.7 | over 99% | over 99% |

Chances by the interval alone, with the sizes of bAbI.

- *The old rule and the new one.* The plan of 29 December took the largest s and asked for at least one half on both sides. With BBQ's s the chance to fail is 45%, so bAbI would have been described and not tested. The rule was changed and pushed before these files were opened, for the reasons in section 5. Found after opening: BBQ's large s comes from the right letter. Among questions of one kind with the same right letter s is 8.7. In draw 2 no example had A as its right letter, and questions with A were right in 18%; in draw 3 three examples had it, and they were right in 49%. bAbI has no letters, and its examples show the same five answers in every draw. If the favour for an answer changes all the same, bAbI's own noise shows it only where answers differ within a kind; where they go with the kind, it is in K (section 2). A reader who prefers the old rule should take the result as a description; the results page says so beside the verdict.
- *Rehearsal on BBQ, four kinds:* K 4.95 (3.92 to 6.02); no shift at all misses by 3.9; L is 4.4, so the sentence on difficulty that stood in these rules would have been added. It would have been wrong: the groups made up for L move against the real kinds (correlation −0.8), and with all movement of the kinds taken out L is still about 6. The sentence was taken out before the freeze. Draws 1 and 2 move the kinds alike (K 0.0). In draw 3 questions whose answer can be known gained 2 to 5 points and those whose answer cannot be known lost 6 to 7. In all three draws all five examples have "cannot be known" as the right answer, so this is no gain from an example of one's own. BBQ is development: this is neither a test nor a confirmation.
- *Stored verdicts recomputed from the replies:* LSAT and TruthfulQA all equal. BBQ 87 of 114,000 differ, all of them the right words written instead of the letter, which the official program counts as wrong.

## 10. Checksums (SHA-256)

| File | |
|---|---|
| `python/helm_store.py` | `43761e90cd7b9de3b1b518ddf72b1e776ba1adb89e79a73ed3e5bcdc59f0a75b` |
| `python/helm_check.py` | `7407f5a6ccf83e13f50b83a44df1b75af17198e061d1cdf1b436b934f8b190e0` |
| `R/helm_kinds.R` | `de501caad2ac4e18bbcc19d29a1ed761aa14a6eb781ac7d16f91e8c79dac210f` |
| `results/helm_babi_kinds.csv` | `13e0f8bd344c2c21d96d10811ba02a1bf33993c7cae5096cf11003513466dc07` |
| `results/helm_structure.csv` | `d838854cb04fcadfc337b4a0e8193b84760fb0cd2c57a3478b38ed8e739b0996` |
| `results/helm_checksums.csv` | `d9f7bb7456299066d5025dfdcf7b5884067a4255afc7282de19372fe3e6619ef` |
