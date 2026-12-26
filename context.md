# Context

*One page. Details: [`log.md`](log.md) (everything done) and
[`notes/research_plan_v2.md`](notes/research_plan_v2.md) (the plan).*
Last updated: 2026-12-26.

**Question.** When a benchmark is revised and keeps some old questions but changes
them, can those questions still put the two versions on one scale? How wrong is the
result, and what fixes it?

**Why it matters.** Versions get compared as if their scores meant the same thing. If
the questions meant to connect them have shifted, the comparison is wrong and nobody
can tell.

**How we test it.** Take models that ran both MMLU and MMLU-Pro. Pretend half took only
the old test and half only the new one, link them through the kept questions, then check
against the truth, which we know because every model took both.

**What we found** (134 models on the first benchmark pair; full version in
[`notes/results_v2.md`](notes/results_v2.md))
- Going from 4 to 10 options makes a question 1.24 logits harder than leaving it alone.
- Linking through all kept questions makes newer models look 14.7 MMLU points worse than
  they are. The true gap favours them, so even the direction is wrong.
- Dropping outliers, fit audits and a guessing correction do not fix it.
- Using only unchanged questions, or rerunning 10 older models, comes within about 1.2 to
  2.4 points for a group average. Neither meets our 0.10-logit standard on both splits.
- It is the options, not the prompt: three small models run by us with one fixed prompt lose
  0.92 to 0.98 logits when the options go from 4 to 10.
- Exploratory: counting only the original four options removes about 87% of the shift.
- **Second pair** (GSM8K to GSM-Symbolic, 37 models, answers without working): new names and
  numbers make a problem 1.01 logits harder and put the link off by 1.25. We had predicted much
  less. Larger numbers explain about a third. With working shown the drop is only 3 points
  (89% to 86%), and scores are too high there to test a link.
- Rerunning older models works in both pairs if the link has a slope (1 to 3 points for a group
  average). It also orders close models far better than unchanged questions do (78% against 55%).

**Data.** 6,482 MMLU questions reused in MMLU-Pro (388 unchanged, 4,798 with 10 options,
1,296 other). 179 models with verified runs on both tests; 134 score at least 35 on MMLU.
From August: a Rasch fit audit of six benchmarks and a corrected simulation grid.

**What is next.** [`notes/research_plan_v3.md`](notes/research_plan_v3.md): when do kept questions
work as anchors, and what is the cheapest bridge that can be trusted? The paper waits for this.

**Where we are.** Phases 0 to 4 and 6 are done, except chat-template models. Phase 5 is
done too. Next: plan v3.

**Main risks**
1. The two tests used different prompts: MMLU gave examples from the question's own
   subject, MMLU-Pro gave the same five maths examples to everyone. This made little
   difference in three small models; larger ones were not tested.
2. The unchanged questions are not a random sample.
3. Two pairs of benchmarks so far, and the second is small and tested without working shown.
4. Someone may publish this first; recheck before writing.
5. "Why not just rerun the models?" So rerunning is one of the methods we compare.

**Do not claim:** first to equate or link LLM benchmarks; that MMLU and MMLU-Pro are
"equated"; that more than 20 anchors adds nothing (tested, wrong).

**Rules.** Log every decision. Reseed before every `simdata()` call (bug in mirt 1.46.1). Freeze criteria before opening the main comparison. R for
results, Python for data. Use only the pinned MMLU-Pro release; today's differs. Never share question text.
