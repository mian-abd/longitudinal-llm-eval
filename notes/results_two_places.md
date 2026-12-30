# The same questions, asked, run and graded at two places

*Opened once, on 30 December 2026. Rules, frozen first: [`rules_two_places.md`](rules_two_places.md). Programs: `python/two_places_store.py`, `R/two_places.R`; charts: `R/figures_places.R`. All rows: `results/places_numbers.csv`; plain shares: `results/places_shares.csv`.*

## The result

**MMLU at two places: undecided.** The typical miss for one model is 1.8 points, but it could be anywhere from 0.7 to 5.2; the limit was 1.5. **Condition 2 ("asked, run and graded the same way") is not settled for single models.** ("Condition" is the name used in the frozen rules; we now call it an assumption.) It rests on no frozen test: for averages it failed on the function-calling leaderboard (3 of 3), for single models it stays exploratory.

| Comparison | Scored | K, points (limits) | With a parabola | Verdict |
|---|---|---|---|---|
| **M.** MMLU, HELM to the first Open LLM Leaderboard (decides) | 20 models, 10 makers | 1.79 (0.73 to 5.19) | 1.85 (0.75 to 5.42) | **undecided** |
| **R.** MMLU, repeated on the leaderboard, same version of the program (control) | 25 models, 10 makers | 0.57 (0.26 to 1.36) | 0.56 (0.26 to 1.34) | **below** |
| **G.** GSM8K, HELM to the leaderboard (second, weak) | 21 models, 10 makers | 10.6 (6.3 to 20.0) | 9.8 (5.9 to 18.2) | **above** |

K is the miss of the forecast for one model beyond the noise of the questions; the forecast is a line through the models of all other makers. It is a root mean square, so a few large misses count for much.

![Typical miss of one model in the three comparisons](../figures/places_miss.png)

- **R:** on MMLU the typical miss for one model of these ten makers, with at least 35% right, is under 1.5 points when the same organisation repeats its run with the same program. *Below, but not by much:* without Meta, 01.AI or Alibaba, or with a floor of 45%, the upper limit reaches 1.50 to 1.79 with at least one line. Six exact copies among the 33 pairs are not the reason (0.58, 0.27 to 1.33 without them). Six small models fell under the floor, and with them four makers.
- **G:** on GSM8K the forecast for one model typically misses by more than 1.5 points between the two places; both readers are strict, and one can cut replies. This was expected because of a known fault and is weak evidence.
- **M and R are not shown to differ:** on their 8 common makers the difference of the squares is 0.34 (lower limit −0.82). So nothing here says that a repeat is fine and another place is not.
- No run counted as broken under the frozen limits, although one GSM8K result fell from 81.5 to 30.0. No comparison was stopped (0 of 200 swaps above in each).
- **Second program,** written before the opening from the text of the rules alone (`python/second_places.py`, `results/places_second.csv`): the same K, limits and verdicts. Two side numbers, the common change and the correlation, differ, because it counts all models in the lines and the main program only the scored ones.
- **Two separate checks** agree. One recomputed K with its own code and the shares of all models of M and G from the fetched files. For Command R, Command R+ and Llama 2 70B our shares are those of HELM's own published statistics (largest gap in a subject 0.17 points, from the four questions left out).

## Seen after the opening (exploratory, no verdict)

**The wide range of M comes from one maker.** Cohere's two models score 3.2 and 6.2 points lower at HELM than on the leaderboard, and their forecasts miss by 3.4 and 6.3. The other 21 of the 23 models differ by at most 1.1 points between the places; the median difference of all 23 is 0.3. The next largest miss of a forecast is 1.8 points (OLMo 1.7 7B).

![Where single models land against their forecast](../figures/places_models.png)

| M without | K, straight line (limits) | | M without | K, straight line (limits) |
|---|---|---|---|---|
| Cohere | 0.49 (0.32 to 0.77) | | Google | 1.92 (0.77 to 5.70) |
| 01.AI | 1.92 (0.76 to 5.78) | | Databricks | 1.88 (0.75 to 5.62) |
| Meta | 1.93 (0.77 to 5.82) | | DeepSeek | 1.86 (0.73 to 5.62) |
| Microsoft | 1.95 (0.78 to 5.81) | | Allen Institute for AI | 1.82 (0.72 to 5.47) |
| Mistral AI | 1.90 (0.76 to 5.65) | | Alibaba | 1.91 (0.75 to 5.77) |

- This is no verdict for the other makers. Cohere was singled out after the result was seen.
- *Why these two, the test cannot say.* Several things differ at once: the maker, the provider's own service, a chat interface (known and written into the rules before the freeze), an added instruction at HELM. Qwen1.5-110B-Chat had other settings at HELM too and misses by 0.6. Replies that are no letter are not the reason (0.2% and 0.3%). The leaderboard has a second run of Command R+ in 4 bit, left out by the rules, and HELM Lite holds runs of both models on five subjects; neither was looked at. So we do not know which place is the odd one.
- One maker in ten does not say how common this is. In our trials with one such maker in ten the test stayed undecided in about half of the cases.
- The row "without HELM runs with other settings" (0.48, 0.30 to 0.79) takes out the same two models and one more. It is no second piece of evidence.

**Answers also change where the average hardly does.** Between the places the verdict changed on 6% of the questions for the median model, for the two Cohere models on 15 and 18%. In the repeats it was 1.3%, but with other models, so this is no comparison.

**R:** 22 of 25 models lie within 0.4 points of their forecast. Three miss by 1.4 to 1.7: `gemma-7b`, `zephyr-7b-gemma-v0.1` and a Llama 3 8B with a longer context.

**G:** without the runs in which more than one reply in five lacks the asked ending, K is 4.1 (2.6 to 6.9), with a parabola 3.1 (1.4 to 6.1). By the rule for both lines that row alone would be undecided. A reply without the ending counts as wrong on the leaderboard, so it follows almost from the grading that six of these eight runs fell by 13 to 52 points; the other two had only about 5% right at HELM.

**C** (another version of the program) has only 5 scored makers and is not shown, as the rules say for fewer than 6. The program printed it, and the row "base models" of R, because it counts makers before the range is applied; both are to be ignored.

The ratios to the textbook error in `results/places_bars.csv` must not be read as bars that hold or fail: the formula assumes two separate sets of questions, and here they are the same.

## Beside others' work

Takayama and Shimizu ([2611.33493](https://arxiv.org/abs/2611.33493)) used MMLU of the same two places before us, with 22 models at both, 21 of them ours. By our rules the paper's results were read only after the opening.
- They report systematic shifts of *ability* between the two places, and that what remains varies in size and direction across models and subjects. With the likeliest letter instead of probabilities the averages come much closer. They give an error for abilities, but none for the link, no forecast for a model left out and no repeats. They have no Cohere model.
- In their Figure 8a we read 21 of 22 points close to the diagonal and one well off. That must fit our 21 models, because the data are the same. The one off the line should be Mistral 7B, by elimination and by its leaderboard share: it is the only one of theirs that we had left out before the freeze (section 4 of the rules). This is our reading of a figure; they do not say which model it is. They warn in general that equal names need not mean equal weights or conditions.

## What may not be concluded

- That condition 2 is or is not needed for single models, or "not needed apart from Cohere".
- That the two places agree, or that a chat interface costs 3 to 6 points.
- That a repeat is safe in general, or that a changed version of the program moves nothing.
- Anything about one pair of models changing places: of 16 pairs that lie 1 to 2 points apart one did, and a Cohere model is in it.
