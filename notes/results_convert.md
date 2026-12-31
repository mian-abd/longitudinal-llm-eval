# A converted score with an interval, or a refusal: results

*Run once, on 31 December 2026, after the rules were pushed: [`rules_convert.md`](rules_convert.md). Program: `R/convert_score.R`. All rows: `results/convert_links.csv`, one row per old model: `results/convert_models.csv`, random deals: `results/convert_random.csv`. **Everything here is exploratory**: the answers had been opened in earlier tests, and for MMBench part of the outcome had been seen (rules, section 2).*

## The result

**Row 4 of the outcome table: the command is offered.** Intervals built from the errors of newer models of other developers contained the real new score of models released some months earlier in **94% of cases on MMBench** (range over developers 89 to 99%) and in **91% on HellaSwag** (84 to 98%), against 90% announced. Checked on two pools of questions inside one run, not on a change of version. 80% or more does not show that it holds.

| Link | Old models, developers | Refused | Interval, plus or minus | Inside, developers alike (range) | Inside, models alike |
|---|---|---|---|---|---|
| **MMBench**, common to added questions | 70, 22 | none | **4.8 points** | **94%** (89 to 99) | 93% |
| **HellaSwag**, ActivityNet to WikiHow | 135, 26 | none | **3.6 points** | **91%** (84 to 98) | 91% |
| MMLU to MMLU-Pro, open models | 48, 9 | 4 models, among them the only one of 1 developer | 4.2 points | 100% of 44 models | 100% |
| MMLU to MMLU-Pro, chat models | 34, 5 | **the whole link: too wide** | 9.2 points | 100% of 34 models | 100% |

The two MMLU rows decide nothing: 9 and 5 developers have old models there. They are the only real change of version.

## What to know before using it

1. **MMBench came close to being refused.** Its half width is 4.8 points and the limit was 5. With the sure dates only it is 5.1, and the link would have been refused. HellaSwag then keeps 14 judged developers, under the minimum of 16. So with sure dates alone neither link would qualify. With the cut one month earlier the interval is narrower (3.7) and 87% are inside.
2. **The MMBench share is no independent support.** 25 of its 70 old models had been looked at before.
3. **The errors lean one way.** On average old models scored 1.6 points higher than foretold on MMBench and 1.0 points lower on HellaSwag (110 of 135 old models lie under the middle). All 5 misses on MMBench lie above the interval, 9 of the 12 on HellaSwag below it. The intervals are wide enough to take most of this up; the middle is not where the old models lie.
4. **The share is an average over developers, and it hides groups.** Of Meta's 20 old models on HellaSwag, 14 are inside (70%); the 6 outside all build on Llama 2 or Code Llama, as do 16 of the 20. For one family the share can lie far under 90%.
5. **Old means some months.** Half of the old models came out within about 4 months before the cut.
6. **The intervals are wide:** 7 to 10 points from end to end. They are made to say how little an old score tells about a new one, not to rank models that lie close together.

## Is it the time, or small numbers?

500 random deals of developers, with as many developers on each side as in the real split:

| Link | Real share inside | Random deals: average share | Deals at or below the real share | Deals too wide |
|---|---|---|---|---|
| MMBench | 94% | 93% | 49% | 11% |
| HellaSwag | 91% | 92% | 40% | 0% |

By the share inside, the split by time does no worse than random splits. **But the old models do lie off the line.** A mean error as large as the real one (1.6 and 1.0 points, in either direction) came up in only 2 of the 500 random deals on MMBench and in 11 on HellaSwag (looked at after the run: `R/convert_after.R`, `results/convert_after.csv`). So time, or something that goes with it, moves the old models a little to one side; the interval covers it because it is wide. And errors 1.5 times as large would still slip through in about one case in five (simulation in the rules).

## Beside it

Shares inside at 90%, same models, developers alike:

| Link | This interval | "Neighbours" interval, used by us before | Usual binomial interval |
|---|---|---|---|
| MMBench | 94% (±4.8) | 90% (±4.1) | 80% (±3.4) |
| HellaSwag | 91% (±3.6) | 91% (±3.6) | 76% (±1.7) |

- **The older neighbours interval does about as well, and on MMBench it is narrower.** What the new form adds is a rule for refusing and one command, not a better interval.
- The usual interval, which knows only the chance in the questions, is too narrow on both links.

| Other splits and lines | MMBench: half width, inside | HellaSwag: half width, inside |
|---|---|---|
| main | 4.8, 94% | 3.6, 91% |
| cut one step earlier | 3.7, 87% | 3.6, 90% |
| cut one step later | 4.7, 95% | 4.0, 92% |
| sure dates only | 5.1, 95%: too wide | 4.4, 98% (14 developers) |
| date of the model's own page | the same date | 3.6, 91% |
| parabola in place of the line | 4.9, 94% | 4.2, 94% |

**The two known broken runs** are later models in the main split of the chat models, so they help to make the interval there (9.2 points). They are not the reason for the refusal: without them it would be 8.3 points (looked at afterwards, `results/convert_after.csv`), still over the limit. With 11 later developers the half width lies close to the largest error there is.

## The command

```
Rscript R/convert_score.R OLD.csv NEW.csv DEVELOPERS.csv guess=25
```

It needs answers to single questions from at least 9 developers besides the model's own that took both versions. It answers "about 62, 58 to 66" or "do not convert", with the reason. For the 42 hosted models of our study it would refuse: they have 9 developers, 8 without the model's own. Models behind an interface that are switched off are the case that suggests the tool, and there it will often refuse.

## Second program
Written from the text of the rules alone, without sight of the first (`python/second_convert.py`; comparison: `R/compare_convert.R`, `results/convert_second.csv`). It found the same cuts and the same row of the outcome table. All 29 rows it shares with the first program have the same numbers of models and developers, the same shares inside and refused, and half widths within 0.001 points; all 473 old models have the same interval and the same answer to "inside or not". Ranges over developers differ by up to 0.7 points and the shares of random deals by up to 2 points (49% and 38%), because the draws are its own. One reading differs and changes nothing: where every old model is refused one by one (chat models, cut one step later), the first program also marks the link as too wide, the second does not.
