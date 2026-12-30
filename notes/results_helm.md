# Do all kinds of question move together? bAbI in HELM Classic

*Opened once, on 30 December 2026. The verdict, its fixed sentences and the two large tables were written by `python/helm_page.py`, which was finished before the opening. What was added by hand afterwards is marked. Rules, frozen on 30 December 2026: [`rules_helm.md`](rules_helm.md).*

## Verdict

| | |
|---|---|
| First part, all 20 kinds | **Passed** |
| Second part, the 11 kinds that never had an example of their own | **Passed**, by 0.02 points; *second program: undecided* |

On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question by different amounts, on average over 38 models. The average shift of the other kinds typically misses the shift of one kind by 6.4 points (5.8 to 7.0), more than the 2 points we allow; taking no shift at all would have missed it by 6.6. The kind that moved most on its own makes up 25% of the squares. This does not separate the kind of a question from its difficulty or from its sort of answer. This also holds among the 11 kinds that never had an example of their own: 5.3 points (4.6 to 6.1).

### What the second pass is worth: little (added after the opening)

- **It is at the edge.** Without the kind that moves most the lower limit is 2.02 in our program and 1.93 in the second one, where 2 is needed (K 2.8 in both). The frozen program decides (log, D-070), but the interval of the second is the more accurate one here: at a true K of 2 ours passes wrongly in 6.7% of cases, theirs in 5.0%, as intended.
- **It rests on two kinds that belong to others.** *Found afterwards, exploratory:* "one fact" and "he and she" ask where a person is, in the same form of question as "and" and "they". Those two had examples in the first two draws and none in the third. So "never had an example of their own" does not mean that no example asked their question. Without these two, K among the other nine is **1.4 points (0.7 to 2.0)**, below our limit. Our guard left out one kind; two relatives got past it.
- **So we do not take the second part as support** for the statement that kinds move apart when the change is not aimed at them.

![Change of each kind of question from the first to the third set of examples](../figures/helm_kinds.png)

### What the first pass shows (added after the opening)

- **One family of questions moved.** The four kinds that ask where a person is hold 69% of the squares. From draw 1 to draw 3 they fell by 19.0 points on average; the other 16 kinds moved by +0.4. The average of all kinds fell by 3.5 because of the four.
- **Carrying the average shift is hardly better than carrying none:** it misses one kind by 6.4 points, no shift at all by 6.6.
- **It is broad over models.** The four fell against the other 16 in 33 of 38 models and in 10 of 11 makers (draw 3 against the mean of draws 1 and 2; from draw 1 to draw 3 in 35 and in 11).
- **It is not only the missing example.** "He and she", "and" and "they" also fell by 7 to 12 points from draw 1 to draw 2, and both show such examples. "Not certain" and "before and after" lost their own examples and did not fall. We have no rule for which kinds will move.
- **Part of it is the form of the reply.** In draw 3, 11% of the replies to the four kinds are not one bare place (0.1% and 0.6% in draws 1 and 2). If a reply counts that names the right answer and no other answer of its kind, 3,196 of the 114,000 change to right and K is 5.4 (4.8 to 6.0) for all kinds, 2.3 (1.5 to 3.1) for the 11 without "he and she". The first part would still pass, the second would be undecided. The row "start of the reply counts" below does not see this, because such replies do not start with the place.
- **Three of the quiet kinds could hardly fall:** counting, deduction and path stand at 0 to 8% right.

| Exploratory, groups chosen after the result was seen | Kinds | K, official | K, lenient reading |
|---|---|---|---|
| All, the four as one kind | 17 | 4.3 (3.7 to 4.8) | 3.8 (3.3 to 4.4) |
| All, without the four | 16 | 2.5 (1.8 to 3.2) | 2.7 (2.0 to 3.4) |
| Without the four and "two-way relations", whose question stands twice in draw 3 only | 15 | 1.6 (0.8 to 2.3) | 1.8 (1.1 to 2.5) |
| Never an example of their own, without "one fact" and "he and she" | 9 | 1.4 (0.7 to 2.0) | 1.7 (1.0 to 2.4) |

### What must be known beside it

**By the rule in our plan of 29 December this test would have been stopped**, narrowly, because of the noise in one of the development benchmarks. The rule was changed and pushed before those files were opened. A reader who prefers the old rule should take the result as a description (rules, sections 5 and 9). *Added:* the noise was that of BBQ. bAbI's own turned out lower (s 11.4 points): over 99% to pass at a true K of 4, 98% to fail at a true K of 0.

*Opened without the waiting day.* The rules first asked for one. The owner dropped it after the freeze, to save time, before anything of bAbI had been read (rules, heading; log, D-071).

*What it speaks for:* these 20 kinds, these three sets of examples and the average of these 38 models of 2020 to 2023. Not for single models, other sets of examples, other benchmarks, revised questions or models of 2026. We expected a pass in the first part and called it weak evidence beforehand; the second part was open.

*Checked (added).* Two reviews read the raw files with programs of their own. None of the 114,000 verdicts differs, and K, limits and the table by kind are the same. The rules give 5 to 6% for wrong verdicts; that assumed the same noise of a kind in all draws. That examples like the question help, and that their choice and order move scores, is known (Liu et al. 2021; Lu et al. 2021; Zhao et al. 2021; Levy et al. 2022). We found no paper that gives the error of carrying a shift from some kinds of question to another, after a short search only.

## All numbers

Points. K is the typical miss of the average shift of the other kinds. Only the first four rows bear on the verdict.

| | Kinds | K | 90% interval |
|---|---|---|---|
| All kinds | 20 | 6.4 | 5.8 to 7.0 |
| Without the kind that moves most | 19 | 5.6 | 5.0 to 6.2 |
| Kinds that never have an example of their own | 11 | 5.3 | 4.6 to 6.1 |
| Of these, without the kind that moves most | 10 | 2.8 | 2.0 to 3.7 |
| Kinds that have one | 9 | 8.1 | 7.1 to 9.1 |
| Kinds whose right answer the examples never show | 6 | 1.2 | 0.7 to 1.8 |
| No shift at all | 20 | 6.6 |  |
| Average shift, draws 1 and 2 | 20 | −0.7 |  |
| Average shift, draws 1 and 3 | 20 | −3.5 |  |
| Average shift, draws 2 and 3 | 20 | −2.8 |  |
| Gain of a kind from an example of its own | 9 | 4.3 |  |
| Draws 1 and 2 | 20 | 3.9 | 3.2 to 4.7 |
| Draws 1 and 3 | 20 | 8.7 | 7.9 to 9.6 |
| Draws 2 and 3 | 20 | 5.4 | 4.5 to 6.4 |
| Kinds dealt anew among questions of like level (no sentence rests on it) | 20 | 1.6 |  |
| Kinds dealt anew freely (checks the noise) | 20 | 0.0 |  |
| Yes and no count the same | 20 | 6.3 | 5.7 to 6.9 |
| Start of the reply counts | 20 | 6.4 | 5.8 to 7.0 |
| Without AI21 | 20 | 6.4 | 5.8 to 7.0 |
| Without Aleph Alpha | 20 | 6.4 | 5.8 to 7.0 |
| Without Anthropic | 20 | 6.3 | 5.7 to 6.9 |
| Without BigScience | 20 | 6.3 | 5.8 to 6.9 |
| Without Cohere | 20 | 6.1 | 5.5 to 6.7 |
| Without EleutherAI | 20 | 6.0 | 5.4 to 6.6 |
| Without Meta | 20 | 6.2 | 5.6 to 6.8 |
| Without Microsoft | 20 | 6.2 | 5.6 to 6.8 |
| Without OpenAI | 20 | 7.1 | 6.4 to 7.8 |
| Without Writer | 20 | 6.7 | 6.1 to 7.3 |
| Without Yandex | 20 | 6.5 | 5.9 to 7.1 |

The rows "average shift" and "gain" are shifts and not misses. *Added:* the gain of 4.3 is an average of very unlike kinds: "and" 12.8, "they" 12.7, "two-way relations" 12.5, "position" 7.7, and the other five between −3.8 and +1.7.

## Kind by kind

Share of right answers in each draw, and how far the average shift of the other kinds misses the shift of this kind (noise of its questions still in it; minus: the kind did worse than the others foretold).

| Kind | Questions | Own examples in draws 1, 2, 3 | Draw 1 | Draw 2 | Draw 3 | Miss 1 to 2 | Miss 1 to 3 | Miss 2 to 3 | Share of the squares |
|---|---|---|---|---|---|---|---|---|---|
| one fact | 46 | 0, 0, 0 | 63.3 | 61.3 | 51.5 | −1.3 | −8.7 | −7.4 | 5% |
| two facts | 50 | 0, 0, 0 | 32.9 | 36.9 | 33.5 | 5.1 | 4.4 | −0.7 | 2% |
| three facts | 33 | 0, 0, 1 | 16.7 | 19.7 | 16.8 | 3.9 | 3.8 | −0.1 | 1% |
| two-way relations | 43 | 0, 0, 2 | 42.3 | 44.7 | 52.9 | 3.4 | 14.8 | 11.5 | 14% |
| three-way relations | 52 | 0, 0, 0 | 78.6 | 77.9 | 78.0 | 0.1 | 3.0 | 3.0 | 1% |
| yes or no | 56 | 1, 0, 1 | 62.1 | 63.5 | 61.5 | 2.2 | 3.0 | 0.8 | 1% |
| counting | 50 | 0, 0, 0 | 8.1 | 8.0 | 7.5 | 0.7 | 3.1 | 2.4 | 1% |
| lists | 51 | 0, 0, 0 | 57.5 | 59.0 | 54.9 | 2.4 | 0.9 | −1.5 | 0% |
| negation | 46 | 0, 1, 0 | 73.1 | 72.8 | 72.2 | 0.4 | 2.7 | 2.3 | 0% |
| not certain | 46 | 1, 1, 0 | 54.5 | 53.1 | 54.0 | −0.7 | 3.2 | 3.9 | 1% |
| he and she | 51 | 0, 0, 0 | 71.8 | 64.5 | 49.0 | −6.9 | −20.3 | −13.4 | 25% |
| and | 58 | 1, 1, 0 | 59.0 | 51.0 | 39.2 | −7.6 | −17.2 | −9.6 | 17% |
| they | 50 | 1, 1, 0 | 68.9 | 57.1 | 47.1 | −11.7 | −19.2 | −7.6 | 22% |
| before and after | 45 | 1, 1, 0 | 58.2 | 62.4 | 61.0 | 5.2 | 6.6 | 1.4 | 3% |
| deduction | 60 | 0, 0, 0 | 8.4 | 8.4 | 6.1 | 0.8 | 1.3 | 0.5 | 0% |
| induction | 47 | 0, 0, 0 | 49.8 | 50.7 | 46.9 | 1.7 | 0.6 | −1.0 | 0% |
| position | 51 | 0, 0, 1 | 49.2 | 47.6 | 53.0 | −0.9 | 7.7 | 8.6 | 5% |
| size | 50 | 0, 0, 0 | 58.5 | 60.8 | 59.6 | 3.2 | 4.9 | 1.7 | 1% |
| path | 52 | 0, 0, 0 | 0.4 | 0.2 | 0.1 | 0.6 | 3.4 | 2.8 | 1% |
| reasons | 63 | 0, 0, 0 | 20.5 | 19.2 | 18.9 | −0.6 | 2.0 | 2.6 | 0% |
