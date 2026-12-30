# HellaSwag: from one pool of questions to another

*Opened once, on 30 December 2026. Rules, frozen first: [`rules_hellaswag.md`](rules_hellaswag.md). Programs: `python/hellaswag_store.py`, `R/hellaswag.R`; charts: `R/figures_paper.R`, `R/figures_hellaswag.R`. All rows: `results/hellaswag_numbers.csv`.*

## The result

**Verdict: above, but narrowly.** The line of all other makers, given a model's result on the 3,243 questions from ActivityNet, misses its result on the 6,799 questions from WikiHow by typically **1.90 points** beyond the noise of the questions (limits 1.57 to 2.35; with a parabola 1.89, 1.54 to 2.38). The limit was 1.5.

**What it settles.** On HellaSwag the forecast for one model fails from ActivityNet to WikiHow; random halves do not show it. **It does not settle the third condition of our working thesis** ("the connecting questions come from the same pool"). The two pools differ in more than the source: in subject, in length and in the number of topics (WikiHow has 5 effective labels). This speaks for another pool of questions, not for the source as the reason. A miss was expected even without any effect of the source; how large, we do not know. (The rules said about 1.8 points from few topics, a rough guess from MMLU's subjects. Seen from HellaSwag itself that looks too high.)

**How firm it is.** About 2 points is steady: 1.6 to 2.0 in every variant of this direction that we ran. That it is more than 1.5 is not. There are 4 makers without any one of which the lower limit falls just under 1.5 (Google, Nucleus.AI, BigScience, Wenge Research: 1.48 at the lowest; 5 makers and 1.45 with the parabola). It is also under 1.5 among base models alone (1.38), among fine-tuned models alone (1.17), with at most 250 questions of a WikiHow label (1.33), and without the questions nearly all models miss (1.45).

![Typical miss of one model between pools of questions](../figures/hellaswag.png)

- 357 models of 45 makers took part, 355 of 44 were scored. 2 were near chance and left out; 2 lie outside the range of the other makers. One file of 360 did not go with the others and had been left out before.
- Random halves of all questions, 200 draws: 0 above, 200 below, K² 0.01 on average. The stop rule did not apply.
- A high correlation hides it: over the models the two results correlate at 0.98.
- **Second program,** written from the text of the rules alone (`python/second_hellaswag.py`, `results/hellaswag_second.csv`): above; 1.90 (1.56 to 2.35), parabola 1.89 (1.54 to 2.38); 0 of 200 random halves above.
- **Two separate checks** agree with the deciding number. One went back to the raw files: all 359 models have the averages of their raw columns, and 357 agree with the leaderboard's own averages to 0.1 points. Two (`open_llama_7b`, `open_llama_7b_v2`) lie 4 points below them, probably another run; without their maker K is 1.90.

## Looked at afterwards (exploratory, `R/hellaswag_after.R`)

- **Close models swap places.** Take two models of different makers that lie 1 to 2 points apart on ActivityNet. On WikiHow about one pair in four stands the other way round (25%; 22% with makers counted alike, standard error over makers about 5). Between random parts of the same sizes it is 1 to 3%. At 2 to 3 points apart it is 14% (9%), at 3 to 5 points 5% (2%).
- **It is not a few odd models.** Without the ten largest misses K is 1.7. The largest is `google/recurrentgemma-2b-it`, 11 points lower on WikiHow than foretold; the next are around 5.
- **Fine-tuned models lean one way.** In 10 of the 12 makers with both sorts, the fine-tuned ones lie lower on WikiHow, against the forecast, than the base models, by 1.4 points on average (standard error 0.5). That is not the main part: with one shift for each sort taken out, K is still 1.9.
- **Length cannot be separated.** WikiHow endings have 32 words on average, those of ActivityNet 12. Only 179 questions a side could be matched, 300 were asked for, so the planned row is missing. Inside one source, from short to long endings or back, K is 0.6 to 0.8 for a gap of 7 to 8 words; between the pools the gap is 20, so length may be a large part.

## Beside, without a verdict (exploratory)

| Pair of question sets | Questions | K, points (limits) |
|---|---|---|
| ActivityNet to WikiHow, at most 250 questions of a label (14 effective labels) | 3,243 to 2,901 | 1.7 (1.3 to 2.1) |
| ActivityNet to WikiHow, verdicts without division by length | 3,243 to 6,799 | 1.9 (1.5 to 2.5) |
| ActivityNet to WikiHow, without the 738 questions that at most a tenth of the models get right (not blind) | 2,811 to 6,493 | 1.8 (1.5 to 2.3) |
| ActivityNet to WikiHow, base models only | 118 models | 1.8 (1.4 to 2.3) |
| ActivityNet to WikiHow, fine-tuned models only | 235 models of 13 makers | 1.8 (1.2 to 2.9) |
| WikiHow to ActivityNet | 6,799 to 3,243 | 1.2 (1.1 to 1.5) |
| Inside WikiHow, things to people | 1,409 to 1,565 | 1.3 (0.9 to 1.8) |
| Inside WikiHow, people to things | 1,565 to 1,409 | 1.2 (0.8 to 1.7) |
| Inside WikiHow, the benchmark's own two groups of topics | 3,192 to 3,607 | 1.1 (0.9 to 1.4) |
| Inside ActivityNet, some activities to others (planned second arm) | about 1,600 each | 0.2 (0.0 to 0.3) |
| Inside ActivityNet, at most 50 questions of an activity | about 1,200 each | 0.2 (up to 0.3) |

- **The planned second arm has no verdict.** ActivityNet has too few topics: 23.7 effective ones in the poorer half, 30 were asked for before counting. Between halves of its activities the miss beyond noise was 0.2 points (up to 0.3).
- **Groups of topics from one source also move single models.** Between two groups inside WikiHow it was 1.1 to 1.3 points (limits 0.7 to 1.8; their lengths were not made equal). So the source is not shown to be the reason for the 1.9.
- **The other direction would have been undecided.** 1.2 instead of 1.9 is the smaller scale: the models spread by 9.4 points on ActivityNet and by 14.4 on WikiHow, and as a share of that both are 0.13. That follows almost from the arithmetic and is no second result.

![The miss against the number of questions](../figures/hellaswag_curve.png)

- **More questions do not close the gap.** With 3,243 questions on each side a model still lies 2.1 points from its forecast, against 0.7 between random halves.

## Against the usual error bar (exploratory)

| | Miss over the textbook error | Results inside the 95% bar, every maker counting alike |
|---|---|---|
| ActivityNet to WikiHow | 1.36 (1.17 to 1.59) | 84% (69% when every model counts alike) |
| Inside ActivityNet, some activities to others | 0.61 (0.58 to 0.64) | 100% |

Between the pools the usual bar is too narrow here. Inside one pool it is wider than needed, because all models find much the same questions hard, and the textbook formula does not know that. The miss between the pools is 2.4 times its own noise. This is no fault of the formula: it was not made for questions of another pool.

## What others have shown
- Close pairs of models change order when the questions are chosen differently: Zheng and Yang 2026 ([2609.00482](https://arxiv.org/abs/2609.00482)), on five benchmarks, HellaSwag among them. They pick questions that favour no family of models. We go from one pool of questions to the other and pick nothing.
- Error statements hold between random halves of one collection: Cormack and Lynam 2007, for search systems.
- We found nobody who holds a single model's miss from one pool to the other against its error bar.

## What this cannot show
- Whether the source, the subject, the length or the few topics make the difference.
- Anything on revisions as such: HellaSwag was not revised, one run holds both pools.
- Anything on newer models. The files are from 2023 and 2024.
- K in points cannot be compared between directions or benchmarks: it grows with the spread of the models.
- Averages by source are public for some early models, so neither review was fully blind. None of that is about single models against a forecast.
