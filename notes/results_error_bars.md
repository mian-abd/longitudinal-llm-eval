# How far does one model move when a benchmark is revised, and does the usual error bar say so?

*30 December 2026. **Exploratory: everything here was looked at after the data had been opened. It is a description and no test.** Programs: `R/error_bars.R` (83 comparisons, `results/error_bars.csv`; controls, `results/error_bars_controls.csv`), `R/floor.R` (`results/floor.csv`), `R/updates_points.R` (`results/updates_points.csv`), `R/one_scale.R` (`results/one_scale.csv`), charts `R/figures_paper.R` (the first versions: `R/figures_error_bars.R`).*

## The question

A benchmark score often comes with an error bar computed from the number of questions. It is meant to say how the model would do on other questions of the same sort. When a benchmark is revised, other questions really come, or the same ones are asked in another way. So revisions let us look: how far does one model move, and does the bar say so?

The forecast for a model is a line through the models of all *other* makers. What moves all models alike (harder questions, for example) is therefore already taken out. What is left is how far this one model lies from its forecast.

**The number we use: the typical miss divided by what the textbook formula expects.** 1 means as large as expected, 2 means twice as large.

**Added on 30 December 2026:** a frozen test of one point of this page, on HellaSwag, came out above its limit: [`results_hellaswag.md`](results_hellaswag.md). Its numbers are not among the 83 comparisons here.

## 1. One leaderboard, seven updates

This is the fairest look we have: the models answered nearly the same questions again, three times under a changed prompt or other settings and six times without such a change.

![Whole scores on the function-calling leaderboard: K in points, with its range over makers](../figures/updates.png)

*The chart shows the miss beyond the noise of the questions in points (second table below); red crosses: without the maker that misses most. The first table sets the miss against the textbook formula.*

| | Comparisons | Miss over expected error | Without the maker that misses most | Models outside their 95% bar |
|---|---|---|---|---|
| Prompt or settings changed | 3 | 1.6, 3.1 and 3.5 | 1.3 to 2.4 | 34 of 103 |
| Not changed | 6 | 0.3 to 1.2 | 0.2 to 0.5 | 7 of 294 |

- **Two updates carry their own control.** Some models did not meet the change. Those that met it missed 3.9 times as much in December 2024 (90% limits 1.3 to 12) and 4.4 times as much in August 2025 (2.7 to 7.4), compared with the textbook error in both groups.
- *August 2024* is weak: 3.1 (0.7 to 13), 1.3 without one maker, 5 of 34 models outside their 95% bar, and no control. In December 2024 it is 22 of 38 models, in August 2025 7 of 31.
- *Why the unchanged updates lie below 1:* the formula counts a question asked twice as two new questions. **Held against noise that knows which questions are shared, the contrast is weaker:** 2.6 to 5.2 times for the changed updates, 1.1 to 3.4 for the unchanged ones. The 3.4 (December 2025, when nothing was changed) rests mostly on one maker. So single models move somewhat even when nothing was changed, and in general more when the prompt was.

**The same updates in points** (`results/updates_points.csv`; how far one model typically lies from its forecast, beyond the noise of the questions; range over makers):

| Update | Models, makers | Typical miss | Without the maker that misses most |
|---|---|---|---|
| August 2024, changed | 34, 12 | 4.9 (2.1 to 12.9) | 1.5 |
| December 2024, changed | 38, 11 | 3.6 (2.0 to 6.8) | 2.3 |
| December 2024, models that did not meet the change | 20, 6 | 0.9 (−0.1 to 2.9) | 0.3 |
| August 2025, changed | 31, 9 | 1.5 (0.9 to 2.6) | 1.2 |
| August 2025, models that did not meet the change | 21, 9 | 0.2 (−0.3 to 1.6) | −0.2 |
| Four other updates, not changed | 37 to 81, 8 to 14 | 0.1, 0.3, 0.6 and 1.2 | −0.1 to 0.3 |

A minus sign means less than the noise of the questions. In points the contrast with the controls is as large as in the ratio: 3.7 against 0.9 points in December 2024 (3.9 times, 90% limits 1.3 to 12) and 1.6 against 0.4 in August 2025 (4.3 times, 2.7 to 6.8), noise included.

**On averages, the same leaderboard is not the rule.** There a changed prompt moved the average of all models by less than 1 point, three times. Elsewhere averages did move on identical questions: by 2.5 points (134 open models) and 4.2 points (142 models) from the first Open LLM Leaderboard to the second, by 0.7, 2.8 and 3.5 points between three draws of examples on bAbI, and by 7.9 points between two places on GSM8K, where a known fault plays a part. Whether an average moves cannot be said beforehand.

## 2. All comparisons

![All 83 comparisons](../figures/all_comparisons.png)

| What was compared | Comparisons | Miss over expected error |
|---|---|---|
| Control: one set of questions, dealt into two halves at random | 3 | 0.7 to 0.9 |
| Same questions asked again, same set-up | 7 | 0.2 to 1.2 |
| Whole score, same prompt and settings | 17 | 0.2 to 1.2 |
| Whole score, prompt or settings changed | 5 | 1.6 to 3.6 |
| Same questions, other prompt or examples | 25 | 0.4 to 13, middle 1.6 |
| Only the questions that were taken out | 7 | 0.7 to 2.5 |
| Only the questions that were added | 5 | 1.2 to 2.2 |
| MMLU-Pro, one run: from the MMLU questions to those of other sources | 2 | 3.1 and 4.1 |
| Only the questions that were corrected or reworded | 12 | 0.9 to 8 |

**The rows on whole scores are no fair contrast by themselves.** In six of the 17 the old answers were used again or only graded again, so the shared questions could not move (crosses). In two of the five, MMLU to MMLU-Pro, nearly all questions changed as well. In points the two rows overlap: the miss beyond the noise of the questions is at most 2.1 in the 17 and 1.5 to 4.9 in the five. That is why section 1 comes first.

## 3. Questions from another source

In MMLU-Pro the same prompt and the same run gave the answers to the questions taken from MMLU and to 5,222 questions of other sources (a STEM website, TheoremQA, SciBench).

- Textbook 95% bars around the forecast from the MMLU questions held the real result for **34%** of 134 open models and **44%** of 140 chat models, every line of base models counting the same. Counted by maker it is 38% and 43%, and with every model counting the same 52% and 41%.
- With the same questions dealt at random it is 98 to 99%.

**More questions do not repair it.**

![Typical miss by number of questions](../figures/floor.png)

For forecasting one model on questions of other sources, more questions *from the same sources* help only down to a floor: 2.9 and 2.1 points in MMLU-Pro. (Related, for rankings on HELM: Perlitz et al. 2024 found that a fraction of the questions gives a similar ranking of models, while another set of tasks would likely change it.) The textbook error goes on shrinking (0.7 points there, a bar of ±1.4). On CIFAR-10.1, whose pictures were collected by the recipe of the old ones, the miss goes on falling as the formula says, up to its 2,000 pictures.

**It need not be another source.** Inside MMLU, one benchmark in one run, about half of the twelve pairs of its official groups of subjects forecast each other no better (`R/mmlu_groups.R`, `results/mmlu_groups.csv`; the miss beyond the noise of the questions, in points):

| From, to | 134 open models | 140 chat models |
|---|---|---|
| Science and mathematics to humanities, and back | 3.2 and 2.9 | 2.8 and 2.8 |
| All twelve pairs of groups | 0.9 to 4.3 | 0.5 to 2.8 |
| The 57 subjects dealt into two halves | 1.5 | 1.3 |
| The questions dealt into two halves | 0 | 0.2 |
| *For comparison: MMLU-Pro, other sources* | *2.9* | *2.1* |

So what counts seems to be the kind of question, and a broad mix of kinds averages much of it out. Whether the source adds anything of its own we cannot tell.

Mixing several sources in the old part helped a little (4.6 to 3.6 points on average with the same number of questions), and not more than the best single source.

## 4. One scale for all of it

*Added on 30 December 2026. Typical miss for one model in points of the second set of questions, beyond the noise of the questions, with the range over makers; and the share of results inside the usual 95% bar, counted twice: every maker the same, and every model the same (`R/one_scale.R`, `results/one_scale.csv`). Exploratory, except where a frozen test is named.*

| From, to | Models | Typical miss | Inside, by maker | Inside, by model |
|---|---|---|---|---|
| MMLU-Pro, random halves (400 draws) | 134; 140 | 0; 0 | 98%; 98% | 98%; 99% |
| MMLU-Pro, questions from MMLU to those of other sources | 134; 140 | 3.0 (2.3 to 4.2); 2.2 (2.0 to 2.6) | 38%; 43% | 52%; 41% |
| MMLU, science to humanities | 134; 140 | 3.2 (2.1 to 5.0); 2.8 (2.1 to 3.9) | 44%; 53% | 35%; 66% |
| HellaSwag, ActivityNet to WikiHow (frozen: above 1.5, narrowly) | 355 | 1.90 (1.57 to 2.35) | 84% | 69% |
| HellaSwag, WikiHow to ActivityNet (beside) | 355 | 1.25 (1.05 to 1.52) | 83% | 65% |
| MMBench, common to added questions (frozen: undecided at 2) | 134 | 1.98 (1.61 to 2.46) | 90% | 88% |
| LiveBench, kept to 50 added questions | 38 | 7.6 (4.3 to 12.8) | 95% | 92% |
| LiveCodeBench, kept questions to later months | 28 | 7.1 (2.2 to 19.7) | 87% | 79% |
| CIFAR-10 to CIFAR-10.1, collected by the old recipe, two versions | 30 | 0.6 (−0.3 to 1.5); 0.6 (−0.4 to 1.5) | 95%; 97% | 90%; 93% |
| MMLU to MMLU-Pro, whole scores: questions and set-up both changed | 134; 140 | 1.8 (1.4 to 2.5); 2.0 (1.5 to 2.8) | 47%; 50% | 54%; 48% |
| MMLU-Pro, unchanged to changed kept questions | 134; 140; 42 | 2.5 (1.2 to 4.4); 1.1 (−0.9 to 2.3); 3.0 (−1.1 to 6.4) | 90%; 93%; 96% | 88%; 96%; 95% |

- **The bar does not fail everywhere to the same degree.** Where new questions were collected by the old recipe (CIFAR-10.1, image models) it held. Its two versions share about nine pictures in ten, so this is one case, and its 12 groups are network designs, not makers. On LiveBench it held too, because with 50 new questions it is very wide.
- **Whole scores.** In the 17 comparisons with unchanged prompt and settings the bar held 89 to 100% of the results by maker (90 to 100% by model). Much of this is built in: most of these pairs share many questions, which the formula counts as two draws; in six old answers were used again; in seven the questions are few and the bar is ±4 to ±8 points. The cleanest case is CIFAR-10.1. From MMLU to MMLU-Pro, where questions and prompt changed together, it held about half. The comparisons differ in too many ways to say why.
- **How one counts matters.** With every maker counting alike HellaSwag stands at 84%, with every model at 69%. So makers with many models have more of their results outside. Shares should be read with both numbers.
- Points of different rows are points of different sets of questions; they are not a ranking of benchmarks. With a parabola instead of a line the MMLU-Pro row gives 2.9 and 2.2 points.
- For MMBench we cannot tell whether all answers come from one run.
- The last row is about single models only, and its two sets of questions also differ in subject. For averages, changed kept questions put the link off by 9 to 15 points.

## What a reader can do with it

- **Reading a leaderboard:** the bar covers more questions of the same kind, asked in the same way. It does not cover another prompt or questions of another kind or source. (Whether single models move by more than 1.5 points when another organisation asks and grades the same questions is [not settled](results_two_places.md): undecided on MMLU.)
- **Keeping a benchmark:** leave prompt and settings alone between versions, or run both. Print the score by kind of question and by source.

## What is not ours

- That scores on two versions of a test lie near a line: Recht et al. 2019, Miller et al. 2021.
- That prompts move single models far more than the number of questions suggests, and that an error bar can go on shrinking while the spread does not: Messing 2026 (arXiv 2604.11581) for judges and prompts, and many others for prompts.
- That significance on one text says little about another: Berg-Kirkpatrick et al. 2012, for older language tools.
- That the usual formula assumes questions drawn independently from one pool is said by those who recommend it (Miller 2024, arXiv 2411.00640; NIST AI 800-3, section 6.2). **They do not claim more, and the formula is not wrong.** In MMLU-Pro the questions simply came from another pool.
- That error statements hold between random halves of one collection: Cormack and Lynam 2007 ([paper](https://cormack.uwaterloo.ca/sigir07.pdf)), for 110 search systems on 249 topics. Our controls with random halves repeat this for language models; only the comparisons across a changed prompt or another pool go further.
- That a fixed set of questions and the wider pool behind it need different error bars: Ye 2026 ([2611.21266](https://arxiv.org/abs/2611.21266)), Zhou et al. 2026 ([2606.00920](https://arxiv.org/abs/2606.00920)).
- What we have not found elsewhere: the bar of a language model's score held against questions that really came with a revision.

## What may not be said

- *That the bar holds whenever nothing was changed.* For whole scores it was wide enough here. For the untouched questions alone, bars that know which questions are shared did not always hold.
- *That new questions as such move single models.* See [`results_mmbench.md`](results_mmbench.md): undecided.
- *A share of bars that hold "in general".* The unit is the revision. Only one revision, MMLU-Pro, fails clearly for other sources, and its two pools of models answered the same questions.
- *That the source matters more than the subject.* Without the MMLU questions this no longer shows (4 sources only), and inside MMLU a change of subject group does as much.
- *Why the MMLU questions differ.* Calculation and wrong keys do not explain it as far as we can see. That models had seen MMLU questions before, or that the makers of MMLU-Pro filtered them with eight models, cannot be told apart here.
- *That bars from the misses of other makers' models are a remedy.* On added questions and those of other sources they hold 94% to 100% almost by construction, they are 1.2 to 4.4 times as wide, and they need those models' answers to the new questions.

## What would test it

Done for the third point, on HellaSwag: [`results_hellaswag.md`](results_hellaswag.md). From one pool to the other single models missed by more than the limit, narrowly; the comparison inside one source had too few topics for a verdict. What is still missing is a frozen test of the second point for single models: the same questions under a changed prompt, on results nobody here has looked at.
