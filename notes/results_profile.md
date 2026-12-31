# Two free checks before a new direction (30 December 2026, exploratory)

All data were opened before. Nothing here is a test with a rule fixed in advance; only the plan of the first check was (`notes/profile_check_plan.md`). No separate check has been made yet.

## 1. Does a model's answer pattern say which way it will miss?
`R/export_profile.R`, `python/profile_check.py`, `python/profile_few.py`; `results/profile_check.csv`, `profile_gain.csv`, `profile_few.csv`

- *A little.* With all answers used (ridge regression, developers left out) the error for one model falls by 2 to 20%: MMLU-Pro 1.5 and 8%, MMLU 17 and 12%, HellaSwag 5 and 20%. Shares by category gain 8 to 23% where there are categories, with wide limits.
- *Against the mark set beforehand* (a quarter off K on two of three benchmarks: go on; under a tenth on all: stop) the result lies between. Categories reach it for K in some sets, but only because the noise they add themselves is taken off again; HellaSwag has no categories here.
- *What thousands of old answers are worth:* the forecast from the line is as good as asking the model about 200 to 420 new questions of the target (1,250 from WikiHow to ActivityNet). Where new questions are cheap, a conversion saves little.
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
