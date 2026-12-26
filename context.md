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

**Tested on data nobody had opened** ([`notes/results_v3.md`](notes/results_v3.md), rules frozen first)
- *142 unseen chat models.* The recipe (rerun 10 older models on 300 questions) is off by 1.2 and 2.3 points for a group
  average, inside the 2.5 limit. A plain shift through the same reruns did slightly better. For one model the error is 6 to 8 points, more than
  we had stated, and close pairs are not reliably ordered better. Most of these models come from known families. The main finding repeats (1.24 logits).
- *A light revision, MMLU-Redux.* We predicted a link within 0.10 logits through the kept questions. It was 0.19, and 0.13 of that
  is there even when nothing changes. A strict, repeated outlier screen makes it much worse; milder ones do not.
- *42 hosted models with working shown, 4 against 10 options.* The added options cost them about as much: 1.22 logits (1.01 to 1.44), 75% to 61%.
  All kept questions give a link that is off by 9 to 10 points. The recipe is off by 0.9 and 1.5 points, but fails its second test: unchanged
  questions order close pairs better, and probably link better here (0.2 and 0.7 points; they win 71% of redraws). They were off by 4.6 in the chat models.
  *Why:* where the two versions were run with different set-ups, the same models answered identical questions differently (−0.15 to −0.31 logits), and that is most of the error.
  With one set-up it is about 0.05. Which method to prefer when is exploratory. All errors are typical errors, not maximums.

- *LiveBench, the first real revision outside MMLU* (38 models). Two tasks replaced, the rest kept word for word. Kept questions were off by 2.4 and 5.0 points, the recipe by 5.2 and 3.5. Both miss
  the frozen limit of 4. The kept tasks measure something else than the removed ones; for questions of their own kind the error is 1.4 and 1.6.

**Working thesis** (not proven). Kept questions can link two versions only if three things hold: the questions did not change, they are asked the same way, and they measure the same skills as
what was removed. Each failed in at least one real case here. Rerunning older models covers the first two, but not the third when the skills differ between models.

**Tool.** [`R/link_versions.R`](R/link_versions.R) does the recipe on two answer tables and states its own error.

**S0: predict, then correct, on six sets we already own** (0 dollars, exploratory; [`notes/results_s0.md`](notes/results_s0.md)). Gate 1 **not passed**.
- *Averages pass.* 300 answers of new models to old questions: 1.2 to 2.2 points. But a plain sample spread evenly over difficulty does about as well, so the prediction adds little.
- *Single models fail.* The 95% intervals held for as few as 85% of the models, and were too narrow on four of six sets. A repair (I3) looks good but was designed on the same data, and is still too narrow with 150 questions per model on the open models.
- *What looks worth pursuing.* With 5 old questions per model, the new version's results replace 14 to 121 questions. A few odd models (two probably broken runs, o1-preview) break the pattern.
- *Causes of the kept-question error.* The explanation holds in five of six sets. In the open models 47 near-copies of Mistral 7B distort the scale.

**What is next.** The owner decides whether the question moves from averages to single models. Then: literature search on that question, a new plan and frozen rules, and only then S1 (MATH-Perturb) and S2 (TruthfulQA), at most 27 dollars, not yet approved. The paper waits.
Plan: [`notes/research_plan_v3.md`](notes/research_plan_v3.md).

**Main risks**
1. The two tests used different prompts: MMLU gave examples from the question's own
   subject, MMLU-Pro gave the same five maths examples to everyone. This made little
   difference in three small models; larger ones were not tested.
2. The unchanged questions are not a random sample.
3. Only nine model families in the hosted set, and two of our own predictions failed (light revision, close pairs).
4. Two pairs of benchmarks so far, and the second is small and tested without working shown.
5. Someone may publish this first; recheck before writing.
6. "Why not just rerun the models?" So rerunning is one of the methods we compare.

**Do not claim:** first to equate or link LLM benchmarks; that MMLU and MMLU-Pro are
"equated"; that more than 20 anchors adds nothing (tested, wrong).

**Rules.** Log every decision. Reseed before every `simdata()` call (bug in mirt 1.46.1). Freeze criteria before opening the main comparison. R for
results, Python for data. Use only the pinned MMLU-Pro release; today's differs. Never share question text.
