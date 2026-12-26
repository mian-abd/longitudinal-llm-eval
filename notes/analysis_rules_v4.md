# Rules for study F: LiveBench, a real revision outside MMLU

*Frozen 2026-12-26, before any LiveBench score was read. Only which model answered which question was looked at.
Script: [`R/livebench.R`](../R/livebench.R). Changes after this go in the table at the end.*

## Why this benchmark

In November 2024 LiveBench replaced some questions and kept the others word for word, with the same instructions and scoring. This is the
case in which kept questions should work. We have not yet shown a real one that does.

| Part | Tasks | Questions |
|---|---|---|
| Kept | code generation and completion, plot unscrambling, typos | 218 |
| Removed | connections (June 2024), story generation | 76 |
| Added | connections (November 2024), paraphrase | 100 |

38 models from 11 families answered all three parts, so the truth is known.

## The test

- **Set-up.** Half the models are "old": they count as having taken the kept and removed questions. The other half are "new": kept and added. Two kinds of
  division, as before: by release month, and 100 divisions by family.
- **Target.** The new models' average on the *removed* questions, which the link has to predict. The kept questions are left out of the target, because they
  are answered once and count for both versions.
- **Scores** run from 0 to 1 and are used as they are, partial credit included. If a model answered twice, the newest answer counts. Questions
  that any of the 38 models lacks are dropped.
- **Methods.** Link through all kept questions (Stocking-Lord). The recipe: 10 old models rerun on the new version, equipercentile. For comparison: reading the added
  part as if it were the removed part, and giving the new group the old group's average.

## Outcomes

| Rule | Passes if | Prediction |
|---|---|---|
| **F1** | Kept questions: typical error of the group average at most 4 points on both kinds of division | Pass |
| **F2** | Kept questions come closer than reading the added part as the removed part, on both | Pass |
| **F3** | The recipe: at most 4 points on both | Pass |

**Why 4 points and not 2.5.** Simulated data with nothing wrong and this many models and questions give typical errors of 1.5 to 3.1 points for the
kept questions and 2.4 to 3.5 for the recipe, and single simulated benchmarks up to 6 and 8. The study cannot test the 2.5 limit. It can tell a working link from
one that fails as in MMLU to MMLU-Pro (9 to 15 points). A pass is weak evidence, and we will say so.

**Also reported, without a rule:** error for one model, order of close pairs, and the other rerun methods.

## Changes after freezing

| Date | Change | Reason | Before the scores were read? |
|---|---|---|---|
| 2026-12-26 | No change to the test. The rules say all 38 models answered all three parts. One of them, command-r-03-2024, had not answered the 50 paraphrase questions, so the rule on missing answers dropped them all, plus one story question: 218 kept, 75 removed, 50 added | Found when the test ran | No. The frozen outcome stands; a run with 37 models and all 100 added questions is reported next to it |
