# MMBench 1.0 to 1.1: what new questions do to a single model

*Opened once, on 30 December 2026. Rules, frozen first: [`rules_mmbench.md`](rules_mmbench.md). Program: `R/mmbench.R`; page written by `python/mmbench_page.py`.*

*Everything up to "What this cannot show" was written by the frozen program. The part after it was added by hand after the opening and is marked as such. Read it too: one answer file was faulty, and the misses are not shown to come from the questions being new.*

## The result

**Verdict: undecided.** The test did not decide: 1.98 points (limits 1.61 to 2.46), limit 2.

**What it says.** Nothing either way. The limits lie on both sides of 2 points, and this set is now used up.

- In the whole score, of which the added questions are 22%, that is 0.4 points.
- 134 models of 41 makers. Before the noise of the questions is taken off, the typical miss is 2.4 points; the noise is 1.4. The models themselves spread by 9.9 points (standard deviation) on the added questions.
- On average over models the miss is +0.0 points: this is not about all models moving together.
- Random control: 708 common questions dealt out as if they were new, 200 times. K squared was 0.0 on average and up to 0.8 in 95% of the draws; the test has 3.9. "Above" came out in 0 draws. More than 10, or an average further than 1 from 0, would have voided the test.
- The same with the categories of the added questions: K squared 0.3 on average. That is what the other mix of categories does by itself.

## The guards

The same test without the maker that misses most, without each group of categories, and with the common questions weighted to the categories of the added ones:

| Guard | Models | Makers | Questions | K, points (limits) |
|---|---|---|---|---|
| without the maker that misses most: vivo | 133 | 40 | 2509 to 708 | 1.9 (1.5 to 2.3) |
| without attribute reasoning | 134 | 41 | 2165 to 643 | 2.1 (1.6 to 2.7) |
| without fine perception, one object | 134 | 41 | 1890 to 607 | 2.0 (1.6 to 2.6) |
| without logic reasoning | 134 | 41 | 2308 to 601 | 2.1 (1.5 to 2.9) |
| without fine perception, several objects | 134 | 41 | 2153 to 618 | 2.2 (1.7 to 3.0) |
| without relation reasoning | 134 | 41 | 2216 to 569 | 2.2 (1.7 to 2.8) |
| without coarse perception | 134 | 41 | 1813 to 502 | 2.7 (2.3 to 3.2) |
| common questions weighted to the categories of the added | 134 | 41 | 2509 to 708 | 2.3 (1.9 to 2.8) |

## Beside, without a verdict

| What | Models | Makers | Questions | K, points (limits) |
|---|---|---|---|---|
| removed questions, old version | 132 | 41 | 2509 to 439 | 3.2 (2.7 to 4.0) |
| removed, without the school questions | 132 | 41 | 2334 to 266 | 2.1 (1.4 to 2.9) |
| whole old score to whole new score, line | 134 | 41 | 2948 to 3217 | 0.7 (0.6 to 0.9) |
| whole old score to whole new score, no link | 134 | 41 | 2948 to 3217 | 2.3 (2.1 to 2.6) |
| identical to added, no link | 134 | 41 | 2509 to 708 | 17.3 (16.8 to 18.0) |
| identical weighted to category and copies | 134 | 41 | 2509 to 708 | 1.9 (1.5 to 2.5) |
| lost questions left out | 134 | 41 | 2509 to 708 | 2.0 (1.6 to 2.5) |
| at most 1% lost | 125 | 38 | 2509 to 708 | 1.9 (1.5 to 2.5) |
| at most 5% lost | 148 | 45 | 2509 to 708 | 1.9 (1.5 to 2.3) |
| at most 10% lost | 159 | 46 | 2509 to 708 | 2.3 (1.8 to 2.9) |
| only models that answer with a letter | 97 | 30 | 2509 to 708 | 2.3 (1.8 to 3.0) |
| only models with all replies equal | 89 | 32 | 2509 to 708 | 2.1 (1.6 to 2.7) |
| only models with some replies changed | 45 | 19 | 2509 to 708 | 2.0 (1.1 to 3.2) |
| one reply per question, unrotated | 135 | 41 | 2509 to 708 | 1.4 (1.0 to 2.0) |
| letters read by the maintainers' rule | 134 | 41 | 2509 to 708 | 2.0 (1.6 to 2.5) |
| near-chance models kept | 135 | 41 | 2509 to 708 | 2.0 (1.6 to 2.6) |
| only the split dev | 134 | 41 | 950 to 273 | 2.2 (1.6 to 2.8) |
| only the split test | 134 | 41 | 1559 to 435 | 2.2 (1.7 to 2.8) |
| blocks of the same wording | 134 | 41 | 2509 to 708 | 1.5 (0.9 to 2.1) |
| categories as blocks | 134 | 41 | 2509 to 708 | not above noise (upper limit 1.7) |
| Chinese version | 131 | 40 | 2509 to 708 | 1.5 (1.2 to 2.0) |

Without each of the 20 categories K is 1.9 to 2.2; without each maker that has two models or more, 1.9 to 2.0.

| Groups of models, signed miss (foretold minus real) | Models | Points (90% limits) |
|---|---|---|
| stronger half of the makers, line from the weaker | 47 | +0.6 (-1.0 to +2.2) |
| models up to April 2024, line from those after May | 25 | -1.9 (-3.8 to +0.0) |
| ten strongest models, own maker not in the line | 10 | -0.6 |

## By kind of question

The added questions of one kind, foretold from all common questions. Few questions each, so the limits are wide.

| Kind | Added questions | Average miss | K, points (limits) |
|---|---|---|---|
| **attribute reasoning** | 65 | +0.2 | 5.2 (4.1 to 6.6) |
| **fine perception, one object** | 101 | +0.1 | 4.5 (3.3 to 6.0) |
| **logic reasoning** | 107 | +0.0 | 3.7 (2.8 to 4.8) |
| **fine perception, several objects** | 90 | +0.1 | 5.5 (4.4 to 7.0) |
| **relation reasoning** | 139 | -0.0 | 4.0 (3.2 to 5.1) |
| **coarse perception** | 206 | +0.1 | 4.9 (2.0 to 10.8) |
| action recognition | 55 | +0.5 | 9.7 (8.3 to 11.5) |
| attribute comparison | 9 | +0.3 | not above noise (upper limit 8.8) |
| attribute recognition | 22 | -0.6 | 2.7 (0.0 to 5.7) |
| celebrity recognition | 30 | +0.1 | 6.5 (4.7 to 8.5) |
| function reasoning | 27 | -0.0 | 5.1 (3.2 to 7.8) |
| future prediction | 65 | -0.1 | 3.4 (2.1 to 4.7) |
| identity reasoning | 10 | -4.2 | 4.6 (4.2 to 5.1) |
| image emotion | 30 | -0.2 | 2.3 (0.0 to 5.4) |
| image quality | 80 | -0.6 | 13.6 (6.0 to 32.7) |
| image scene | 40 | +0.1 | 7.3 (5.0 to 10.3) |
| image style | 20 | -0.4 | 3.6 (0.0 to 6.3) |
| image topic | 36 | -0.8 | 2.0 (0.9 to 3.5) |
| nature relation | 36 | -0.4 | 2.9 (0.0 to 6.1) |
| object localization | 9 | -0.9 | 4.0 (0.0 to 10.9) |
| ocr | 40 | +0.2 | 8.6 (6.4 to 11.8) |
| physical property reasoning | 28 | +0.1 | 10.4 (8.0 to 13.6) |
| physical relation | 63 | -0.5 | 9.0 (7.4 to 11.2) |
| social relation | 40 | -0.3 | 3.1 (0.9 to 5.0) |
| spatial relationship | 26 | -0.1 | 5.0 (3.0 to 7.1) |
| structuralized imagetext understanding | 42 | -1.2 | 10.6 (8.7 to 13.0) |

## How many questions separate no models

- identical: 2509 questions, no model right 2, every model right 168, average share right 77.9
- added: 708 questions, no model right 4, every model right 17, average share right 60.6
- removed: 439 questions, no model right 18, every model right 27, average share right 67.1

## What this cannot show

- Why the misses arise: the changed mix of categories, the subject of the new questions, or old questions that models had seen in training.
- Whether new questions share a picture: the files do not say. If many do, the noise is larger than what we took off, and K is smaller.
- Whether the two parts were run alike. For 90 models all replies to the common questions are equal in both files, so the old ones may be copies and only the new questions run later.
- Anything about the models left out. The rules take out every model of OpenAI, Anthropic, Google, Meta, Mistral and xAI, because too many of their replies name no option.
- Anything about noise between reruns or a changed prompt.
- Anything about other benchmarks. This is one revision, with models from makers who often build on each other's work.

---

# Added after the opening, 30 December 2026

## A fault in one answer file

The four files of one model, InternVL2_5-78B, carry no key for the test part (6,666 of 10,995 rows of version 1.0, 7,299 of 12,175 of version 1.1, English and Chinese). The frozen program therefore graded those replies as wrong. A review found this after the opening; none of our checks before it had compared the key of every file with the others (`python/mmbench_keys.py`, list in `results/mmbench_keys.csv`). In 22 further English files and 19 Chinese ones, all of version 1.1, the key differs in one question; that changes nothing visible.

With the key of the other files and the same program (`python/mmbench_corrected.py`):

| | As opened | With the right key |
|---|---|---|
| **K, the deciding number** | **1.98 (1.61 to 2.46)** | **1.98 (1.61 to 2.46)** |
| Common questions every model gets right | 168 of 2,509 | 428 |
| Added questions every model gets right | 17 of 708 | 52 |
| Removed questions every model gets right | 27 of 439 | 45 |
| K, only the split test | 2.2 | 2.1 |
| K, image topic | 2.0 | 1.2 |
| Stronger half of the makers, signed miss | +0.6 (47 models) | +0.7 (71 models) |
| Ten strongest models, signed miss | -0.6 | -0.1 |

Every other K for the whole of the added questions moves by less than 0.02. The verdict above is the one of the frozen program, and it stays undecided either way.

## Checks

- **Second program**, written from the rules alone (`python/second_mmbench.py`): K 1.98 (1.61 to 2.46), undecided, same guards.
- **Two separate checks**, each with its own reader of the replies, its own grading of the raw files and its own code for K: 1.99 (1.62 to 2.47) and 1.97 (1.60 to 2.45). Both had used each file's own key, so both repeated the fault; with the right key they give 2.00 and 1.97. The readers differ from ours in 0.05% to 0.2% of the verdicts.
- One small fault of our reader: replies that start "D. A man ..." count as unread, because "A" also stands alone. This touches models that the rules had already left out.

## How far from a decision

The result lies on our limit. The same rule would have said "above" for any limit up to 1.6 points and "below" from 2.5 points on. With 95% on both sides the upper limit is 2.4, still undecided. The rows beside the test fall on both sides (Chinese 1.5, one reply per question 1.4, without coarse perception 2.7). They support neither side.

## What lies behind it (exploratory, looked at after the opening)

- **What one sees is a miss of 2.4 points for a typical model.** In squares, about a third comes from the small number of questions, a third from the small number of different wordings, a third from the categories. Nothing measurable is common to all categories, so we see no general effect of new questions on a model.
- **We cannot say that it is because the questions are new.** The added questions (319 wordings) share only 4 wordings with the common ones (587 wordings). Old questions dealt out by whole wordings are missed by about as much, 1.7 to 1.9 points; dealt out one by one, by almost nothing, 0.2. Our two controls dealt them one by one.
- **The names of the categories stayed, the tasks inside them did not.** "Image quality" asked mostly which picture is brighter or more colourful, and now asks for the second or third in sharpness or contrast: 66% right before, 14% now. "Image scene" went from choosing a caption to choosing one of many fine labels: 95% to 55%.
- **In parts of the benchmark the miss is larger:** 3.7 to 5.5 points within the six groups of categories. Together these average out, as unrelated misses would.
- **All models together moved much more.** The new questions are 17 points harder for the average model, 15 of them within the categories. Without a line the whole score is off by 2.2 points, with one by 0.7. That a line does this is known (Recht et al. 2019; Miller et al. 2021).
- **For people who compare totals:** the same model gets on average 2.2 points less on version 1.1 than on 1.0. The order of the models hardly changes (rank correlation 0.996), and 78% of the questions are the same.

## What may not be said with this test

- That new questions can or cannot stand in for old ones, or that the test nearly passed or nearly failed.
- That about 2 points hold in general, or for the makers who were left out.
- Anything about old questions having been seen in training. The row for older models includes 0 and shrinks to -1.2 when models of like score are compared.
