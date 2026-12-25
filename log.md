# Project log

Everything done on this project from 2026-12-24 onward: decisions, actions,
results, mistakes and dead ends. Newest session last. Entries are never deleted;
a wrong entry is corrected by a later one that points back to it.

**Entry types:** `D` decision, `A` action, `R` result, `X` correction or dead end,
`Q` open question.
**Status:** `active`, `done`, `superseded by …`, `open`.

Work before this date is recorded in [`notes/decisions.md`](notes/decisions.md) and
[`notes/research_plan.md`](notes/research_plan.md). The short summary is in
[`context.md`](context.md), the plan in
[`notes/research_plan_v2.md`](notes/research_plan_v2.md).

---

## 2026-12-24: Project resumed, question revised, feasibility checked

### Direction

**D-001. Review the literature before building anything more.** `done`
The last commit was 2026-08-07 and the field had moved. A full review of work on
linking benchmark versions came first.

**R-001. The broad claim is taken.** `done`
Others have linked LLM benchmarks with item response theory, linked versions through
total scores, and tested whether shared questions behave the same way. Closest work:
Growing Pains (arXiv 2604.12843), Costa (2608.14903), Xiao and Cheng (2609.02899),
Zheng and Yang (2609.00482). Nothing found combines a real revision, a test of the
changed questions as anchors, a question-level link, and a check on models that took
both. Confidence moderate: ICLR 2027 submissions could not be read in full.

**D-002. Consider leaving the topic; decide not to.** `done`
Several other evaluation problems were compared. The strongest was too far from the
proposal and more practical than academic. It is parked as a possible side project
and is not part of this repository.

**D-003. Keep the proposal, change the question.** `active`
From "can validated anchors link versions?" to "when kept questions were changed, can
they still link the versions, how wrong is the link, and what fixes it?"
*Why:* it stays inside the original topic, survives the review, and gives a useful
answer whichever way it comes out.
*Alternatives rejected:* publish only the RQ1 audit (closest to existing work); a wide
study of many benchmarks (too much new data to learn at once).

**D-004. Say "linking", not "equating", for MMLU to MMLU-Pro.** `active`
Equating needs both tests to measure the same thing equally well. MMLU-Pro is harder by
design and has other content.

**D-005. Main pair is MMLU to MMLU-Pro.** `active`
*Why:* thousands of kept questions, hundreds of models that took both, and public
question-level archives. GSM8K to GSM-Symbolic and HumanEval to HumanEval+ stay as
optional later pairs because each is a different kind of change.

### Feasibility checks

**A-001. Read public question lists through the Hugging Face viewer API.** `done`
Script `python/fetch_hf_rows.py`. Six splits; row counts and checksums are in
`notes/data_provenance.md`. The script stops on missing pages, gaps or cut-off cells.

**R-002. Questions match almost perfectly (gate G1 passed).** `done`
Script `python/match_mmlu_pro.py`. Of 6,810 MMLU-derived questions, 6,766 (99.4%) match
on question and correct answer, 42 on question only, 2 not at all. 6,740 are clean:
exact, unique, same subject. This had been the biggest unknown.

**R-003. Few kept questions are truly unchanged.** `done`
Among the 6,740: 4,990 now have 10 options and 473 still have 4. Of the 473, 415 have
identical options in identical order. In the 10-option questions the options were also
reshuffled: only 1 kept the original four in the first four places, and the correct
answer kept its letter in 498 of 4,990.
*Consequence:* "more options" and "reshuffled options" cannot be separated here. The
effect must be described as the combined change.

**D-006. Use the 415 unchanged questions as a control group.** `active`
Any shift they show comes from how the test was run, not from the question. The effect
of the change is the shift in changed questions minus the shift in unchanged ones.
*Known weakness:* they are not a random subset (8 maths questions against 724 among the
10-option group), so comparisons are made within subject and difficulty band.

**R-004. 265 MMLU questions appear twice in MMLU-Pro.** `done`
The two copies differ in their options. Main analysis keeps one copy by a seeded rule.
The pairs are a small natural experiment worth a separate look.

**R-005. Both tests appear to have been scored the same way.** `superseded by R-020`
The current public task files use five examples and pick the most likely option letter
for both. The archived runs still need checking (plan task 2.3).

**R-006. 198 models are usable (gate G2 passed on the public tables).** `done`
Scripts `python/list_shared_models.py` and `python/check_same_weights.py`. 398 models
match by name; 220 used no chat template on either leaderboard; 198 have confirmed
identical weights, from 86 organisations. 144 also match on numeric precision, and 140
score above 15% on MMLU-Pro.

**D-007. Exclude models run with a chat template from the main analysis.** `active`
178 of 398 were run with a template on the second leaderboard, and the first almost
never used one. Including them would mix a change in testing with a change in the test.
They are kept as a sensitivity check.

**D-008. Compare weight files, not commit IDs.** `active`
Requiring the same commit left 67 models. Most differing commits did not touch the
weights, so comparing file fingerprints recovers 198. Models whose old files are gone or
whose format changed are left out, not assumed equal.

**R-007. The archives are large.** `done`
From 14 sampled models: about 20 MB per model for MMLU and 340 MB for MMLU-Pro, so about
4 GB and 67 GB for 198 models. The MMLU-Pro archive requires accepting terms.

**D-009. Pilot on 40 models before getting everything.** `active`
About 14 GB instead of 71 GB. The pilot checks data quality only, so the main comparison
stays unseen until the criteria are frozen.

**R-008. Design simulation: a link through changed questions could hide most of the
gap.** `done`, exploratory
Script `python/explore_changed_anchor_sim.py`. If guessing is the only thing that
changed, with a true gap of 0.5 logits, the linked gap is about 0.31 too small. More
models do not help and screening out outliers does nothing, because all anchors move
together. Rerunning 10 models brings the typical error to about 0.1. With unchanged
anchors the error is near zero.
*Limit:* this follows from an assumed mechanism and says nothing yet about real models.
To be rebuilt in R (gate G6).

**R-009. GSM-Symbolic can be traced to GSM8K.** `done`
All 100 templates match a GSM8K test question by text, 50 versions each. No public
per-model results were found.

### Corrections

**X-001. Earlier estimate of usable models was too high.** `done`
The first count was about 380 of 397 models matched by name. It ignored chat templates
and changed weights. The working number is 198.

**X-002. Draft plan had two wrong counts.** `done`
Maths questions in the unchanged group were written as 15 (that is the count for all 473
four-option questions; the right number is 8), and group P as about 1,280 (right: 1,335).
Found by recomputing every count from the saved tables.

**X-003. The first leaderboard's "Flagged" column is unusable.** `done`
It is True on all 7,260 rows. Only the second leaderboard's column is used; none of the
198 models is flagged there.

**D-010. Two August notes disagree on the pooled MMLU fit; the later one stands.** `done`
`notes/decisions.md` called the convergence warning harmless. `research_plan.md` section
4.5 shows the fit never left its starting values. The older entry is now marked as
superseded.

**Q-001. Does "more than 20 anchors adds nothing" hold?** `open`
The August simulation scored links against the difference between two *populations* of
models, so its error floor reflects which models were sampled. A separate rough check
against the gap between the *sampled* models found error falling from 0.079 with 5
anchors to 0.026 with 40, at 395 models. Plan task 1.3 settles this in R. Until then the
claim in the README should not be quoted.

**Q-002. Are the RQ2 comparisons too favourable to our method?** `open`
The outfit direction was chosen on the same 88 labelled questions used to score it, and
no intervals were given. Plan task 1.4.

### Records

**A-002. Wrote plan v2, this log and `context.md`.** `done`
`notes/research_plan.md` is kept as written, with one line added to its revision table.

**A-010. Wrote and tested the linking code.** `done`
`R/linking_functions.R`, `R/link_methods.R`, tests in `R/test_linking_functions.R`. All pass:
difficulties within 0.007 of mirt, links identical to equateIRT, and simulated data with
a known shift, no shift, and guessing only. All 179 models reproduce both published
scores from the assembled table (`R/build_pair_data.R`). After removing duplicates there
are 388 U, 4,798 O and 1,296 P questions. Small clarifications made before any comparison
are listed in section 8 of `notes/analysis_rules.md`.

**R-026. Changed questions got much harder than unchanged ones (H1 supported, G5 passed).** `done`
O minus U is 1.24 logits (95% 1.16 to 1.39), P minus U 0.59 (0.49 to 0.70). Eighteen checks
give 1.05 to 1.34. With a guessing floor it is 0.78. The design simulation, which assumed
guessing only, had predicted about 0.31, so the real effect is four times larger.
82% of O questions got harder, against 58% of U.

**R-027. The shift does not clearly depend on ability (H2 not supported).** `done`
Slope −0.09 per logit, 95% −0.20 to 0.01.

**R-028. Linking through all kept questions gets the direction wrong (H3 supported).** `done`
Date split: true gap 0.57 logits, error −1.06 (−1.34 to −0.74), or −14.7 MMLU points.
Family split RMSE 1.15, random split 1.10.

**R-029. Screening does not fix it (H4 supported).** `done`
Dropping outliers: −0.93 on date, RMSE 1.19 on families. Fit audit: −0.93 and 1.01 (broad),
−0.87 and 0.87 (strict). The fit audit does beat random removal on both splits (C3), by 0.13
to 0.27, but the date interval for that advantage includes zero. Outlier removal beats random
on date only.

**R-030. Unchanged questions and reruns come close; neither passes C2.** `done`
Unchanged questions: −0.14 on date, RMSE 0.18 on families. Rerunning 10 models: RMSE 0.09
and 0.12, against a limit of 0.10. H5 is supported: reruns beat every screen on both
splits. A guessing floor in the model does not help enough (−0.96; RMSE 0.73).

**R-031. Reruns are not clearly better than unchanged questions.** `done, exploratory`
The frozen rule for M8 varies only which old models are drawn. Resampling families as well
(`R/link_robustness.R rerun`) gives 0.08 (−0.02 to 0.38) for 10 models, as wide as the
interval for unchanged questions. On random splits unchanged questions are off by −0.17
(−0.23 to −0.10) and reruns by 0.01. The prompt difference (R-020) is the likely reason.

**R-032. The added options account for most of the shift.** `done, exploratory`
`python/map_original_options.py` finds the original four options among the ten, and
`R/rescore_original_options.R` picks each model's favourite among those four from stored
scores. O accuracy goes 46.0% (MMLU), 27.1% (MMLU-Pro), 41.3% (original four only); U goes
44.3%, 41.9%. O minus U falls from 1.24 to 0.16. One O question could not be mapped.
Linking this way leaves an error of −0.26 on date, 0.30 on families.

**R-033. Robustness.** `done`
Seven other model or question sets, one model per family (19 models) and a 2PL all give
the same picture: M1 between −0.81 and −1.18. Table in `notes/results_v2.md`. An
independent Python version written from the per-model files agrees: true gap 0.571, M1
with simple means −1.05, reruns of all older models 0.08.

**X-010. Faults found and fixed during the main analysis.** `done`
- The first solver for the guessing-floor model did not settle. Replaced by a grid search;
  tests pass.
- In resamples, models left out broke the M6 average, so only 1 of 1,000 was usable. Fixed,
  and the script now stops if more than 2% fail. Final run: 1,000 of 1,000.
- A job waited for another by name and matched itself, so it never started. Run directly.
- The 2PL settles only to 0.002 with the middle prior and not well with a loose one; the
  loose one was dropped. Results differ by under 0.1 between the two kept.
- A draft said nearly all changed questions got harder. The figure is 82%.

**R-034. Novelty recheck (gate G7).** `done, moderate confidence`
Nothing found that tests changed questions as anchors across a real revision, or measures
link error against models that took both. Closest new items:
- arXiv 2608.14903 (August 2026) compares MMLU and MMLU-Pro using total scores of six
  systems, no shared questions, and calls for designed anchor panels. Useful support.
- arXiv 2611.31261 (November 2026) tests anchors across translations of MMLU and MGSM.
  Not a conflict: it uses anchors only to flag shifted questions between languages, and
  has no version link, link error or remedies. First 40% read in full, the rest summarised.
- arXiv 2609.09372 (September 2026) fits MMLU alone.
Papers under review elsewhere cannot be seen.

**D-021. Decision rule adopted for this pair.** `active`
Do not link through changed questions. Link through unchanged ones if there are a few
hundred and the prompt is the same. Otherwise rerun at least 10 older models from several
families. It rests on one pair and is stated that way.

### Next

| | Needs |
|---|---|
| Q-003: run a few small models under both prompts | Downloading small models to this Mac |
| Phase 5: a second pair (GSM8K to GSM-Symbolic) | Running models; downloads and compute time |
| Task 1.4, Q-002: uncertainty for RQ2 | Downloading the August data again, about 0.5 GB |
| Commit and push | The project owner's go-ahead |
| Paper draft (Phase 7) | Decision on whether Phase 5 comes first |
