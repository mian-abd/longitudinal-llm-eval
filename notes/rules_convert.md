# Rules: a converted score with an interval, or a refusal, checked backward in time

*Written on 30 and 31 December 2026, before any error was read by date (one exception, section 2). All answers used here were opened in earlier tests. So **nothing on this page is a test**: whatever comes out is exploratory. The rules are fixed so that the outcome decides the sentence, and not the other way round.*

## 1. The question
A model has only its old score and cannot be run again. Newer models of other developers took both versions. *Does an interval built from their errors contain the old model's real new score about as often as it says?*

It can fail because the old model comes from another time than the models that make the interval.

**Not new.** The recipe is known: conformal intervals for groups (Lee, Barber and Willett). We have used nearly the same interval before: "neighbours" in [`results_error_bars.md`](results_error_bars.md), where it holds almost by construction, because developers were left out at random. Our own earlier interval for one model failed its gate (too narrow in 9 of 27 cases, log R-136). New here are the check backward in time, the rules for refusing, and one command.

## 2. What was known beforehand
- **MMBench, seen before.** [`results_mmbench.md`](results_mmbench.md) already holds a look backward in time: 25 models released up to April 2024 scored on average 1.9 points higher than the line of the models released after May 2024 foretold (90% limits 0.0 to 3.8). These 25 are among the 70 old models judged here. A shift of old models is therefore expected: a share under 80% on MMBench was partly foreseeable, and 80% or more there is no independent support. **HellaSwag is the more telling half**: no such look exists.
- Half widths of the older "neighbours" interval at 95%: 3.7 and 4.3 points from MMLU to MMLU-Pro, 4.8 on MMBench. On HellaSwag the typical error of the line (2.1 points) was known, so a 90% half width of about 3.5 could be guessed. The limit of 5 points in section 4 was chosen with the first three known.
- HellaSwag, looked at earlier without dates: fine-tuned models lie lower on WikiHow against the forecast than base models, by 1.4 points on average. Old and later models can differ in how many are fine-tuned.
- Names, dates and developers of the models were counted; the cut dates in section 4 follow from them alone.
- Refusals of single models, which need old answers only, were computed before the freeze: no old model is refused one by one on either deciding link.

## 3. The links

| Link | Old side | New side | Models, developers | Role |
|---|---|---|---|---|
| MMBench | 2,509 questions common to versions 1.0 and 1.1 | 708 added questions | 134, 41 | decides |
| HellaSwag | 3,243 questions from ActivityNet | 6,799 questions from WikiHow | 357, 45 | decides |
| MMLU to MMLU-Pro, open models | 14,042 | 12,032 | 134, 14 | shown, decides nothing |
| MMLU to MMLU-Pro, chat models | 14,042 | 12,032 | 142, 12 | shown, decides nothing |

- **Only MMLU to MMLU-Pro is a real change of version, and it has too few developers to decide anything.** The other two are pools of questions inside one run.
- The 42 hosted models have 9 developers. One left out leaves 8, and a 90% interval needs 9: the program refuses. That is the very case, retired models behind an interface, that suggests the tool.
- MMBench: models had to have 20% on the common questions, and models with lost replies on the *added* questions were dropped by the earlier test: a small use of new answers in choosing models. HellaSwag: at least 35% on ActivityNet.
- The chat models include the two known broken runs (`0-hero/Matter-0.2-7B-DPO`, `abhishek/autotrain-llama3-70b-orpo-v1`). They look normal on the old version and fall apart only on the new one, so nobody could have refused them. By base date both are later models at the main cut: they stay in and widen the interval. Where a cut makes one of them an old model it counts as a miss, and the share is shown with and without it.
- **Developer** = who trained the original weights, not who uploaded the page; for MMBench, who made the vision-language model. The same lists as in the earlier tests: on HellaSwag, SOLAR and GEITje count under Mistral AI, LLaMA-Pro and OpenHathi under Meta; on the MMLU links SOLAR is its own developer.

## 4. How it is computed

**Dates.** The date of a model is the first public release of the weights of its **base model** (month). The base model is the last pretrained release in its chain: trained from scratch, or trained on with much new text and released as a new pretrained model (SOLAR, Yi-1.5). Merges and mixtures: the latest base among their parts. If a fine-tuned version came out before its base, the date of the first public model made from that base counts. For MMBench it is the release month of the vision-language model itself, since its training ended then. If the pages name no base, the configuration of the model decides, but only where it leaves one possible month (11 of 357 language models stay without a base). No base or no date found: the model is left out of the split and counted. Table: `results/convert_dates.csv`, made twice separately; the two lists gave the same month for 331 of 357 models, and the other 26 were settled at the source, by rules written before any developer was counted. Beside it, deciding nothing: the date of the model's own page.

**Unsure dates.** 113 of the 346 HellaSwag dates and 32 of the 127 MMBench dates are marked not sure; 37 of the 113 lie in the cut month. One row uses the sure dates only, at the same cut, and decides nothing: HellaSwag then has 15 developers with old models, MMBench 16.

**Cut.** The month with the largest smaller side, counted in developers, among the months with at least 10 later developers; at a tie the earliest. Models of that month and after it are *later*, those before are *old*. A developer can stand on both sides. Possible cuts are the months in which at least one dated model came out. If no month leaves 10 later developers, the link has no split and only that is reported. Beside it: the split at the nearest possible cut before and after; for these two, 10 later developers are not required.

| Link | Date | Cut | Later: models, developers | Old: models, developers | Developers on both sides | Without a date | Next splits beside it |
|---|---|---|---|---|---|---|---|
| MMBench | base model, **decides** | 2024-09 | 57, 23 | 70, 22 | 9 | 7 | 2024-08, 2024-10 |
| HellaSwag | base model, **decides** | 2023-12 | 211, 30 | 135, 26 | 11 | 11 | 2023-11, 2024-01 |
| MMLU to Pro, open | base model | 2023-12 | 79, 11 | 48, 9 | 6 | 7 | 2023-11, 2024-01 |
| MMLU to Pro, chat | base model | 2023-12 | 104, 11 | 34, 5 | 4 | 4 | 2023-11, 2024-01 |
| HellaSwag | own page, beside | 2023-12 | 263, 30 | 93, 24 | 10 | 1 | 2023-11, 2024-01 |
| MMLU to Pro, open | own page, beside | 2023-12 | 105, 11 | 29, 7 | 4 | 0 | 2023-11, 2024-01 |
| MMLU to Pro, chat | own page, beside | 2024-03 | 78, 10 | 64, 10 | 8 | 0 | 2024-02, 2024-04 |

These counts come from names and dates only.

**How old is old?** On both deciding links the old models came out a median of 4 months before the cut; 44% (MMBench) and 50% (HellaSwag) within 3 months. So this is a check on *models released some months earlier*, not on models given up long ago.

**One old model** *i* of developer *d*:
1. *d* is taken out of everything: *C* are the later models without those of *d*, from *G* developers.
2. Line on logits through *C* (logit of a share with half a right answer added on both sides), each model weighted by 1 / number of models of its developer in the fit. The line at the old score of *i*, turned back into points, is the **middle**.
3. Errors: for every developer *g* in *C* the line is fitted without *g*; the error of each model of *g* is |real new score minus this line|, in points.
4. Each error weighs 1 / ((*G* + 1) times the number of models of *g*). Sorted from small to large, the **half width** is the smallest error at which the summed weight reaches 0.90 (tolerance 1e-9). The weights add up to *G*/(*G* + 1), so at least 9 developers are needed, and with 9 to 18 the half width lies close to the largest error.
5. Interval: middle plus and minus half width, cut at 0 and 100. *Inside*: the real new score lies in it.

The lines are fitted with developers left out, so the 90% holds only approximately. The stricter form (jackknife+) is not computed, so that there is one number and not two. A parabola in place of the line is shown in one row and decides nothing.

**Refusals.** They use the old answers only. The first that applies counts. The limits are strict: a score equal to the end of the range, or to 25% or 30%, is not refused.

| Refused | when |
|---|---|
| too few developers | fewer than 9 later developers left without *d* |
| outside the range | the old score lies below or above the old scores of all models in *C* |
| near guessing | the old score is under 25% on MMBench, under 30% on HellaSwag and MMLU (on HellaSwag this cannot happen: the floor is 35%) |
| odd answers | over the old questions, the correlation of the model's answers with the number of right answers of all other models of the split (old and later, those of its own developer too; old answers only) is below 0.05 |
| the whole link | the half width is over 5 points in the middle: one half width for each judged developer (it is the same for all its models), then the median. The share inside is still shown |

No single model is refused for its width. A developer is **judged** if at least one of its old models is left after the first four.

**Shown for each link**, developers counting alike and models counting alike:
- share inside: mean over the models of a developer that are not refused, then over the judged developers; with a range: 10,000 draws of the judged developers with replacement, 5% and 95% points, seed 20261230. It leaves out the chance in the later developers.
- share refused and why, over all developers with old models; share inside among the refused as if they had been converted (without those that have fewer than 9 later developers and so no finite interval);
- half width; average signed error (real minus middle);
- on the same models, both at 90%: the *neighbours* interval, square root of the mean over the later developers of their mean squared errors (step 3) times the 95% point of t with *G* - 1 degrees of freedom; and the usual *binomial* interval, chance in the questions of both sets carried through the line. Its half width is 1.645 · √(q(1−q)/n_new + s²·p(1−p)/n_old), in shares, with q the middle, p the old score (kept at least half an answer away from 0 and 1), b the slope of the line and s = b·q(1−q)/(p(1−p));
- random splits: 500 deals of the same sizes, seed 20261230. The real split has a number of developers only on the later side, only on the old side, and on both. Each deal gives developers at random to groups of these three sizes, the group on both sides first and from developers with two models or more. For each developer on both sides the share of later models is drawn from the real shares of such developers, with at least one model on each side. Then everything as above. The deals match the numbers of developers, not of models. This separates time from small numbers.

Ranges and deals differ a little between two programs, by chance.

## 5. What is said for each outcome
Only MMBench and HellaSwag decide, by the date of the base model, the main cut and the straight line, developers counting alike. The table is read from the top; a row applies as soon as one of the two links meets it. A link refused as a whole counts as all refused.

| | Outcome | What the paper and the notes say, always with the name of the link and both shares |
|---|---|---|
| 1a (cannot come out, section 2) | more than half of the old models refused one by one | "On [link] our rules refuse most models released some months earlier. The interval is hardly ever usable", whatever the share inside |
| 1b | half width over 5 points | "On [link] the interval is wider than 5 points, so the link is refused. The interval is hardly ever usable", whatever the share inside |
| 2 (cannot come out) | fewer than 16 judged developers | "On [link] too few developers with models released some months earlier are left: we cannot tell." No interval is offered. (22 and 26 developers have old models, and none is refused) |
| 3 | under 80% inside | "On [link] errors of newer models did not cover models released some months earlier as announced." No interval is offered. If only MMBench: "a shift there was known beforehand". Also the share of the 500 random deals at or below the real share; if it is 10% or more: "no worse than random splits", and time is not blamed |
| 4 | 80% or more on both | the command is offered, with all shares, widths and refusals beside it, "checked on two pools of questions inside one run, not on a change of version", and "80% or more does not show that it holds" |

**What the numbers can show.** Made-up normal errors on the real lists of models, developers and dates, set to the typical errors published before (`R/convert_power.R`, `results/convert_power.csv`; 1,000 draws):

| Old models' errors against those of later ones | Share inside, MMBench and HellaSwag | Under 80% on at least one | MMBench refused for its width |
|---|---|---|---|
| the same | 92%, 92% | 7% (a false stop) | 22% |
| the same, all 70 old MMBench models 1.9 points higher (seen for 25 of them only) | 84%, 92% | 34% | 22% |
| 1.5 times as large | 78%, 77% | 81% | 22% |
| twice as large | 65%, 64% | 99% | 22% |

So row 1b comes out on MMBench in about one case in five with nothing wrong (HellaSwag 3%). The limit of 5 points stays all the same. And 80% or more on both comes out in about one case in five although the true shares are only 77 to 78%.

**One sentence goes into the main text whichever way it comes out.** If the dates alone leave fewer than 16 old developers on a deciding link, nothing is computed and only one sentence goes into appendix C.4.

**Never written:** "passed"; "holds"; "retired" for the models judged here; "works for retired models"; "valid for one model" (it is an average over developers); a share pooled over links; "a new method".

## 6. Programs and order
1. Dates, then this page, read by a review and pushed. Then the run, once: `Rscript R/convert_score.R links`.
2. `R/convert_data.R` makes the four tables, `R/convert_score.R` computes, `Rscript R/convert_score.R selftest` checks it on made-up answers.
3. A second program is written from this page alone (`python/second_convert.py`). It must give the same shares inside and refused, and half widths within 0.01 points; its ranges and random deals may differ by chance.
4. Results: `results/convert_links.csv`, `results/convert_models.csv`, `results/convert_random.csv`, and [`results_convert.md`](results_convert.md).
