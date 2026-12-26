# Rules for study G: hard maths problems, original and changed (MATH-Perturb)

*Part 1, the pilot: written 2026-12-26 before any model was asked. Part 2, the full test, follows after the pilot and is pushed before a changed form is asked.*

## Why

LiveBench tested kept questions that did not change. This study goes back to kept questions that *did* change, outside MMLU, with working shown and free answers instead of
options. Each of 279 hard problems has three forms: the original, a simple change (same method still works) and a hard change (it no longer does).

## Part 1: the pilot

- 12 of the study D models, small to large, on 100 original problems drawn at random. No changed form is asked, so the pilot cannot show whether changes matter.
- Same providers as study D, temperature 0, at most 3,000 tokens, final answer in `\boxed{}`. A reply without an answer counts as wrong. Spending stops at 3 dollars.
- Answers are compared by value, not by text: `python/math_check.py`. One problem (1229) is left out because its key can only be compared as text.

**Go on to the full test if**
1. the average score is between 30% and 85%, so there is room to fall and to rise;
2. fewer than 10% of replies lack an answer;
3. of 120 graded replies read by hand, at most 2% are graded wrongly.

If a rule fails, we change the design and pilot again, or drop the study.

**Known weak points.** The originals come from MATH, which many models have probably seen in training. A drop on the changed forms is then partly lost memory. For linking this
makes no difference, since a kept question that got harder for either reason breaks the link the same way. The problems are few, and the change was made by researchers, not
by a benchmark's new version.
