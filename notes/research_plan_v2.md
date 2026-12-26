# Research Plan v2: Can Changed Questions Still Link Two Benchmark Versions?

> This is the working plan from 2026-12-24 onward. It replaces sections 1 and 9
> of [`research_plan.md`](research_plan.md) (questions and forward design).
> Sections 2 to 8 of that document, on reporting language, fit bands,
> estimation and uncertainty, still apply. The original is left as it was
> written. Every decision is recorded in [`../log.md`](../log.md); a one-page
> summary is in [`../context.md`](../context.md).

**Superseded by [`research_plan_v3.md`](research_plan_v3.md) on 2026-12-26; kept as the record.**
Status: criteria frozen and Phases 3, 4 and 6 run on 2026-12-25. Results are in
[`results_v2.md`](results_v2.md). Phase 5 ran the same day. Open: the
write-up.

---

## 1. What changed and why

The first plan asked whether well-behaved shared questions can put two benchmark
versions on one scale. Three things have changed since August.

1. **The broad idea has been published.** Others have linked LLM benchmarks with
   item response theory, and others have tested whether shared questions behave
   the same way. "First to equate LLM benchmarks" can no longer be claimed.
2. **Real revisions rarely keep questions unchanged.** Of the 6,755 MMLU questions
   we matched cleanly into MMLU-Pro, 417 kept exactly the same options in the same
   order. Most gained options and had them reshuffled.
3. **LLMs allow a check that human testing rarely gets.** The same model can take
   both versions, so the true answer is known and a link can be marked right or
   wrong.

What still looks open is the combination: a real revision, a test of the *changed*
questions as anchors, a question-level link, and a check against models that took
both. Confidence that this is open is moderate. ICLR 2027 submissions could not be
read in full, so this must be rechecked (gate G7).

## 2. The question

> **When a benchmark revision keeps questions but changes them, can those questions
> still link the two versions? How wrong is the link, and what fixes it?**

Why it matters: a score of 80% on one version and 50% on the next does not tell
anyone whether models got worse or the test got harder. If kept questions are
trusted when they should not be, the error is invisible.

| | Question | Answered by |
|---|---|---|
| **Q1** | How much does a kept question's difficulty move, and does it depend on the kind of change? | Phase 3 |
| **Q2** | If you link through kept questions anyway, how far is the result from the truth? | Phase 3 |
| **Q3** | Which remedy works best: screening anchors, using only unchanged ones, correcting for guessing, or rerunning a few models? | Phase 4 |
| **Q4** | Does the pattern hold for other kinds of change? | Phase 5 |

**Intended output:** a tested rule for when to link, when to correct, and when to
rerun. A clear "changed questions cannot be trusted" is a valid result.

Earlier work keeps a role. RQ1's fit audit supplies one of the screens tested in Q3.
RQ2 becomes supporting material.

## 3. Hypotheses, stated before the data

| | Prediction | What would count against it |
|---|---|---|
| **H1** | Questions that went from 4 to 10 options got harder by more than unchanged questions did | No difference between the groups beyond criterion C1 |
| **H2** | The shift is larger for weaker models, because guessing matters more to them | The shift is flat across ability |
| **H3** | A link through changed questions understates the gap between older and newer models | Error within C1 |
| **H4** | Dropping outliers does not fix it, because nearly all anchors move the same way | Screened error falls to within C1 |
| **H5** | Rerunning about 10 models beats any screen applied to changed questions | A screen matches or beats it |

A design-stage simulation (`python/explore_changed_anchor_sim.py`) gives the size to
expect if guessing is the *only* thing that changed. True gap 0.5 logits, 400
anchors, 60 repetitions:

| Error in the linked gap (logits) | 20 models per group | 190 per group |
|---|---|---|
| Unchanged anchors, all used: bias / RMSE | 0.006 / 0.041 | 0.000 / 0.016 |
| Changed anchors, all used | −0.314 / 0.318 | −0.309 / 0.310 |
| Changed anchors, outliers screened out | −0.312 / 0.322 | −0.310 / 0.311 |
| Changed form, 10 models rerun instead | 0.065 / 0.111 | 0.054 / 0.095 |

In that simplified world the link hides about 60% of the true gap, more models do
not help, and screening does nothing. **This is a prediction from an assumed
mechanism, not evidence about real models.** Real models also face reshuffled
options and better distractors.

## 4. Data

### 4.1 Main pair: MMLU to MMLU-Pro

Matching is by text (`python/match_mmlu_pro.py`), never by position or ID.

MMLU-Pro has been edited many times under one name. We use the release of 11 June 2024
(`241199e1`), which most of our models were tested on, and drop the 38 questions edited
while the leaderboard was running (27 from MMLU). See log R-017 and D-015.

| Quantity | Count |
|---|---|
| MMLU-Pro questions labelled as coming from MMLU | 6,810 |
| Same question and same correct answer | 6,808 (over 99.9%) |
| Same question, different correct answer | 1 |
| Close match only | 1 |
| **Clean: exact, unique, same subject, not edited during the leaderboard** | **6,755** |
| of which now have 10 options | 5,004 |
| of which still have 4 options | 474 |
| of those, identical options in identical order | 417 |
| MMLU questions that appear twice in MMLU-Pro | 273 |
| Clean questions whose answer the authors corrected later (flagged) | 20 |

Groups for the analysis:

| Group | What changed | Role |
|---|---|---|
| **U** (417) | Nothing in the question itself | Control: picks up any difference in how the test was run |
| **O** (5,004) | Options added and reshuffled | Main treatment |
| **P** (1,334) | Other option counts, or 4 options altered | Dose-response, exploratory |

Questions appearing twice are reduced to one copy, chosen by a seeded rule, except in
a within-question comparison that uses the pairs directly.

### 4.2 Models

From the two public leaderboard tables (`python/list_shared_models.py`,
`python/check_same_weights.py`):

| Filter | Models left |
|---|---|
| Scored on both, matched by name | 398 |
| No chat template on either leaderboard | 220 |
| Weights confirmed identical at both runs | 198 |
| MMLU-Pro run reproduces the published score, no chat template in the run itself | 194 |
| **MMLU run reproduces the published score too** | **179**, from 81 organisations |
| Same numeric precision as well (stricter check) | 130 |
| MMLU score at least 35 (proposed main set, log D-018) | 134, from 63 organisations |

The first leaderboard almost never applied chat templates (9 of its 7,260 rows), so
models run with one on the second were tested differently. They are excluded from
the main analysis and kept as a separate sensitivity check. 128 of the 179 score above 15% on MMLU-Pro; the rest are close
to chance and carry little information.

### 4.3 How the tests were run

Checked in the archived files (log R-020). Both tests pick the most likely option
letter after five examples, so step-by-step prompting is not a confound. The prompts
do differ:

| | MMLU | MMLU-Pro |
|---|---|---|
| Opening line naming the subject | Yes | No |
| Examples | From the question's own subject, 4 options | The same 5 maths questions for every subject, 10 options |

The raw shift in a changed question therefore mixes the change in options with the
change in prompt. Group U is the only thing that separates them.

### 4.4 Access and size

| Source | Size | Access |
|---|---|---|
| MMLU results, first leaderboard | about 20 MB per model, 4 GB for 179 | Open |
| MMLU-Pro results, second leaderboard | about 330 MB per model, 59 GB for 179 | Terms accepted, working |

Files are read one model at a time and only question ID, correct/incorrect and
option scores are kept, so little disk is needed. Sizes are estimates from 14
sampled models.

### 4.5 Second and third pairs (Phase 5, optional)

| Pair | Kind of change | State |
|---|---|---|
| GSM8K to GSM-Symbolic | Same problem, new names and numbers | All 100 templates trace to GSM8K by text. No public per-model results found, so models would have to be run |
| HumanEval to HumanEval+ | Same problem, stricter grading | About 30 public sets of model answers, about 3 MB. Scoring means running untrusted generated code, so it needs a sandbox |

HumanEval+ is not an anchor problem in the usual sense: the tests only got stricter,
so scores can only fall. It is a useful extreme case.

## 5. Design

**Answer key.** Models are split into an "older" and a "newer" group. The link is
built pretending the older group took only MMLU and the newer group only MMLU-Pro.
Since every model actually took both, the true gap on the MMLU scale is known.

    link error = gap from the link − gap from the answer key

**Isolating the change (Q1).** Compare the shift in group O with the shift in group
U for the same models. Whatever is common to both, such as prompt wording or
software version, cancels.

**Threats and how each is handled**

| Threat | Handling |
|---|---|
| The two tests used different prompts and examples | Group U was asked under both, so subtract its shift, within subject. This assumes the prompt affects 4- and 10-option questions equally; a small direct run of both prompts can check that (log Q-003) |
| Tied top options, about 10% of MMLU-Pro answers, go to the first letter | Repeat without tied answers |
| Group U is not a random subset (8 maths questions against 720 in group O) | Compare within subject and within bands of original difficulty; report how balance changes |
| MMLU-Pro dropped questions that small models found easy, so survivors may look harder in MMLU than they are | Group U passed the same filter; also exclude the filtering models if they appear in our list |
| Models are not independent: many are merges or fine-tunes of the same base | Resample by model family; hold out whole families; repeat with one model per family |
| Weak models only guess: 9 of 40 pilot models do on MMLU-Pro, some giving one letter almost every time | Main set limited to MMLU 35 and above (proposed); repeat on all models and with a cut at 40 |
| Rasch has no guessing term, yet guessing is the suspected cause | Repeat with a model whose guessing floor is set by the option count |
| 14 subject areas are not one skill | Main analysis per subject group, then pooled |
| Models may have seen MMLU in training | Cannot be ruled out; both groups come from MMLU, so state it as a limit |

**Splits tested:** by release date, by model family, and random. Random splits are
the easy case and are never the headline.

## 6. Methods compared (Q3)

| | Method | Needs both versions run? |
|---|---|---|
| M0 | Compare raw scores directly | No |
| M1 | All kept questions as anchors | No |
| M2 | Drop anchors whose difficulty moved unusually | No |
| M3 | Drop anchors that fail the Rasch fit audit | No |
| M4 | Same number of anchors dropped at random (control for M2, M3) | No |
| M5 | Only unchanged questions (group U) | No |
| M6 | Correct for guessing using the option count | No |
| M7 | Straight line through total scores of k shared models | Yes, k models |
| M8 | Rerun k = 3, 5, 10 models and link through them | Yes, k models |

Links use Stocking–Lord and Haebara, with mean-mean as a simple check. Results are
reported in logits and in accuracy points, for average error and for near-tied pairs
of models, because high overall rank agreement can hide swaps between close models.

The wording is **linking**, not equating. MMLU-Pro is deliberately harder and has
other content, so scores are not interchangeable.

## 7. Criteria (frozen 2026-12-25)

The full rules, including every estimator, are in
[`analysis_rules.md`](analysis_rules.md). That file governs if the two differ.

| | Criterion | Value |
|---|---|---|
| **C0** | Models in the main analysis | MMLU score of at least 35; all models and a cut at 40 as sensitivity checks |
| **C1** | Link error large enough to matter | above 0.10 logits, with the 95% interval excluding zero |
| **C2** | A method "works" | error within 0.10 logits on both the date and the family split |
| **C3** | A screen "adds something" | beats M4, the random-removal control, on the same split |
| **C4** | Intervals | 95%, resampling model families, 1,000 resamples |
| **C5** | Main test for H1 | difference in shift, O minus U, within subject and difficulty band |

## 8. Go / no-go gates

| Gate | Requirement | State |
|---|---|---|
| **G1** | At least 90% of MMLU-derived questions match by text | **Passed**, over 99.9% |
| **G2** | At least 100 models with the same weights and no chat template | **Passed**, 179 with matching runs on both tests |
| **G3** | Both versions scored the same way | **Not met as written.** Same scoring, different prompts. Continue only with group U as control (log D-016) |
| **G4** | Our extracted results reproduce published scores within 0.5 points for the pilot models | **Passed** on all 40 pilot models, both tests, largest gap 0.001 points |
| **G5** | Group U moves less than group O by a detectable amount | **Passed.** O moves 1.24 logits more than U (1.16 to 1.39) |
| **G6** | The R pipeline reproduces the design simulation | **Passed** 2026-12-25 |
| **G7** | No published paper already answers Q1 to Q3 on this pair | Rechecked 2026-12-25, nothing found (log R-034). Recheck once more before submitting |

If G4 fails and cannot be explained, stop using the archives and consider fresh
runs. If G5 fails, report it and move the main question to the second pair.

## 9. Work plan

**Phase 0. Feasibility from public listings.** Done 2026-12-24.
Match questions, count models, check weights, size the pilot.

**Phase 1. Restore the toolchain and correct earlier claims.**
- 1.1 **Done.** Install R 4.5.1 and restore `renv.lock`; rerun `R/verify_equateirt.R`.
- 1.2 **Done.** Rebuild the design simulation in R (gate G6).
- 1.3 **Done.** Score links against the gap between the sampled models as well as the
  population gap. The claim that more than 20 anchors adds nothing was wrong. The
  August grid also had a random-number fault, now fixed and rerun (log X-004).
- 1.4 **Done 2026-12-25** (log R-037). RQ2: the outfit direction was chosen on the same 88 labelled items it was
  scored on. Add intervals and say so.
- *Done when:* checks pass and corrected notes replace the affected claims.

**Phase 2. Pilot on 40 models.** Done 2026-12-25.
- 2.1 **Done.** Accept the archive terms (account holder only).
- 2.2 **Done.** `python/fetch_v1_mmlu.py` and `python/fetch_v2_mmlu_pro.py`: one model at
  a time, keep correctness and option scores. Tested on 2 models.
- 2.3 **Done.** Prompts, examples, harness versions and dataset releases checked in the
  archived files (`python/check_mmlu_pro_versions.py`).
- 2.4 **Done.** Choose 40 models by a seeded rule, spread across ability and family.
- 2.5 **Done.** Reproduce published scores (gate G4).
- *Done when:* two complete 40-model tables exist and G4 is settled. The pilot looks
  at **data quality only**; O against U is not compared until section 7 is frozen.

**Phase 3. Main analysis (Q1, Q2).**
- 3.1 **Done 2026-12-25.** Freeze sections 5 to 7 (`notes/analysis_rules.md`).
- 3.2 **Done.** Get the remaining models: all 179.
- 3.3 **Done.** `R/anchor_shift.R`: shift by group, subject and difficulty (gate G5).
- 3.4 **Done.** `R/link_error.R`: link error under all three splits.

**Phase 4. Remedies (Q3).** Done 2026-12-25; the rule is in `results_v2.md`. `R/link_methods.R` runs M0 to M8 on held-out families and
later models, then turns the results into the link, correct or rerun rule.

**Phase 5. Second kind of change (Q4).** Done 2026-12-25 (log R-039 to R-043): GSM-Symbolic,
45 models. The pattern holds for answers without working. With working shown the drop is only
3 points, and scores are too high to test a link.

**Phase 6. Robustness.** Done 2026-12-25 except chat-template models, whose results would
need a new download. Guessing-floor and 2PL models, one model per family, strict
precision match, chat-template models, alternative splits.

**Phase 7. Write-up.** Recheck G7, then write. Negative results are reported in full.

## 10. Rules for exploring

- Anything looked at before section 7 is frozen is labelled **exploratory**.
- Dead ends are logged, not deleted.
- Psychometric results that support a claim come from R; Python handles data and
  design sketches.
- No question text is redistributed; saved tables hold IDs and counts only.
- Nothing is dropped after seeing results without a log entry saying so.

## 11. Revision log

| Date | Change | Reason |
|---|---|---|
| 2026-12-25 | Phase 5 closed: step-by-step mode finished | Log R-043 |
| 2026-12-25 | Phase 5 main mode done; the prediction of a mild shift was wrong; rule 3 changed to a straight line | Log R-039 to R-042, D-024 |
| 2026-12-25 | Task 1.4 closed; prompt test added; precision of the Phase 5 pair estimated | Log R-035 to R-038 |
| 2026-12-25 | Phases 3, 4 and 6 closed; G5 passed; G7 rechecked | Log R-026 to R-034 |
| 2026-12-25 | Pilot done; 179 models; G4 passed; C0 proposed | Log R-022 to R-025, D-018 |
| 2026-12-25 | MMLU-Pro pinned to its June 2024 release; counts rebuilt; 194 models; G3 not met as written; group K dropped | Archived runs checked question by question (log R-016 to R-021) |
| 2026-12-25 | Simulation table refreshed; G6 and tasks 1.1 to 1.3 closed | Converged Python fits, R rebuild, corrected August grid |
| 2026-12-24 | Version 2 created | Prior work moved; feasibility of MMLU to MMLU-Pro confirmed |
