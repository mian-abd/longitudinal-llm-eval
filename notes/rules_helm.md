# Rules for the test on kinds of question (G2, HELM Classic)

*Draft of 30 December 2026. No verdict of any of the four benchmarks has been read. After the freeze only faults may be corrected, with a dated commit, both reviews and a log entry. bAbI may be opened on the day after the last commit of this file at the earliest, and once.*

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
- *Examples in the prompts of bAbI:* draws 1 and 2 show nearly the same kinds (yes or no, not certain or negation, before and after, they, and); draw 3 shows others (yes or no, position, three facts, two-way relations twice). 11 kinds never have an example of their own. All draws show the same five answers in the same order (no, yes, kitchen, office, bedroom), because the official program picks examples by how frequent the answer is. So a favour for an answer just seen is much the same in all draws, but how often a model says yes may still change.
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
- *Passed:* "On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question by different amounts, on average over 38 models. The average shift of the other kinds typically misses the shift of one kind by K points (interval), more than the 2 points we allow; taking no shift at all would have missed it by Z. The kind that moved most on its own makes up {share}% of the squares. Groups of mixed kinds with the same difficulty move apart by L points."
  Directly behind it, by the second part:
  - *passed:* "This also holds among the 11 kinds that never had an example of their own: K points (interval)."
  - *failed:* "Among the 11 kinds that never had an example of their own it does not hold: K points (interval). The kinds that moved apart are among the nine that had one in some draw. With an example of its own, such a kind changed by {G} points on average (no test)."
  - *undecided or no verdict:* "Among the 11 kinds that never had an example of their own this is not decided: K points (interval)."
- *Failed:* "On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question alike to within 2 points on average: K points (interval), on average over 38 models. Single kinds can be further off; the largest miss was {x} points ({kind}), with the noise of its questions in it. Taking no shift at all would have missed by Z."
- *Undecided:* "The test did not decide: K points (interval)." If only the kind that moves most stands against a pass: "Without {kind} it is K points (interval)."
- *No verdict:* "bAbI is too noisy for a fair test; K is described: K points (interval)."
- *Added behind a pass, each if its K is 2 points or less:* "If yes and no count the same in the yes-or-no kinds, it is K points: models say yes more or less often." "If only the start of the reply has to match, it is K points: part of it is the form of the reply." *And if L² is at least half of K²:* "At least half of the squares come with difficulty, not with kind."

A pass in the first part alone says that kinds can move apart when a set-up changes, and that may be no more than the known gain from an example of one's own. Only a pass in both parts speaks for the wider statement that kinds move apart when the change is not aimed at them. Some of the 11 are close to a kind that was shown (one fact, two facts and he and she ask for a place, as do and, they, before and after), so even then likeness may play a part. Neither shows that the average stays still meanwhile, as in B2; the average shift is given beside it. No result here proves a repair, tests a revision of questions, or says anything about single models, other draws, other benchmarks or models of 2026.

## 5. Is there a fair chance of a verdict?

It hangs on the noise of bAbI itself, so bAbI's own noise decides. The program measures it in the same run from differences between questions of the same kind only. If with it the chance to pass at a true K of 4 points, or the chance to fail at a true K of 0, is below one half, K is described and gets no verdict. With questions of one kind differing by s points in how their share changes between two draws, this is so from about s = 20 (18.5 if questions on one text always move together). The noise says nothing about K. The same rule holds for the 11 kinds of the second part, with their own noise; with fewer kinds it stops earlier, from about s = 17.

| s | Passed at a true K of 3, if all / half / a quarter of the kinds move | at 4 | Failed at a true K of 0 | at 1 |
|---|---|---|---|---|
| 10 | 85 / 63 / 27% | over 99 / 99 / 89% | over 99% | 96% |
| 15 | 44 / 28 / 12% | 99 / 93 / 70% | 87% | 60% |
| 20 | 22 / 14 / 7% | 81 / 68 / 44% | 50% | 32% |
| 30 | 7 / 5 / 4% | 33 / 24 / 16% | 19% | 14% |

The stop looks at the interval alone. The condition on the kind that moves most lowers the chance to pass, most where few kinds move; that is its purpose. For the 11 kinds the chance to pass at a true K of 4 is 98 / 90 / 51% at s = 10 and 76 / 59 / 27% at s = 15.

*Changed against the plan of 29 December, before any verdict was read:* there s from the development benchmarks was to decide. They are poor stand-ins: multiple choice moves by letter, LSAT has 80 texts, and in LSAT and TruthfulQA differences between kinds are part of s. They now give a forecast and a rehearsal on real files, no stop.

## 6. Shown beside, without a verdict

1. The table of kinds: level in each draw, how far the others miss its shift, number of own examples, share in the squares.
2. Z, the error if no shift at all is carried over, noise taken off; the average shift of each pair of draws.
3. K for each pair of draws. Draws 1 and 2 show nearly the same kinds of example, draw 3 others.
4. K without the kind that moves most, and among the 9 kinds with an example of their own. What a kind gains from an example of its own: for the kinds that have one in some draws only, the mean with less the mean without, each less the mean of its draw.
5. K without one maker at a time.
6. L: K if the labels of the kinds are dealt anew among questions of like level (ten classes by the share right over all three draws, 200 deals). This is how far sets of the same difficulty, but of mixed kinds, move apart. It is a little too high, because some questions keep their own kind.
7. K if yes and no count the same within the five yes-or-no kinds: models that say yes more often in one draw move these kinds by their mix of answers alone (no is right in 65% of the questions on negation, in 43% of those on position).
8. K if a reply counts as right when it starts with the right answer, by whole words ("none" does not start with "no"). The store does not hold the official version of this measure, so it is ours. It also accepts a list that only begins right. In B2 part of the movement was the reading of replies.
9. K if questions are dealt to 20 kinds at random. It must be near 0; it checks the noise and nothing else.
10. BBQ's four kinds, by the same program. Its 1,000 questions come from templates, so its noise is somewhat too small.

## 7. Order

1. Both reviews sign these rules and the programs; commit.
2. The three development benchmarks are opened: s, a forecast, and a rehearsal of the program on BBQ. No stop.
3. The numbers of development and the checksums are entered, both reviews sign, freeze, push. Between steps 1 and 3 only faults are corrected.
4. Not on that day: `python/helm_store.py real` (refuses if the rules are not frozen and pushed, were changed that day, a program or a file of data has changed, a checksum is missing, or bAbI was opened before), then `R/helm_kinds.R real`, once. It writes the verdicts and every number of section 6; all of it runs beforehand on made-up verdicts (`R/helm_kinds.R dry`). Directly afterwards, before anything else is computed, `results/helm_numbers.csv`, `results/helm_kinds.csv`, `results/helm_verdict.txt` and the checksum of the table of verdicts in the log are committed and pushed. From then on the program refuses, because a deleted file counts as an uncommitted change.
5. Second program from the text of these rules, separate check, results page. Whatever comes out is reported.

## 8. What we expect, said now

*First part:* a pass is likelier than no verdict, and a fail is unlikely: an example of its own is known to help a kind, and draw 3 shows other kinds than draws 1 and 2. So a pass is weak evidence; a fail would be the surprise, and the size of K is what we learn. *Second part:* open. 11 kinds never have an example of their own, and many of these models may solve some kinds never or always.
