# Two free checks before a new direction (30 December 2026, exploratory)

All data were opened before. Nothing here is a test with a rule fixed in advance; only the plan of the first check was (`notes/profile_check_plan.md`). No separate check has been made yet.

## 1. Does a model's answer pattern say which way it will miss?
`R/export_profile.R`, `python/profile_check.py`, `python/profile_few.py`; `results/profile_check.csv`, `profile_gain.csv`, `profile_few.csv`

- *A little.* With all answers used (ridge regression, developers left out) the error for one model falls by 2 to 20%: MMLU-Pro 1.5 and 8%, MMLU 17 and 12%, HellaSwag 5 and 20%. Shares by category gain 8 to 23% where there are categories, with wide limits.
- *Against the mark set beforehand* (a quarter off K on two of three benchmarks: go on; under a tenth on all: stop) the result lies between. Categories reach it for K in some sets, but only because the noise they add themselves is taken off again; HellaSwag has no categories here.
- *What thousands of old answers are worth:* the forecast from the line is as good as asking the model about 200 to 420 new questions of the target (1,250 from WikiHow to ActivityNet). These are plain answers; set against new answers corrected with the other models, the old score is worth only about 100 to 360 (rough, R-133). Where new questions are cheap, a conversion saves little.
- *Both together are best:* with 100 new answers added, the error on MMLU-Pro falls from 3.1 to 2.3 points; 100 new answers alone give 3.0.

## 2. "The new model is not worse": how often is that wrong on another pool?
`python/switch_check.py`, `results/switch_check.csv`. Not planned beforehand.

A paired test (one-sided 5%, margin 2 points) on n questions says a new model may replace an old one. Counted: pairs in which the new model really is 2 to 4 points worse on the target. How often did the test say "not worse"?

| Test questions drawn from | 300 questions | 3,000 questions |
|---|---|---|
| the target itself | 2 to 3% | about 1% |
| random other half of the same set (control) | 2 to 4% | 2 to 5% |
| another pool (six comparisons, same or other developer) | 6 to 13% | 14 to 31% |

- More questions from the wrong pool make the verdict surer and more often wrong.
- *Limits:* exam questions, not work tasks; the pools differ in subject, source and difficulty; pairs are any two models, not real updates; pairs overlap, and no limits over developers are given yet; among all pairs that are worse by 2 points or more, by whatever amount, the share is 2 to 10%.

## Real updates (30 December 2026, later; R-132)

Exploratory, not checked by a second program. Rule and list of pairs: `notes/update_pairs.md`, written from names before a score of a pair was looked at
(two pairs that broke the rule and one that is not in the MMLU sets were taken out before the first result). Program: `python/update_check.py`; tables: `results/update_check.csv`, `results/update_pairs.csv`.

The table above took any two models. Here the new model is the real successor of the old one: 75 different updates, 137 comparisons.

| benchmark | from, to | updates (developers) | the difference moves by | any two models |
|---|---|---|---|---|
| MMLU-Pro | its own questions, added ones | 31 (17) | 3.3 points (2.0 to 4.4) | 4.0 |
| MMLU | science, humanities | 31 (17) | 1.6 (1.0 to 2.0) | 3.1 |
| HellaSwag | ActivityNet, WikiHow | 43 (25) | 4.2 (2.0 to 6.0) | 4.6 |
| function calling | written by hand, sent in by users | 25 (5) | 4.3 (2.9 to 5.3) | 10.6 |
| coding problems | LeetCode, AtCoder | 7 (3) | 5.1 (0.9 to 7.1) | 3.8 |

"Moves" is beyond the draw of the questions; developers count alike; range: 90%, developers drawn again. Three and five developers are too few for a range one can trust.

**The verdict hardly suffers.** With the rule "not worse by more than 2 points" 118 of the 137 comparisons were called safe on the first pool, and in 2 of the 118 the
new model was 2 or more points worse on the second (neither clearly, given the number of questions). Reason: successors are mostly better, and in the
15 comparisons where the new model was worse on the second pool the test on the first had already refused 13.

**What this does to the idea.** The size of an improvement does not carry over between pools, the verdict mostly does. The wrong verdicts of 14 to 31 in a hundred
found for any two models are a share *among pairs that really are 2 to 4 points worse*; real updates are seldom such pairs. A method that repairs the verdict would
repair something that rarely breaks in this data. Limits: open models and public benchmarks, not work of a company; replacing a large model by a cheaper one is not in the list.

