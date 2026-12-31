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

**Q-002. Are the RQ2 comparisons too favourable to our method?** `closed by R-037`
The outfit direction was chosen on the same 88 labelled questions used to score it, and
no intervals were given. Plan task 1.4.

### Records

**A-002. Wrote plan v2, this log and `context.md`.** `done`
`notes/research_plan.md` is kept as written, with one line added to its revision table.

### Next, waiting on a decision

| | Needs |
|---|---|
| Install R 4.5.1 and restore packages (task 1.1) | Go-ahead to install software |
| Accept the MMLU-Pro archive terms (task 2.1) | Account holder, in person |
| Get pilot results for 40 models, about 14 GB (task 2.2) | Go-ahead, after the terms |
| Freeze criteria in plan section 7 (task 3.1) | Review of the proposed values |

### R setup

**D-011. Install R 4.5.1 from CRAN's official installer, not through `rig`.** `active`
Homebrew no longer lists the `rig` cask named in the README. The installer gives the same
R build. A conda R was rejected because it does not match the ready-made CRAN packages.

**A-003. Downloaded and verified the installer.** `done`
`R-4.5.1-arm64.pkg`, 101 MB, from `cran.r-project.org`. Signed by R's macOS maintainer
and accepted by Apple's checks. SHA-256
`38a0035f72e12711748107075b842e01639f4aef027f045a492d83ab1a66d690`.
The install itself needs an administrator password, so the account holder runs it.

**R-010. No compiler should be needed for the packages.** `done`
Of the 85 packages in `renv.lock`, 78 exist ready-made at the exact locked version in
the 2026-08-06 package snapshot. The other 7 (MASS, Matrix, class, cluster, lattice,
mgcv, nlme) are bundled with R; whether the bundled versions match is checked after
the install.

---

## 2026-12-25: R working, August simulation corrected

**A-004. R 4.5.1 installed and all locked packages restored.** `done`
The account holder ran the installer. The 7 bundled packages match `renv.lock` exactly;
the rest came ready-made from the 2026-08-06 snapshot. `R/verify_equateirt.R` passes:
A = 1.210612, B = −0.1424233, the same as in August.
*Open detail:* `R/rq1_dimensionality.R` uses the package `psych`, which was never added
to `renv.lock`. It has to be added before that script is rerun.

**X-004. The August simulation reused random numbers, which made links look too
accurate.** `done`
*How it was found:* a new script gave an error of 0.107 with 5 anchors and 395 models
where August had 0.084. Running both versions 1,500 times gave 0.104 against 0.088, far
beyond chance.
*Cause:* `simdata()` in mirt 1.46.1 draws responses without moving R's random number
state forward. The August scripts called it twice in a row, so the second group's
abilities reused the numbers behind the first group's answers. In a direct test the first
group's error on its first two items correlated 0.39 and 0.38 with the second group's
average ability. With other numbers drawn in between, the correlation vanished.
*Source check:* the version 1.46.1 code has no call that syncs the state. The author has
fixed it in the development version. The latest release (1.49,
checked in its source) does not include the fix.
*Fix:* a separate seed for the second group in `R/sim_grid.R` and `R/sim_insurance.R`.
The August grid code then gives 0.107 over 1,500 runs.
*Not affected:* the RQ1 and RQ2 null calibrations. They set a new seed before each single
`simdata()` call. No real-data result used the faulty path.

**A-005. Reran both August grids, 7,200 and 3,200 runs, no failures.** `done`
Error relative to the sampling limit, averaged over model counts:

| Anchors | August | Corrected |
|---|---|---|
| 5 | 1.21 | 1.45 |
| 10 | 1.10 | 1.29 |
| 20 | 1.03 | 1.17 |
| 40 | 1.00 | 1.07 |

An error below 0.05 now needs more than 1,000 models; August said 800 to 1,000. Old
numbers remain in the Git history. Corrected in the README, the threshold note and its
script; the Figure 4 note is marked as superseded.

**R-011. "More than 20 anchors adds nothing" is wrong (closes Q-001).** `done`
Script `R/anchor_count_targets.R`, which does not use `simdata()`. Against the gap
between the models actually compared, error keeps falling:

| Anchors, 395 models | Error against population shift | Error against the sampled models |
|---|---|---|
| 5 | 0.107 | 0.082 |
| 10 | 0.084 | 0.048 |
| 20 | 0.082 | 0.043 |
| 40 | 0.076 | 0.026 |
| 80 | 0.076 | 0.021 |

There were two separate problems: the random-number fault, and scoring against the
population shift, which hides the gain behind the luck of which models were drawn.

**D-012. Score links against the models actually compared.** `active`
This is the target for all version 2 work. A benchmark comparison is about specific
models. The population target is reported only where it is the real question.

**D-013. Reseed before every `simdata()` call, and stay on mirt 1.46.1.** `active`
Changing the package version would mean rechecking every August result. New scripts
generate responses directly where they can.

**X-005. The Python design sketch stopped some fits too early.** `done`
R and Python differed by about 0.01 logits in one setting. The Python fit had a limit of
60 steps. With full convergence the two agree on all 12 comparisons. The headline is
unchanged: about 0.31 of a 0.5 logit gap is hidden, and screening does not help.

**R-012. The design simulation holds up in R (gate G6 passed).** `done`
Script `R/design_changed_anchor_sim.R`, separate code and random draws.

**X-006. Wrong value written to the README and caught.** `done`
The single-run check was first entered as B = −0.500, which is the true value. The
estimate is −0.538 with a standard error of 0.082.

### Two-model test of the archives

**A-006. Archive terms accepted by the account holder.** `done`
One acceptance covers all 4,500 result pages: they share one gated collection. Checked by
opening a second model's page.

**A-007. Wrote `python/fetch_v1_mmlu.py` and ran it on two models.** `done`
Mistral-7B-v0.3 and Meta-Llama-3-8B, both with confirmed identical weights. Raw files are
deleted after reading; what is kept is about 0.4 MB per run in `data/runs/` (not in Git).
Tools are in `.venv/` (not in Git): huggingface_hub 1.8.0, pyarrow 21.0.0, numpy 2.0.2.

**R-013. MMLU results reproduce the published scores (half of gate G4).** `done`

| Model | Our score | Published | Unmatched questions |
|---|---|---|---|
| Mistral-7B-v0.3 | 63.463 | 63.463 | 0 |
| Meta-Llama-3-8B | 66.495 | 66.495 | 0 |

**X-007. The first archive stores questions in a shuffled order.** `done`
The first version of the script assumed dataset order, and its text check failed on nearly
every question. Questions are now matched by full text within subject. Without that check
the results would have been scrambled while the total score still looked right.

**D-014. Choose the run that reproduces the published score, not the latest.** `active`
Llama has three complete runs. The latest scores 66.705, which matches the float16 entry;
the bfloat16 entry we use is 66.495. Precision would otherwise change without notice.

**R-014. Rerunning the same model changes few answers.** `done`
Across Llama's three runs, correct or incorrect differs on 1.8% to 2.7% of questions, and
the chosen option on 2.8% to 4.1%. This is the noise floor for one model: shifts between
versions must be judged against it. One model only so far.

**R-015. Archived prompts have five examples and compare the four option letters.** `done`
Seen directly in the files for both models. Each prompt opens with a line naming the
subject. Whether the MMLU-Pro prompt has a similar line is still to be checked (R-005).
*Later:* it does not; see R-020.

**A-008. Archive sign-in done; wrote `python/fetch_v2_mmlu_pro.py`.** `done`
The account holder signed this Mac in with a read-only token. The script reads one
model's MMLU-Pro run, checks every record, keeps scores only, and deletes the raw file.

**R-016. MMLU-Pro results reproduce the published scores (gate G4 passed on two models).** `done`

| Model | Our score | Published | Problems in 12,032 records |
|---|---|---|---|
| Mistral-7B-v0.3 | 29.530 | 29.530 | 0 |
| Meta-Llama-3-8B | 32.098 | 32.098 | 0 |

**X-008. We had matched against the wrong release of MMLU-Pro.** `done`
The first extraction reproduced the score but failed the question check: 651 questions
differed in text or options from our copy, and 205 in the answer letter. Our copy was
today's release; the leaderboard ran in 2024. The score alone would not have shown this.

**R-017. MMLU-Pro was edited repeatedly under one name.** `done`
Script `python/check_mmlu_pro_versions.py`, output `results/mmlu_pro_versions.csv`. The
leaderboard stored a hash of every question, prompt and answer but not the release.
Recomputing that hash for each public release identifies the one each run used. The
chosen runs span six releases, from 11 June to 27 November 2024. 38 questions were
edited in that window, 27 of them from MMLU. Far more were edited after the last run
used here, starting with 171 in April 2025.
*Why it matters:* this is the problem the project studies, inside a single "version".
It is worth a short section in the paper.

**D-015. Pin the 11 June 2024 release (`241199e1`) and drop the 38 questions edited while
the leaderboard ran.** `active`
Every remaining question had the same text, options and answer for every model. 20 clean
questions had their answer changed by the authors later. They stay in, are flagged
`answer_fixed`, and are removed in a sensitivity check.

**R-018. Question map rebuilt; matching improved (replaces the counts in R-002 to R-004).** `done`

| | Before | Now |
|---|---|---|
| Exact matches of 6,810 | 6,766 | 6,808 |
| Clean questions | 6,740 | 6,755 |
| Four to ten options (group O) | 4,990 | 5,004 |
| Unchanged (group U) | 415 | 417 |
| Other changes (group P) | 1,335 | 1,334 |
| Used twice | 265 | 273 |

Group K (answer changed) had 42 questions and now has 1. Nearly all were later corrections
by the MMLU-Pro authors, not differences from MMLU at the time. The group is dropped.

**R-019. 194 models remain (replaces 198).** `superseded by R-022`
Output `results/shared_models_runs.csv`, using rows where `chat_template` is False. 195 of the 198 have a full run that reproduces
the published score. gpt2 has none that matches; Mixtral-8x22B-v0.1 and
speechless-codellama-34b-v2.0 have no full run. Rhea-72b-v0.5 is removed because its
matching run used a chat template although the public table says otherwise. Of the 194:
84 organisations, 141 with the same precision on both tests, 138 above 15% on MMLU-Pro.

**R-020. The two tests were not run the same way (corrects R-005; gate G3 not met as written).** `done`

| | MMLU, first leaderboard | MMLU-Pro, second leaderboard |
|---|---|---|
| Scoring | Most likely option letter | Same |
| Number of examples | 5 | 5 |
| Opening line naming the subject | Yes | No |
| Which examples | From the question's own subject, 4 options | The same 5 maths questions for every subject, 10 options |

So a philosophy question that did not change at all was still asked after five maths
problems the second time. One of the five examples also had a typo changed in July 2024.

**D-016. Keep the pair, but treat the control group as essential.** `active`
The raw shift in changed questions now mixes two things: the options changed, and the
test was given differently. Group U was given both ways without changing, so it measures
the second. The comparison of O with U was already the main test. It is now the only
route to a claim about changed options. A link built on the archives as released is still
a fair test of what a leaderboard reader faces.

**Q-003. Does the prompt change affect 4-option and 10-option questions equally?** `closed by R-035`
Subtracting U from O assumes it does. The archives cannot check this. A small direct test
could: run a few small models on the same questions under both prompts.

**R-021. About one MMLU-Pro answer in ten is a tie.** `done`
Scores were stored at low precision, so the top option was shared on 1,158 (Mistral) and
1,275 (Llama) of 12,032 questions, against 891 and 105 of 14,042 on MMLU. The leaderboard
takes the first tied option, which favours A. Ties are flagged in our tables, and results
will be repeated without them.

### Pilot on 40 models

**A-009. Pilot started with the project owner's go-ahead.** `done`
About 13 GB read, 33 MB kept. Scripts `python/choose_pilot_models.py`,
`python/fetch_models.py`, `python/pilot_quality.py`.

**D-017. Pilot models chosen by a seeded rule fixed before seeing any question-level data.** `active`
Eight equal bands of MMLU score, five models from each in seeded order, at most two per
organisation and four per architecture-and-size group. List in `results/pilot_models.csv`.

**X-009. The first archive has at least three file layouts.** `done`
Some 2023 runs keep results in a flat column, and one stores numbers as text. Read as
text, one model showed 7,275 false mismatches. The checks stopped it. The reader handles
all three, and also records examples per prompt and tokens cut. All MMLU tables were made
again with the final script.

**R-022. 179 models have a complete, matching run on both tests (replaces 194).** `done`
`python/check_mmlu_runs.py` checked the MMLU side for all 194: 8 have no complete run, 2
have no archive, and 5 have a run that misses the published score (by 0.02 to 0.57
points). All 15 are dropped. Two were in the pilot (StableBeluga2, K2). The same seeded
order replaced them with SOLAR-10.7B and Mixolar-4x7b. Of the 179: 81 organisations, 130
with the same precision on both tests.

**R-023. All 40 models reproduce the published scores on both tests (gate G4 passed).** `done`
The largest gap is 0.001 points. No question, option or answer mismatches in 40 x 26,074
records. Every option score is present and finite.

**R-024. Nine of the 40 only guess on MMLU-Pro.** `done`
Pure guessing would score 11.1% there. Nine models are not clearly above it (z below 3).
All nine score under 31 on MMLU. Several mostly repeat one letter: nucleus-22B picks A on
97% of MMLU-Pro questions. Such models look alike because they share a habit, not a
skill: nucleus-22B and Qwen1.5-0.5B (84% A) agree on 95% of questions. In a Rasch model
they would make questions look easy or hard according to where the answer sits.

**D-018. Main analysis uses models scoring at least 35 on MMLU.** `active, adopted in D-019`
That keeps 134 of 179 models from 63 organisations, and none of them is at guessing level
on MMLU-Pro. The cut uses the MMLU score only, so it does not select on the outcome. It
was chosen after seeing total scores but no question-level comparison. The full set and a
cut at 40 (127 models) become sensitivity checks.

**R-025. Smaller quality issues.** `done`
- Ties are uneven: median 3.5% of MMLU-Pro answers, but 45% for gemma-7b and about 30%
  for three others. R-021 generalised from two models that were above the median.
- 12 of the 40 used different numeric precision on the two tests.
- 11 of the 40 had some MMLU prompts cut to fit, up to 19% for gpt2, about 3% for the rest.
  The second archive does not record cuts. From text length, only gpt2 should be affected.
- Some pilot models are close relatives: Mixtral_7Bx2 and Calme-4x7B give the same result
  on 93% of MMLU questions. This supports resampling by model family (C4).
- 1,152 MMLU-Pro and 43 MMLU questions were answered correctly by no pilot model. They
  cannot be placed on a scale from this sample.

### Main analysis

**D-019. Criteria frozen.** `active`
The project owner said to carry the plan through without pausing. The criteria were frozen
as recommended, including the MMLU cut at 35 (D-018) and the 0.10 threshold. Everything is
written out in `notes/analysis_rules.md`, with estimators, splits and what would count
for or against each hypothesis. No question-level comparison had been run at that point.

**D-020. Models grouped into 34 families, 19 in the main set.** `active`
`python/assign_families.py`, `results/model_families_v2.csv`. Based on each model's
configuration and declared base, not only its name, with 32 named exceptions and reasons.
Different sizes of one generation count as one family, which widens intervals. Mistral 7B
descendants are 47 of the 134, so results are also reported without them.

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
(−0.23 to −0.10) and reruns by 0.01. The prompt difference (R-020) was the first guess; see R-036.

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

**A-011. Work committed and pushed; three small models approved for the prompt test.** `done`
The project owner approved the push, the model downloads (Qwen2-1.5B, Qwen1.5-1.8B,
stablelm-3b-4e1t, 12.4 GB) and the August RQ2 data.

**D-022. Design of the prompt test for Q-003, written before running it.** `active, exploratory`
`python/prompt_test.py`. Each model answers all 388 U questions and 1,500 random O
questions under both prompts (MMLU's: subject line and five same-subject examples;
MMLU-Pro's: five fixed maths examples). O questions are asked in both their 4-option and
10-option forms. First check: the two combinations that the leaderboards also ran must
agree with the archived answers.
- *Measure:* how much harder each form gets when the prompt changes, in logits of accuracy.
  Bias = (10-option O) minus (U).
- *Rule:* if the three-model average bias is under 0.25 in size (a fifth of the 1.24 result),
  subtracting U is good enough. Otherwise Q1 is restated with the correction.
- Also reported: 10-option against 4-option form under one and the same prompt, which needs
  no control group.

**X-012. Part of this log was dropped by a faulty edit, then restored.** `done`
An edit replaced everything after the first "Next" heading instead of the last, which
dropped D-011 to D-020 and A-003 to A-009. The first public version had the gap. It was
rebuilt by replaying every recorded edit and checked against 49 headings and the last 60
lines printed before the loss. No decision or result changed.

**R-035. The control group does its job in three small models (closes Q-003).** `done, exploratory`
`python/prompt_test.py`, `R/prompt_test.R`. Average bias 0.09 logits (−0.07 to 0.23), under the
0.25 limit set in D-022. By model: −0.02, −0.01 and 0.29 (stablelm-3b, at 11 to 14% on
10-option questions, close to guessing). With the prompt held fixed, going to 10 options
costs 0.92 (MMLU prompt) or 0.98 logits (MMLU-Pro prompt). Our runs match the archives:
same pick on 95 to 99.5% of MMLU and 92 to 95.5% of MMLU-Pro questions, accuracy within
0.8 points.

**R-036. The leftover shift in unchanged questions is mostly a Mistral 7B matter.** `done, exploratory`
Average logit drop on U: 0.19 for the 47 Mistral 7B models, 0.03 to 0.08 for the other
families with at least 8 models. This fits M5 improving from −0.14 to −0.02 without that
family. No Mistral model was in the prompt test, so the cause is unknown.

**R-037. Error ranges for RQ2 (task 1.4, closes Q-002).** `done`
`R/rq2_uncertainty.R`; needed one 1.7 MB file, not 0.5 GB. August's figures reproduce.
Their ranking is better than ours beyond chance (AUROC +0.064, 0.028 to 0.101). Our higher
precision is not established (+0.039, −0.008 to 0.087) and F1 is a tie. Choosing the
direction on the same labels added under 0.01 AUROC. `notes/rq2_interpretation.md` corrected.

**X-011. Faults in the prompt test, fixed before the final runs.** `done`
- bfloat16 on this Mac strays from full precision; only 91.5% of picks matched. float16 does
  better (96.7% in the same trial) and is used.
- The run used 28 GB of memory. Batches are now capped and the cache is freed. Repeating
  1,168 answers gave the same pick every time.

**R-038. The second pair could detect a moderate error, not a small one.** `done, design only`
GSM8K and GSM-Symbolic share only 100 problems. `R/design_second_pair.R`: with 40 models and
5 renamed copies per problem the link error is known to about ±0.10 (one standard
deviation), so an error of 0.3 would show and one of 0.1 would not. It needs 24,000 answers.
At OpenRouter's public prices on 2026-12-25 the 40 cheapest non-reasoning models would cost
about 2 dollars, at 250 output tokens per answer. Strong models get nearly everything right
on GSM8K, so weaker ones must be favoured.

### Second pair

**D-023. Run GSM8K to GSM-Symbolic with a 10 dollar limit.** `active`
Approved by the project owner, who also gave standing permission to push finished work.
Rules are frozen in `notes/analysis_rules_pair2.md` before any model was asked anything.

**X-013. The obvious design would have given a false finding.** `done`
`R/design_second_pair.R` with easier problems: when models get 88% right, the link shows an
error of −0.29 although nothing changed. Hosted models do about that well on GSM8K when they
show their working. So a pilot on original problems picks the way of asking that brings
accuracy closer to 50%, and every link error is reported beside a no-change link (the same
problems asked twice).

**A-012. Models chosen, runner and analysis written and tested.** `done`
45 models from 10 families (`results/pair2_models.csv`), one fixed provider each. Estimated
cost 1 dollar for direct answers and 5 for step-by-step. `python/pair2_run.py` passed its test on
a fake local server: retries, no repeated questions, stops at the limit. `R/pair2_analysis.R`
recovers a known shift of 0.5 within 0.02 at four difficulty levels, with a spread of about
0.08 per run. A full dry run on made-up replies worked and its output was deleted.

**A-013. Second pair run, main mode.** `done`
Pilot on original problems only: 18.7% right with direct answers, 88.9% step by step. Direct is
closer to 50%, so by the frozen rule it is the main mode. 45 models gave 31,487 of 31,500
answers for 0.75 dollars. The 13 missing are from Llama 3.2 3B, which scores 7% and is left out
by the rule. 37 models from 9 families remain; the other eight score under 10%.

**R-039. Changing names and numbers also breaks the link.** `done`
`R/pair2_analysis.R direct`. Copies are 1.01 logits harder (0.70 to 1.36); the original asked
again moves 0.02. M1 on the date split is −1.25 (−1.78 to −0.61), 1.21 over family splits. The
same link with nothing changed gives 0.02. By the frozen table: "also distorts the link".
997 of 1,000 resamples valid. Separate Python version: shift 1.09, M1 −1.18.

**R-040. The prediction for the second pair was wrong.** `done`
We predicted a shift much smaller than 1.24, wrong if above 0.6. It is 1.01. We assumed new
numbers were a mild change. They are not when models must answer without working: 81% of the
copies have a larger answer than their original (median 90 against 37).

**R-041. What explains the shift?** `done, exploratory`
`R/pair2_checks.R`, `python/pair2_sizes.py`.
- Answer key: fine. With working shown, models get most copies right (partial data then; see R-043).
- Number size: holding it fixed lowers the shift from 1.12 to 0.77 (0.40 to 1.16).
- Recall of the original answer: no sign. Wrong replies match it 1.5% of the time, and another
  copy's answer 1.4%.
- Replies cut off: leaving out the three models with over 5% cut off changes M1 from −1.25 to
  −1.19.
- Very hard problems: other treatments give M1 from −1.05 to −1.49.

**R-042. Rerunning models with a constant shift fails in the second pair.** `done`
M8 with 10 models: 0.45 on date and 0.44 on families, against 0.09 and 0.12 in the first pair.
The straight line (M7) gives 1.3 and 1.6 points, against 2.1 and 2.3 in the first pair. Weaker
models seem to lose more logits, but the interval includes zero (−0.42 to 0.11 per logit).

**D-024. Working rule 3 now says: rerun at least 10 models and fit a straight line.** `active, exploratory`
A constant shift was better in the first pair and far worse in the second; the line stayed
within about 2.3 points on both splits of both. This was chosen after seeing the results.

**X-014. Two faults during the runs.** `done`
- OpenRouter refused step-by-step requests because it reserves the highest possible cost of
  every request in progress. The runner treated this as final and stopped. It now waits and
  retries on that message only, and runs fewer models at once. Self-test passes.
- The step-by-step run was stopped at 8,476 of 31,500 answers (0.97 dollars) to stay within
  the credit available. Before a run, check the credit as well as the key's own limit.

**A-014. Step-by-step mode finished.** `done`
45 models, 31,500 answers. Both modes together cost 5.68 dollars.

**R-043. With working shown, new names and numbers cost only about 3 points.** `done`
`R/pair2_accuracy.R` (accuracy only, as the frozen rules say). All 45 models: 89.1% to 85.9%, a
drop of 3.2 points (0.8 to 6.0). The 37 models of the main analysis: 2.0 points (−0.2 to 4.5).
Without working the drops are 9.1 and 10.3. Asking the originals again moves accuracy by under
0.2. Leaving out replies that hit the length limit gives 2.6 instead of 3.2. A separate Python
version gives the same accuracies.
*Consequence:* the broken link in R-039 is claimed only for answers without working. 34 of the
45 models score over 90% with working shown, too high for the link test.

### Critical review and plan v3 (2026-12-26)

**A-015. The study was reviewed critically before any write-up.** `done`
One reviewer read the rules, code and tables and recomputed the main numbers. Two literature
and data searches ran beside it. No wrong table value was found.

**R-044. Corrections that followed.** `done`
Each was recomputed here before being accepted (`R/explore_fair_reruns.R`).
- *Reruns in pair 2 (R-042).* A single logit shift misses by 6.5 points, but the comparison was
  unfair: the straight line had a slope and the shift did not. With a slope the error is 3.0 on date
  and 2.0 on families. Ability is more spread out on the copies.
- *Control in pair 2 (R-039).* Asking twice is too easy a control: 93% of numbers repeat. Treating
  one copy as the old form and the others as the new gives errors of −0.38 to 0.04.
- *Points in pair 2.* M1 is −10.0 points, not −11.4. The first figure was computed differently from
  pair 1.
- *Individual models.* Never reported before. Unchanged questions order old/new pairs within 2 points
  correctly 55% of the time, reruns 78%. "We cannot say which is better" was wrong for this use.
- *Guessing correction.* Removes over half the error in points; the logit figure hid that.
- *Arithmetic.* The error of a link must be close to minus the average move of its anchors. Now said.

**R-045. When does a screen stop working?** `done, exploratory`
`R/explore_screen_limit.R`. With 300 anchors, dropping outliers holds the error near 0.1 logits up to
about 20% changed on the date split and does worse on families (0.15 at 10%, 0.23 at 20%). At 50%
changed it is 0.34 and 0.53.

**R-046. How small can a bridge be?** `done, exploratory`
`R/explore_bridge_cost.R`. Ten old models spread over the score range, rerun on 300 random
questions, give a group error of 1.6 points (date) and 1.8 (family), against 1.1 and 1.3 with all
12,032.

**R-047. Closest papers read in full.** `done`
arXiv 2604.12843 links through identical questions only. arXiv 2608.14903 asks for designed panels of
shared models but tests none. The bridge design question looks open, moderate confidence.

**D-025. Plan v3 adopted; the paper waits.** `active`
`notes/research_plan_v3.md`. New question: when can kept questions link two versions, and otherwise what
is the cheapest bridge that can be trusted?

**D-026. Development and confirmation data are separated.** `active`
Everything opened so far is for development. Chat-template models, modern models, MMLU-Redux and
HumanEval+ stay closed until `analysis_rules_v3.md` is frozen and pushed.

**D-027. D-024 withdrawn.** `active`
Rule 3 is now: rerun at least 10 models spread over the score range, with a slope. Still exploratory.

**R-048. Which bridge is best?** `done, development data`
`R/bridge_grid.R`, both pairs, 2 to 15 models, 50 to all questions, three ways of picking models. No
method wins everywhere: logit links do best on MMLU, score links on GSM. By the worst of four cells
at 10 models and 300 questions: equipercentile 1.7 points, shift in points 2.2, logits with slope 2.3,
line 2.3, logit shift 6.6. Taking models from different families helps a little. Five models cost
about 0.7 points more. Unchanged questions plus 10 reruns do best on MMLU (0.9 and 1.5).

**R-049. What do screens add?** `done, development data`
`R/anchor_grid.R`. With 300 anchors on family splits, the outlier screen adds error when nothing changed (0.14
logits against 0.04). A trimmed mean stays under 0.10 up to about 10% changed. On the date split the
screen drops 22 to 25% of anchors whether none or all of them changed, so its result is no warning.

**A-016. Gate G8 passed.** `done`
Separate Python code from the per-model files: recipe error 1.23 and 1.63 points against 1.26 and 1.66
in R; anchor errors agree within about 0.04 logits, with small differences in the screen used.

**D-028. Recipe and rules frozen (gate G9).** `active`
`notes/analysis_rules_v3.md`. The recipe is E10: 10 older models spread over the score range, 300
questions, equipercentile link. The project owner approved the two downloads and up to 20 dollars of
model runs.

## 2026-12-26 · Confirmation tests

**X-015. MMLU-Redux 2.0 opened (gate G10 passed).** `done`
`python/fetch_redux.py`, one fixed commit, CC BY 4.0, text kept out of Git. 5,690 of 5,700 questions match ours
(99.8%). 5,321 of them keep their key, 100 get one new key, 269 are left out as faulty.

**D-029. How Redux corrections are read.** `active`
Written into the rules before any link was computed: `ok` means unchanged; `wrong_groundtruth` with exactly one
option given means a new key; the rest is left out.

**R-050. A1 fails, A2 holds.** `done, frozen test`
`R/redux_analysis.R`. Linking MMLU to Redux through all kept questions is off by 0.19 logits (0.01 to
0.40; 2.2 points) on the date split and 0.11 on families. The rule asked for 0.10 on both, so "light revisions
are safe to link" is **not supported**, against our prediction. Dropping outliers is worse on both (0.22 and
0.56), so "screening is not needed" is supported. Reading the raw score as if nothing had changed is off by
1.4 and 1.3 points, less than any link gives on the date split.

**R-051. The link is off even when nothing changed.** `done, exploratory`
Added after seeing R-050. With the 5,321 unchanged questions as *both* versions, the link is off by 0.13 logits
(1.5 points) on the date split and 0.09 on families; dropping outliers gives 0.20 and 0.56. So most of the error
in R-050 is what this method leaves with no change at all, and the 0.10 rule could not have been met
on the date split. The revision itself adds about 0.06.

**A-017. Separate check of R-050 and R-051.** `done`
Own Python code: 0.19, 0.22, 0.22 and 0.11, 0.56, 0.19 for Redux; 0.13, 0.20, 0.19 and 0.09, 0.56, 0.19 with no
change. R and Python agree within about 0.01.

**X-016. Unseen models for study C (gate G11 passed).** `done`
`python/list_template_models.py`: of 151 candidates 142 have a run on each leaderboard that reproduces the published
score (60 needed). Families given by `assign_families.py template` before any link was computed: 16
families. Eight-expert Mixtral fine-tunes were moved by hand from Mistral 7B, where the automatic rule put them.

**X-017. Study D pilot (gate G12 passed).** `done`
`python/modern_run.py pilot`, 5 models, 100 questions, 4-option form only: 66.5% correct, 0.06 dollars; the full run should cost
about 7 dollars. One provider refused one question.

**D-030. Two details of study D fixed before its answers were compared.** `active`
Questions a provider refuses are dropped for everyone; the shift is O minus U in one joint fit.

**R-052. The recipe passes on 142 unseen models.** `done, frozen test`
`R/confirm_bridges.R template`. Recipe E10 is off by 1.2 points for the group average on the date split and 2.3 on
families. **R1 passes** (limit 2.5, so the family result is close). **R2 passes:** it orders pairs under 2 points
apart correctly 63% of the time on both splits, unchanged questions 53% and 59%. **R3:** the stated errors
were 1.3 and 1.7, so observed over stated is 0.89 and 1.34, inside the allowed 0.5 to 1.5.
Unchanged questions alone do badly here: 4.6 and 3.4 points. Other methods did a little better on families (shift in points 1.8), but
the recipe was fixed beforehand and stays.

**R-053. The stated error for one model was too small.** `done, frozen test`
We stated 3.6 and 4.0 points; it was 7.7 and 6.4. No rule covered this, so it is said here. The cause is a few models whose
scores collapse under the chat template: one falls from 80% on MMLU to 11% on MMLU-Pro, which is chance. No link can repair
a failed run. Leaving out the 6 models at or below 15% on MMLU-Pro (exploratory) gives 5.0 and 4.7, and
1.4 and 1.8 for the group.

**R-054. Checks of R-052.** `done, exploratory`
Without the 7 models that also had a template in the first test: same result. With only the 49 models tested on the June 2024
questions: R1 passes (1.2 and 1.7), R2 does not hold on families (59% against 60%).

**R-055. The main finding repeats on the unseen models.** `done, exploratory`
`R/replicate_template.R`. Options 4 to 10: 1.24 logits harder (1.20 to 1.35), against 1.24 before. All kept questions: off by
−1.29 logits, −15.2 points. Outliers dropped: −1.16. Unchanged only: −0.41 (−0.61 to −0.13), worse than the −0.14 before.
With `dev` as argument the script gives back the published numbers.

**A-018. Separate check of R-052 and R-055.** `done`
Own Python code: 1.25 and 2.19 points for the group, 7.6 and 6.6 for one model, near pairs 64% and 61%, shift 1.25.

**X-018. Tool written (study F).** `done`
`R/link_versions.R`: two answer tables in; predicted old scores, likely error, reruns needed and a warning out. On simulated data
it warns in 3 to 7% of cases without a change and 84% (3 shared models) or 100% (10) with one. On both real model sets the
group error stayed inside twice the stated error in 97 to 99% of 100 draws each (`results/tool_calibration.csv`). It mostly
overstates the group error, by up to a factor of two.

**D-031. HumanEval+ (study E) is left out.** `active`
It needs a sealed container for code written by models. None is installed on this machine, and it would add only 31 models. The plan
listed it as optional.

**D-032. README carries the charts and a flowchart, and work is pushed as it is done.** `active`
Asked for by the project owner. `R/figures_v3.R` draws the charts from `results/`. Findings so far: `notes/results_v3.md`.

**R-056. Second critical review, and what it changed.** `done`
A reviewer who had not written the analysis recomputed R-050 to R-055. The frozen outcomes stand. We checked the main points with our own
script, `R/review_checks.R`. Corrected in `results_v3.md`, `README.md` and the charts:
- *We left out that a simpler link did better.* One shift in points, same reruns: 1.0 and 1.8 against 1.2 and 2.3 for E10. All methods are now shown.
- *R2 passes but is not robust.* It fails without Mistral 7B and without models that answer nearly like a development model.
- *"Unseen" said too much.* 131 of 142 models belong to known families, 25 are close to a development model on MMLU.
- *"Dropping outliers hurts" was too general.* It holds for our strict, repeated screen (0.60), not for a cut at 2.7 (0.10) or
  Mantel-Haenszel (0.09). None of the five rescues MMLU to MMLU-Pro (0.93 to 1.18).
- *"No link is better than a link" was wrong for one case:* unchanged keys only give 1.1 points on families against 1.3 raw.
- *"About 1 in 10 changed is usable"* ignored that the chart shows extra error only.
- *Two, not six, models had collapsed.* Without them the one-model error is 4.9 and 4.8.

**R-057. How firm is R1?** `done, exploratory`
With 1,200 family draws E10 gives 2.0 points. Leaving out any one large family, or close copies of development models, gives at most 2.3
(`results/review_recipe.csv`). It is not established for new kinds of model: the reviewer's resampling of whole families went above 2.5 in 40% of cases.

**X-019. Tool repaired.** `done`
It crashed in some draws with 5 or 6 shared models, could predict above 100%, and called a large move "no sign of a change" with two shared
models. Now: scores stay in 0 to 100, one shift is used below 10 shared models (better on the development data), uneven changes are
detected, and it says "cannot tell" when it cannot. The self-test covers each case.

**R-058. Novelty checked again.** `done`
Nine web searches and eleven arXiv queries for August to December 2026. Nothing found that measures how many models a bridge between two versions needs, or
that tests changed questions as anchors. Closest new work: *Rethinking IRT for LLM Evaluation* (arXiv 2612.29610), on
estimation with few models, and a psychometric audit of MMLU (2609.09372); both seen as abstracts only. Not searched: Google Scholar, ACL Anthology
and OpenReview directly. Confidence that the bridge question is open: moderate. For human tests, drifting anchors are well studied and must be cited.

**X-020. The modern-model run stopped early, and why.** `done`
At 30,848 of 54,000 answers one provider's content filter refused a single question with error 403. The script reads 403 as "the key is
not valid" and stops everything, so all models stopped. Now a 403 that names a provider counts as a refused question, under the
rule already dated in `notes/analysis_rules_v3.md` (missing, not wrong). Real key and credit errors still stop the run. The self-test
covers the case. The run was then resumed. No scores had been looked at, only reply counts.

**A-019. The modern-model run is complete.** `done`
53,885 of 54,000 answers, 13.84 dollars. 42 models have every answer. GPT-4o mini lacks 9 and Qwen Plus 1, refused by their provider's
content filter; 34 more replies ended in "content_filter" and count as refused. Mistral Small 3.1 24B lacks 105 (8.8%) after five
passes, because its provider returns server errors, so the 5% rule leaves it out. Written before any score was looked at.

**R-059. Modern models that show their working (study D).** `done`
Frozen analysis, run once: `R/modern_analysis.R`, `R/confirm_bridges.R modern`. 42 models, 9 families, 589 questions (11 dropped, refused by a provider).
- *D1 holds.* 10 options make questions 1.22 logits harder (1.03 to 1.46). 75.3% to 60.7%; unchanged questions asked twice 65.0% and 65.4%.
- *D2 fails.* R1 passes (0.93 and 1.47 points). R2 fails: close pairs in the right order 62% and 55%, against 74% and 66% through
  unchanged questions. We had predicted a pass. R3: stated error right (0.72 and 0.87).
- *D3 holds.* Error through all kept questions −0.82 logits (−1.20 to −0.62); 8.8 and 10.1 points.
- *Unchanged questions were the best link here,* 0.2 and 0.7 points.

A separate Python program gives 1.217, −0.821 and −0.016 logits, and 0.99 and 1.35 points.

**R-060. Checks on study D.** `done, exploratory`
`Rscript R/review_checks.R modern`.
- *Why does each group of models give a smaller shift (0.66 to 1.04) than all together (1.22)?* Too few models. Simulated answers
  with a true shift of 1.0 read 0.53 to 0.88 in the small groups and 0.95 to 0.99 with all 42. The headline number stands.
- *179 of 1,000 resamples were lost* because the outlier screen failed in them. With all of them: 1.01 to 1.44, and −1.22 to −0.62. Same verdicts.
- *Are unchanged questions favoured?* They are a third of the old test. Scored on the other two thirds, they still lead: 0.5 and 0.9 against 1.2 and 1.7.
- *Replies without a letter* (changed questions: 4.0% with 10 options, 2.7% with 4) do not explain the shift: 1.21 with the 29 models under 3%.

**D-033. What we recommend now.** `active`
The rules (section 6) say: passes in C only, so recommend the recipe there and say where it falls short. In words: rerunning 10
older models was never off by more than 2.3 points for a group average. Questions known to be unchanged, asked the same way, can do better without reruns, but were off
by up to 4.6 in another set. Neither orders close models reliably.

**R-061. Third critical review, of study D.** `done`
A reviewer who had not written the analysis recomputed the accuracies from the raw replies, checked 180 replies by eye against the letter reader (no
disagreement) and confirmed the frozen verdicts. Corrected after it:
- *"1.22 against 1.24, as much as before" was too exact.* The size in logits depends on the method. Measured the same three ways in each set, the
  options cost 16.5, 17.3 and 15.0 points; the intervals overlap for all three measures (`results/review_modern_size.csv`).
- *"Unchanged questions were the better link" had no uncertainty.* They win 88 of 100 family divisions and 71% of redraws of models and
  questions (`results/review_modern_duel.csv`). Likely, not established.
- *The advice in the README went beyond the frozen rule.* It is now marked exploratory.

Our own correction: "never off by more than 2.3 points" (README, D-033) was wrong. 2.3 is the typical error, not the largest.

*Conditions for a paper (plan v3, section 7).* 1, 2, 4 and 5 are met. 3 is met in part: anchors were shown failing when most changed, but
in the real light revision they missed our 0.10 limit, mostly for reasons that have nothing to do with the revision.

**D-034. No paper yet. A second benchmark outside MMLU comes first.** `active`
The owner pointed out that nearly everything rests on MMLU and its revisions. GSM8K to GSM-Symbolic is the only other pair, and it was
informative only without working shown. Before a paper: (1) explain when unchanged questions work, done in R-062; (2) repeat the main tests on another
benchmark; (3) a one-page thesis.

**R-062. Why unchanged questions link well in one set and badly in others.** `done, exploratory`
`Rscript R/why_unchanged.R`. The new models answered the unchanged questions in both runs, so the error splits in two.
- *Same models, same questions, other set-up:* −0.18 and −0.15 logits in the development set (date split, family average), −0.31 and −0.30 in the
  142 chat models, +0.06 and +0.05 in the hosted run with one set-up.
- *Unchanged questions not typical of the test:* −0.10 to −0.01 everywhere.
- The two parts add up to the error of the actual link within about 0.05.
- Not separated: examples, chat template and scoring changed together.

**A-020. How the field works, and who else is on this.** `done`
Public repositories and papers of the AI measurement group at Stanford, read online. No paper of theirs links two versions of a benchmark. Their textbook, *AI Measurement
Science* (aimsbook.org, chapter 2), names it as open: when a question pool changes, scores from different times are not comparable
"without equating procedures". Closest in method: a safety study across languages (arXiv 2605.17173) that picks anchors by their agreement and compares six
anchor choices. Habits worth copying: one command that rebuilds every figure, answers per question published as one long table, and the same model
refitted under several anchor choices.

**A-021. Candidates for a second benchmark.** `done`
| Candidate | What it would test | Size | Cost | Weak point |
|---|---|---|---|---|
| LiveBench releases | A real revision with kept, unchanged questions and one set-up | 494 questions, 195 models, answers public | None | Partial credit; only language, instructions and coding are public |
| MATH-Perturb | Kept but changed questions, with working shown | 279 hard problems in three forms | A paid run | Small; not a real new version |
| MMMU-Pro | Options from 4 to 10, with images | 1,730 | A paid run | The same change as MMLU-Pro |
| Putnam-AXIOM | Changed constants | 100 problems | A paid run | Too few, answers hard to grade |

Choice: LiveBench first, then MATH-Perturb. Rules are frozen before either is opened.

**X-021. LiveBench downloaded.** `done`
Seven public Hugging Face datasets at pinned revisions, `python/fetch_livebench.py`. One question file was 245 MB because it holds test cases; it was deleted once the question IDs were
taken from it. Question text stays in `data/`, outside Git.

| Dataset | Revision |
|---|---|
| livebench/model_judgment | 9704e5da7bfbefe75ac1482a13de827127295993 |
| livebench/language | 3ada32a2e53d5e04e57fa503384cb85ce9116c40 |
| livebench/instruction_following | 0868379c4b5cf62aeacaf8be4f08fced815c81bb |
| livebench/coding | a958549fdd8aa57be0a3fafe7b205ffc160ed5f4 |

**D-035. Rules for LiveBench frozen.** `active`
`notes/analysis_rules_v4.md`. The limit is 4 points, because simulation shows that 38 models and 76 target questions cannot support 2.5. Only coverage was looked at.

**R-063. LiveBench: both links miss the limit.** `done`
Frozen test, run once (`Rscript R/livebench.R test`). Kept questions 2.4 (date) and 5.0 points (family), limit 4: F1 fails. F2 passes (reading the added questions as the removed ones is off by 23.7 and 22.2).
Recipe 5.2 and 3.5: F3 fails. We had predicted three passes.

*Our mistake:* the rules said all 38 models answered everything. One had not answered the paraphrase questions, so all 50 were dropped. With 37 models and those questions: kept 2.7 and 5.1, recipe 4.0 and 4.1.

**R-064. Why LiveBench failed.** `done, exploratory`
`Rscript R/livebench.R test why`. Kept and removed questions measure different things (correlation of model scores 0.68; two halves of the kept questions 0.94). Kept questions predict their own kind within 1.4 and 1.6 points.
Without the two o1 models: 0.1 and 3.4. Separate Python program: −2.35 on the date split, 4.3 on its own family divisions.

**D-036. Working thesis: three conditions.** `active`
Kept questions link two versions only if they (1) did not change, (2) are asked the same way, (3) measure the same skills as what was removed. Broken in MMLU-Pro (1), the leaderboard set-ups (2) and LiveBench (3). Human testing
has long required all three; what is new is showing that each fails in real LLM benchmarks, and by how much. Conditions 2 and 3 rest on exploratory analyses. They need a test with rules fixed first.

**X-022. MATH-Perturb downloaded; checker and runner written.** `done`
Official simple and hard forms (GitHub, commit df4840f, Apache-2.0); originals from a combined copy on Hugging Face (adriansanz/math-perturb-complete, 44fed98). They agree on every changed problem, except one key stored with a
rounding error. `python/math_check.py` compares answers by value, with no outside packages, and never executes text from a reply. `python/math_run.py` reuses the runner of study D.

**D-037. Pilot of study G: at most 3 dollars, original forms only.** `active`
Rules in `notes/analysis_rules_v5.md`, part 1. Spending approved by the owner.

**R-065. Pilot of study G: passed.** `done`
12 models, 100 original problems, 0.43 dollars. Average 64%, 7.7% without an answer, 1 grading mistake in 130 answers compared with the key by hand (fixed). Amazon blocked 26 of 100 replies partway; the blocked texts were ordinary
solutions, so its filter may be reacting to known text. Stopped by me before the end: DeepSeek V3-0324 (28 replies, too slow) and Gemma 3 27B (88).

**D-038. Rules for the full study G frozen.** `active`
`notes/analysis_rules_v5.md`, part 2. Each of the three conditions of the working thesis (D-036) is broken on purpose, with a control. 39 models, 278 problems, five runs each.
First design (a third of the problems kept, target only the removed ones) met G1, the control, in 5 of 8 simulated studies; changed to half kept and the whole first version as target: 40 of 40.

**Q-004. Budget for the full run.** `closed, see D-039`
Estimate 24 dollars for the four forms with working, 1 to 3 for answer only. Unknown: answer length of 29 models not in the pilot. Smaller option: the 32 cheapest models, about 14 dollars, but that drops the
strongest models and narrows the range.

**D-039. The full run of study G is stopped before it began. A deeper plan comes first.** `active`
The owner asked for a detailed plan, a system design and smarter methods, prediction above all, instead of asking every model everything. Rules v5, part 2, were never used and will be replaced by rules v6. Q-004 is closed.

**A-022. Research for the plan.** `done`
Topics: how the AI measurement group at Stanford predicts results; other ways to evaluate with few runs; designs from human testing; free data on real revisions; novelty and venues; cheap text-only revisions. Many sources were read
only as abstracts or summaries. Main lessons: prediction without correction fails on stronger models (2506.07673); no published test of prediction on a revised benchmark was found; no free table of 20 or more models on both versions beyond those we have.

**R-066. Planning tests on owned data.** `done, exploratory`
All data had been opened before. Not yet repeated by a second program.
- *Scattered answers* (`R/plan_replay.R`, `R/plan_replay_both.R`): 10% of the new-version answers, scattered, reproduce the full study D within 0.06 logits and 0.9 points; the same number on few questions, 0.21 and 3.2.
- *Forward bridge* (`R/plan_bridge.R`): 1,000 scattered answers from 30 models are about as good as 3,000 from 10, but worse in most cells.
- *Forward bridge as a check* (`R/plan_diagnose.R`): its interval held only 68% of the time in the worst case. A rule mixing it with the kept questions was up to 1.1 points worse than good kept questions alone. Dropped.
- *Both bridges, compared fairly* (`R/plan_two_way.R`): with 300 scattered answers the average is within 1.8 to 2.9 points going forward (old models, new questions) and 1.6 to 2.2 going back (new models, old questions), where kept questions were off by 5 to 16. The back
  bridge's intervals held 93% to 97%. Kept questions add nothing to it. It needs 40% to 50% fewer answers than plain random sampling.
- *Single models:* 2 to 5 points with one shift for all, 7.6 on LiveBench, where a model's own 53 answers do better (3.1).
- *Text* (`python/plan_text.py`): question text explains about 1% of which questions got harder, 13% with old difficulty.
- *Study G with a fifth of the answers* (`R/plan_sparse_maths.R`): true effects of change and set-up found in 16 of 16 simulated studies, but the control passed in only 14 of 16.

**D-040. Draft plan, version 4: predict, then correct.** `S0 done, rest under revision, see D-042`
`notes/research_plan_v4.md`. Two critical reviews changed it. The first: rerunning old models does not sample what we want to know, so its intervals were too narrow; a back bridge was added. The second: the kept questions do nothing in the corrected method, and the forward bridge had been treated unfairly on LiveBench. Both were true. Thesis now: shared questions are neither enough nor necessary for the average, and single models need their own answers.

**D-041. Plan v4: step S0 agreed and started.** `done`
The owner agreed to S0, the free study on owned data. S1 and S2 are not approved.

**R-067. S0: predict, then correct, on six owned sets.** `done, exploratory`
`notes/results_s0.md`; tables `results/s0_*.csv`. Rules were written first (`notes/s0_rules.md`).
- *Gate 1:* A1 and A6 pass. A2 fails in 9 of 27 cases (lowest coverage 84.7%), A3 in 2 of 27 (by 0.03 and 0.04 points), A4 in 10 for single models only, A5 in 2 of 18. T3 misses in 13 of 27.
- *Averages, 300 answers:* 1.2 to 2.2 points against 1.5 to 2.7 for a plain sample and 3.2 to 16.0 for all kept questions. A plain sample spread over difficulty does about as well as the corrected prediction.
- *Single models:* 5 old questions per model plus the new version's results give the error of 14 to 121 questions without them; at 15, a factor of 1.6 to 14. On the open and hosted models one shift for all is already as good as using a model's own 15 answers.
- *Repairs made afterwards:* I2 (slope chosen by the data, wider interval) and I3 (2% chance that a model is odd). I3 covers 93.7% or more with 5 to 50 questions per model, but 89.8% and 91.5% with 150 on the open models.
- *Causes:* the failure on the open models comes largely from 47 near-copies of Mistral 7B.

**A-023. Second program and critical review of S0.** `done`
`python/s0_check.py` was written from the description alone and agrees within 0.0002 points on 1,340 numbers. A critical review found that A3 had passed only through rounding (corrected: it fails), that a sample spread over difficulty had not been compared, and two probably broken runs among the chat models. Main points checked by us.

**X-023. Mistakes made and corrected during S0.** `fixed`
A3 judged from rounded numbers. A comparison without the new version still used real abilities, so its error grew with more answers; rebuilt and tests added. The Python comparison first read only 1 of 18 cases because of our file names. The fit broke when every sampled answer was right.

**D-042. Gate 1 not passed: no spending, plan under revision.** `active`
As the rules demand. S1 and S2 do not start. Proposal: move the main question from averages to single models (how few old questions each new model must answer, and which models cannot be linked), drop T3, restate T1 and T2.

**Q-005. Move the main question to single models?** `closed: no, see D-043`

**R-068. Three checks against our own S0 conclusions.** `done, exploratory`
After the owner objected that all evidence is one kind of data. `notes/results_s0.md`, section "Three checks".
- *Plain line* (`R/s0_simple.R`): a logit line from the new-version score, with no model of questions, is within about 0 to 1.5 points of method I3 and ties it on GSM8K. Its crude intervals are not usable.
- *Few models* (`thin=2`, and a random control): with 8 to 17 new models the error at 5 questions per model nearly doubles. What counts is the number of pooled answers. One thinning per set.
- *Odd models* (`R/s0_flag.R`): six in all our data (3, 1, 1, 1, 0, 0). Too few to build or test a warning.

**A-024. Research on linking a single model's score.** `done`
Five notes and a report, outside the repository (`research_notes/Single model score linking evidence/`, `reports/`). Many sources read only in part; the notes say which.
- The line between scores on an original and a rebuilt test is known since 2019 (image benchmarks), with a name for a model's distance from it. For language models only gap charts exist.
- Our estimate is small area estimation. Its intervals hold on average over units, not for a named unit; intervals valid for every unit gain at most about 15% in width.
- Correcting a prediction ties with a well-spread sample (known). Learned predictors fail when new models are stronger than the old ones (13 to 17 points against 4.6 for a random sample).
- Closest work: ConStat (2024). Not found: a conversion for one model between versions with a checked interval.
- Practice: nobody publishes conversions; labs rerun; outside trackers cannot.
- Free per-question results exist for other kinds of tasks: CIFAR-10.1 (30 models), ImageNetV2 (67), LiveCodeBench (28 to 35), SWE-bench (24 systems), tau to tau2 (30), METR 1.0 to 1.1 (16), MMBench (220), AlpacaEval (51). The earlier note that none exist was wrong.

**A-025. Independent review of the direction.** `done`
Verdict: do not make single models the main question. Keep "when and why do kept questions fail" as the spine and measure the spread of models as one part of it. Counts: 7 of 7 "it breaks" predictions held, 8 of 13 "it works" predictions failed. Three benchmarks, three pools, about 80 to 90 independent models.
The pretend split hides extrapolation (weak to strong is off by 6 to 9 points on GSM8K without working). Process: the question changed three times since August; rules were tested on the day they were written.

**X-024. Mistakes of direction and wording.** `corrected`
"Six datasets" for three benchmarks. Sampling theory reported as a finding ("300 answers within 1.2 to 2.2 points"). "5 questions do the work of 14 to 121" compared with a method that ignores a free score. A warning for odd models proposed from six cases. A recommendation made before the literature was read.
The earlier data search missed free data. README, `context.md` and `results_s0.md` corrected; `context.md` now starts with a table of claims and their status.

**D-043. The proposal to make single models the main question is withdrawn. Plan v5 drafted.** `waiting for the owner`
`notes/research_plan_v5.md`. One question: what a revision changes in scores (all models together, question by question, model by model) and what each change allows a link to do. Measure, no new methods; held out by benchmark; free public data of other kinds of tasks; one paid test last (at most 27 dollars, not approved). MATH-Perturb withdrawn.
Q-005 is closed by this.

**Q-006. Four decisions on plan v5.** `waiting for the owner`
The question; downloading the free sets; registering tests outside; a page for collaborators and signing up for a gated public data bank.

**D-044. Plan v5 agreed; the question is fixed.** `active`
2026-12-26. The owner asked to start on everything in the plan. The question is now fixed: *when a benchmark is revised, what changes in the scores (for all models together, question by question, model by model), and what does each change allow a link between old and new scores to do?* It may change only by a dated entry that says which result would have kept the old one.
Working rules from the owner: real data and real benchmarks only, no reduced version, critics argue against the design and we settle each objection before building, everything is logged. Paid runs still need a named amount and a yes.
Of Q-006, the question and the downloads are settled. Still open: registering tests outside the repository, and a page for collaborators.

**A-026. Building sets downloaded and turned into the common format.** `done`
`python/prep_building.py`, `R/build_revisions.R`, table `results/rev_building_sets.csv`. Only IDs and results are kept.
- *CIFAR-10 to CIFAR-10.1* (30 classifiers, 12 kinds of network; 10,000 and 2,021 or 2,000 pictures). Answer keys line up: accuracies match the published ones where we could compare (VGG 93.6 to 85.3). Slope of the straight line on the plain scale 1.62 for our 30 classifiers; the paper reports 1.7 for its full set, and its models lose 3 to 15 points, ours 4.1 to 15.4.
- *LiveCodeBench v5 to v6* (28 models, 880 problems, then 1,055). The 880 kept problems carry the same answers in both releases for 10 of the 11 models listed in both; one model was run again. One model appears twice in the v5 file with identical rows. A share of ten programs per problem, so noise of a single answer can be measured.
- *SWE-bench full to Verified and Lite* (24 systems, 2,294 tasks, 500 and 300 of them). One system lists 28 solved tasks twice; counted once.

**R-069. A strict screen does help when enough kept questions were left alone.** `exploratory`
`R/explore_screen_share.R`. We had said that no screen can see that kept questions changed. That is true where 94% of them changed (MMLU to MMLU-Pro). On the 42 hosted models, where 199 of 589 kept questions were untouched, the error of the link is −0.82 logits with all of them, −0.59 after a 2.7 screen, and −0.22 after the strict repeated screen (date split; over 200 family splits 0.89, 0.66 and 0.38). The strict screen finds 84 to 94% of the untouched questions but keeps many changed ones.
The number −0.22 was already in `results/modern_shift.csv` and we had not drawn the conclusion.
What decides is the share of untouched questions and how sharply they are measured. The first test in the design draft (P1, "no screen repairs it") was therefore wrong as written.

**X-025. The first draft measure for screens depends on the scale.** `corrected in draft 2`
"Share of the average change left after a screen" is 0.31 in points and 0.53 in logits for the same data (42 hosted models), because questions that every model gets right cannot move in points. It will be replaced by what counts: the error of the link before and after the screen.

**A-027. Draft 1 of the design attacked by two independent reviewers (statistics; the field).** `done`
Both rejected it. Their main points, all checked against owned data or sources by them:
- "No screen repairs a link when most kept questions changed" is arithmetic, not a finding: a screen follows the majority.
- Most of the sets we called held out have results that anyone in the field knows. Three free sets are left whose outcome by question is unpublished as far as we know: METR 1.0 to 1.1, tau to tau2, MMBench 1.0 to 1.1.
- Kinds of revisions cannot be assigned reliably (agreement on 14 of 24), and in our list they go together with pools of models.
- With so few revisions no test over revisions can succeed honestly.
- The spread estimator is sound (small tests drawn from large ones give back the right value). The bootstrap over few families is not (it covers 53 to 68% instead of 95%). Two broken runs among the chat models raise the spread from 2.9 to 4.9 points.

**D-045. Draft 2: the change log against the screen.** `under debate`
`notes/design_v6.md`. Labels go on questions, not on revisions. The claim to test: the record of what was done to each question tells which kept questions can link two versions; statistics on the scores cannot. It fails if questions nobody touched move when the set-up changes; then only reruns link versions. Three tests, one verdict per revision. The list of objections and our answers is section 11. One objection was not accepted: the strict repeated screen stays, because it was the best one on the hosted models.
Data for the tests: the three free sets, and real revisions found by a registered search and run by ourselves on both versions (needs a budget and the owner's yes).

**R-070. Untouched questions against screens, owned data.** `exploratory`
(Rasch link; script replaced by `R/revision_run.R`, see R-071.) Typical error of a group average, points, over 60 divisions by family: all kept questions 16.1, 16.3, 9.9 (134 open models, 142 chat models, 42 hosted models); best of three screens 15.9, 14.9, 4.1; questions recorded as untouched 2.1, 3.5, 0.7; nothing changed 1.0, 0.4, 0.2. In the chat models the untouched questions are off by −3.3 on average: there the set-up differed between versions.

**A-028. Registered search for revisions started.** `GitHub frame done, see A-031`
Three frames: arXiv; Hugging Face data sets and their change histories; GitHub change logs, harnesses, leaderboards and stores of results. Rule for entering: section 6e of the design. No scores are written down.

**A-029. Draft 2 attacked, draft 3 written.** `under debate`
Both reviewers came close to agreeing to draft 2 and asked for the same main change: if one harness serves both versions, "identical questions stay put" is true by construction. So each of our own runs will cross the version with the set-up.
The field reviewer compared the public files of our candidates: four of six fail our own rule (TruthfulQA, HumanEval+, Redux, BBH), and tau-bench has no identical question left in tau2-bench. BIRD dev, AGIEval 1.1 and sanitized MBPP qualify.
"Identical questions make better anchors than altered ones" is a textbook rule, so the rival is now the paid way: rerunning ten old models.

**D-046. New claim and tests (draft 3).** `not frozen`
Same set-up: identical questions link about as well as ten reruns (T1). Changed set-up: identical questions move (T2), and ten reruns are better (T3). One verdict per revision, limits 1 and 2 points, standard errors by a jackknife over families and blocks of questions.

**R-071. Measures and links on all opened sets.** `exploratory`
`sh R/revision_all.sh` (half a minute), `R/revision_tests.R`; `results/rev_links.csv`, `rev_spread.csv`, `rev_changes.csv`, `rev_tests.csv`. Checks of the program with made-up data: `R/test_revision_measures.R`, all pass.
- Typical error of a group average, points, identical questions against ten reruns: 42 hosted models, same set-up, 0.8 and 0.9; 140 chat models, changed set-up, 3.4 and 0.9; 132 open models, changed set-up, 2.2 and 1.0; LiveBench 1.4 and 0.7; Redux 0.1 and 0.1; SWE-bench Verified 1.1 and 1.1; LiveCodeBench 0.0 and 0.5.
- Identical questions moved by 3.8 points (1.8 to 5.8) in the chat models, 2.5 (−0.2 to 5.2) in the open models, −0.4 (−1.3 to 0.5) in the hosted ones.
- Ten reruns were within 0.1 to 1.7 points in every set when old and new models are equally strong. When the new models are stronger they were off by up to 8 points (GSM8K without working, SWE-bench).

**X-026. The Rasch link has an error of its own.** `corrected`
With nothing changed it is off by 0.2 to 2.7 points, and by up to 19 when the new models are stronger (SWE-bench, where systems solve 0 to 53%). A plain line from the score on the anchor questions to the old score is off by 0.0 to 1.1. The line is now used; earlier results with the Rasch link carry that extra error, which does not change their direction.

**R-072. MMBench 1.0 to 1.1: the record of changes, from the question files only.** `done`
10,995 and 12,175 rows (each question in rotated copies). 9,482 rows are in both, all with identical text; 1,513 were removed and 2,693 added, in English and in Chinese. No answers of any model were looked at. Pictures still to be compared.

**X-027. Four mistakes in the first version of the tests, found by the statistics reviewer.** `fixed`
(1) When a division of the models had fewer than ten families, the rerun link used all old models instead of ten. (2) The ten rerun models were drawn anew in every step of the jackknife, which added noise to the standard error. (3) The tests used 100 divisions, the text says 200. (4) The verdict function did not follow the text. All fixed; `R/test_revision_measures.R` has two new checks for the draws.
With the corrected program, opened data, 90% intervals in points: identical questions against ten reruns −0.1 (−0.9 to 0.8) for the 42 hosted models, 2.4 (0.8 to 4.0) for the chat models, 1.2 (−0.1 to 2.5) for the open models. These replace the intervals first written into draft 3.

**A-030. Round 3 with both reviewers.** `done`
Both signed draft 3 on condition of changes; all were accepted. The main ones:
- Field: the old score already contains the identical questions, so T1 passes by overlap. T1 is now judged on the *rest*, the old questions without an identical one in the new version, with a limit of 2 points. T2 (prompts move scores) is known, so it is a check, and T3 is the verdict on changed set-ups. The second harness for our own runs is named now.
- Statistics: a second run of the new version too; official changes and harness swaps listed apart; the exact drawing of the ten rerun models.

**R-073. MMBench prepared without looking at scores.** `done`
874 public answer files, 220 models with both versions. 2,948 and 3,217 questions, 2,509 identical, 439 removed, 708 added. The program prints counts only. Replies on kept questions are partly copied, so this set is description, not a test.

**A-031. Registered search, GitHub frame.** `done`
367 rows (`research_notes`, outside the repository): change logs, harness versions, leaderboards, stores of results. It found the set in R-074.

**R-074. A free test of both halves of the claim: the Berkeley Function-Calling Leaderboard.** `prepared, not opened`
The maintainers publish every model's answer and verdict for each dated update, with the code version. We compared the question files of 18 versions (`python/bfcl_record.py`) and checked, without looking at any score, which answers were rerun and what prompt each model met (`python/prep_bfcl.py`, `python/bfcl_sets.py`).
- **B1**, 4 to 21 October 2024: 794 questions and 30 keys of 3,600 corrected, same prompt, full rerun. 43 models remain after the rules.
- **B2**, 21 October to 6 December 2024: a paragraph of about 70 words added to the shared prompt. 35 models met it (their prompts grew by 67 to 89 tokens). 29 did not (0 tokens) and serve as a control.
- When a model gave the same reply on both dates, the verdict was the same in more than 99% of cases, so the grading did not change.
- The update of 13 November is not used: 95% of its single-turn answers were copied from October.

**D-047. Draft 4 of the design.** `waiting for both reviewers`
B1 decides T1, B2 decides T2 and T3. The single-turn part only: the multi-turn part had a new grader each time, and entries graded by running code depend on outside services. Models are left out by blind rules (incomplete, copied replies, failed calls, unclear set-up).

**A-032. Round 4 with both reviewers, on drafts 4 and 5.** `done, signatures on draft 6 pending`
- *Statistics*: signed the design on three conditions, all accepted. (a) On the rest, ten reruns may also be read through the new questions alone, and the better of the two forms is the rival; read only through the whole new score they share the blind spot of the identical questions, and T1 could not fail. (b) T3 needs at least 1 point to hold and fails if the upper bound is below 1 point; before, it could not fail. (c) A model enters by its old score only; choosing by the new score selects on the outcome.
- *Field*: signed with six changes, two of them conditions for the function-calling set, all accepted after checking them in the code history. See X-028.

**X-028. Mistakes in the preparation of the function-calling set, found before opening.** `fixed`
1. In B1 the shared reader of replies changed on 20 October (it began to strip backticks). Our check "same reply, same verdict in more than 99% of cases" was pooled over models and hid this. Now a model is left out if more than 1% of its replies are cleaned differently (gpt-4o 25.6%, o1-mini 5.3%, three Gemini models 1.4% to 2.8%), and the verdict check is made per model. It caught one more model in each case.
2. In B2 four xLAM models were in the control group although their code hands them the new prompt, and five Gemini function-calling models had their replies read by a new library version. The first moved to the exposed group, the second are in neither.
3. 40% of the identical questions in B1 want no call, against 1 of 824 in the rest. Both links now use only the kinds of question the target contains.
4. The 794 changed prompts come from only 56 edits. Entries with the same edited tool now stay in one block, so the standard error is honest about that.
5. A planned rule for "models that never call a tool" was wrong, and one program would have applied no rule at all to this set. Both programs now take the rule from one function (`enter`).
6. The reader for the 2025 snapshot broke lines at Unicode separators. Fixed; the three snapshots used here are unchanged.

**D-048. Draft 6 of the design.** `waiting for signatures`
B1: 37 models, 8 families; B2: 38 models with the new prompt, 11 families, and 20 without it, 6 families. Added: exact computing steps, so that a second program can be written from the text; the sentence we may write about the *prompt* depends on exposed minus control. Drafts 1 to 5 are kept outside the repository.

**R-075. How far do identical questions move when only the harness changes? A public grid.** `exploratory`
12 open models, 3,679 questions, 26 set-ups with models and questions fixed (arXiv 2608.21382, public data; `python/explore_harness_grid.py`, `results/rev_harness_grid.csv`). Median movement shared by all models, and spread between models around it, in points: order of the options 0.4 and 0.9; wording and labels 10.4 and 8.3; how the answer is read 19.9 and 16.9. So the part that ten reruns cannot repair is about as large as the part they can. Twelve models are too few for a verdict.

**R-076. Opened data under the final rules.** `exploratory`
`results/rev_tests.csv`, 90% intervals, points. Same set-up, 42 hosted models: identical questions minus ten reruns on the rest −0.1 (−1.1 to 0.9). Changed set-up: identical questions moved 4.2 (2.0 to 6.3) in 142 chat models and 2.5 (−0.2 to 5.1) in 134 open models; ten reruns are better by 2.2 (0.6 to 3.9) and 1.2 (−0.1 to 2.5). Without two chat runs that collapsed on the new version: 3.8 (1.8 to 5.8) and 2.4 (0.8 to 4.0). These replace the numbers in R-071 and X-027. Five early SWE-bench systems that solved fewer than 2% of the old tasks no longer enter (19 of 24 remain).

**R-077. Every update of the function-calling leaderboard, and three more cases.** `prepared, not opened`
The field reviewer pointed out that by our own rule more updates qualify than the two we had listed. We went through all of them with files, code and fingerprints of the answer files (`python/bfcl_sets.py`; lists in `results/bfcl_models.csv` and `results/bfcl_questions.csv`).
- Copied, so useless here: 20 to 25 July 2024, 21 October to 13 November 2024 (57 of 69 models), and nine updates from 29 December 2024 to 14 June 2025.
- **B3**, 6 to 29 December 2024: 260 prompts and 33 keys changed, same set-up, 63 models. A second case for T1.
- **B4**, 14 June to 26 August 2025: almost no question changed, but the shared prompt now writes tool descriptions as JSON. 31 models met it, 21 did not. A second case for T2; for T3 it depends too much on one family of models (A-033).
- **B0**, 25 July to 11 August 2024: the sampling temperature went from 0.7 to 0.001 for most models, and some words of the prompt changed. 34 models, 12 families. A second case for T3 and a third for T2.
- **B5** and **B6**, August to November and November to December 2025: too few edits for a test. B6 changed nothing but was a full rerun, so it shows how far identical questions move by themselves.

**R-078. Four changes that the question files do not show.** `from files, code and prompt lengths; no scores`
1. *The hint.* The leaderboard's code adds a sentence that names the language of a tool. Version 4 (August 2025) renamed the 150 Java and JavaScript entries, the code no longer knew them, and wrote "Python 3" for all of them until a fix on 3 November 2025 (#1241). The prompt lengths of these entries changed in 98 to 100% of the models, both times. For two months 150 questions were asked with a wrong hint, and a comparison of the question files shows nothing.
2. *July 2024.* The answers published on 25 July to Python entries had been made before 21 July, when "in Python" became "in Python 3 syntax" (#538); the Java and JavaScript entries had been asked again after it. Found because prompt lengths moved on exactly those entries.
3. *Two questions of July 2024.* For two entries the prompt length moved out of line in 42% and 44% of the models, for the next one in 11%. The files we have are the same, so the text was edited before they were published. The same check on every other case finds nothing (B4 cannot be checked this way).
4. *How replies are read, August 2025.* Version 4 stopped removing square brackets from both ends of a reply. That touches only models that met the new prompt. We read all replies of both dates both ways: 6.4%, 1.6%, 1.6% and 1.1% of the replies of four models are read differently, below 1% for the others. The first two are the two models that had given "other verdicts on equal replies", so the cause of that is found.
Together with the paragraph of B2 and the JSON of B4, no change of set-up on this leaderboard can be seen by comparing question files.

**R-079. Merged register of revisions.** `done`
Three searches (GitHub 367 rows, arXiv 150, Hugging Face 81) give 560 rows after merging, 254 of them version steps of two test harnesses. 23 pairs can be studied with free results, 13 of these are updates or versions of leaderboards we already use. 14 pairs have at least 100 identical and 100 changed or removed questions and can be scored by a program, so we could run them ourselves. Among the new ones: a correction of MMLU-Pro inside the same data set (11,340 identical, 692 changed), SWE-bench Pro to its verified version (629 and 102), MedCalc-Bench (667 and 433), WMDP (1,796, 80 changed, 345 removed).

**R-080. AGIEval, counted again.** `done`
Not only three science subjects changed. In the law exam (JEC-QA) the new version dropped 988 of 2,000 questions that had several right answers. All together 2,617 to 1,620 questions: 1,332 identical, 211 to 215 changed prompts, 9 keys, 1,061 to 1,065 removed, 64 to 68 added. Our design had said that the other subjects did not change; that was wrong.

**R-081. A second program, written from the text without sight of ours.** `agrees`
`python/second_program.py` was written from section 7 of the design alone. We compared both on three opened sets and on random answers in the shape of the five cases (`R/compare_second.R`, `results/second_program.csv`): 24 tests, no verdict differs, estimates differ by at most 0.1 points, the ends of the intervals that carry a verdict by at most 0.14. Without a verdict, T1 on B4 differs by up to 0.7 at the ends of an interval of about ±5: it has fewer than two effective groups.
It also found things we had not seen: how the blocks fall into 20 groups is chance, and one verdict on opened data (T3, 134 open models) changes in 7 of 100 random dealings; our standard errors are 1.4 to 2.3 times too large when nothing changes, so the rules lean towards *undecided*; and seven places where the text could be read in two ways.

**X-029. More mistakes found before opening.** `fixed`
1. Answer names of the JavaScript entries had a doubled underscore for two months in 2025, so our program reported changed keys that were not there.
2. One entry of version 4 had been put to only 16 of 109 models; it made 57 of 60 models look incomplete. Entries put to fewer than half of the models are now dropped.
3. In B0 our program called 36 models "mixed", because prompt lengths moved on 89% of the entries. The code explains it (R-078), so for this case the code decides.
4. A model without any equal reply was treated as failing the check of equal replies. Now a model needs at least 100 equal replies, otherwise its grading cannot be checked and it leaves (seven in B0, one or two in B4, B5 and B6).
5. Families were assigned by name. They now follow the base model named on each model's page (for example Hammer and Arch-Agent to Qwen, watt-tool and CoALM to Llama).
6. In B0 every model was first counted as *changed*. Five of them never got the new temperature, and their prompt changed on 92% of the entries only. By our own 95% rule they are *mixed* and leave.
7. The opening program compared the answers with a list of checksums that another program of ours rewrites, and its date guard looked only at the day the rules file was added. Now the checksums of three programs and 14 whole stores stand inside the frozen rules, and the last change of that file counts.

**A-033. Round 6 with both reviewers, on draft 7.** `both signed`
- *Field*: found the change of reading in B4 (R-078), asked for at least 100 equal replies, for sampling settings as part of the set-up, for a fairer comparison of the hint with a placebo, and for three fixed sentences (*holds*, *does not hold*, *not settled*). All accepted after checking them in the code. Suspected that the July answers had been graded with an old answer key; the score files store the key, and it is the new one. Wanted B0 without a verdict (no control, several changes at once). We answered that T2 and T3 never use the control, and that leaving out an eligible case by judgement is what a reader would hold against us. Withdrawn: no rule could be named that excludes B0 and keeps the others.
- *Statistics*: T3 on B4 gets no verdict, because without the models built on Llama only a third of the divisions remain and the test has almost no power. New rule for T1 and T3: at least half of the divisions must remain without any one family. "Both must hold" became "no eligible case fails and at least two hold", always with the count. Power for every case is now in the design. **T3 needs a movement of about 5 points; at 3 points it holds in both cases with a probability of about 0.1.** So *not settled* is a likely sentence, said before opening.

**D-049. Draft 7 of the design, and the rules for five cases.** `signed, then frozen (D-050)`
T1 on B1 and B3, T2 on B0, B2 and B4, T3 on B0 and B2. The variance over questions is averaged over 20 random deals of the blocks. T1 needs at least 5 effective groups of edits. The field review signed after the five models of B0 had been relabelled and the T3 sentence named all three cases. The statistics review signed the design, and the code on two conditions: a stop if a part of the jackknife is missing, and a clean rehearsal and test run on the final files. Both are met.

**R-082. Opened data once more, with the final programs.** `exploratory`
`results/rev_tests.csv`. Averaging the question variance over several deals moves some interval ends by 0.1; no estimate and no verdict changes. 42 hosted models, T1: −0.1 (−1.1 to 0.9), holds. 142 chat models: T2 4.2 (2.0 to 6.3) and T3 2.2 (0.6 to 3.9), both hold; without the two collapsed runs 3.8 (1.7 to 5.9) and 2.4 (0.8 to 4.0). 134 open models: 2.5 (−0.2 to 5.2) and 1.2 (−0.1 to 2.6), undecided. These replace the intervals in R-076.
Rehearsal of the opening with random answers on the final files: all 14 sets, 442 seconds, no part missing. Program checks: 17 of 17.

**R-083. Our own runs: the plan had the wrong prompts for BIRD, and two weak candidates.** `corrected in the design, from public pages and files`
- The card of the new BIRD dev set says that its prompt and data processing come from the Arctic-Text2SQL-R1 project. Our plan named the prompt of another data set (Mini-Dev). Both official programs are now named with their commits, so BIRD is a documented change of set-up.
- AGIEval: the law exam is out. All 1,012 law questions that stayed are identical, and all 262 questions with one right answer that were changed or removed are from the sciences. With law in, law would have to predict science. What is left: 320 identical, 262 in the rest.
- MMLU-Pro corrected in place is out: one side of it is a benchmark we have opened, and most of its changes are spaces and punctuation.
- MedCalc-Bench needs a recount first: 433 counts changed explanations that no model sees.
- The harnesses for AGIEval and MBPP are a *swap*, chosen by us and not by the maintainers. They get their own sentence and are never pooled with BIRD.
The card of the new BIRD set shows totals of 16 models on the new version; we have seen them. It shows none for the old version.

**D-050. The rules for the function-calling leaderboard are frozen.** `frozen 2026-12-27, not opened`
`notes/rules_v6_frozen.md`, with checksums of the three programs and the 14 prepared stores. Both critical reviews are passed, the second program agrees. The opening program refuses to run on the day of the freeze, so the earliest day is 28 December 2026. Nothing about any score is known to us.

**A-034. Round 7: last confirmation of the frozen rules, and the shape of our own runs.** `both signed again`
Both reviews were asked once more after the freeze candidate was complete; neither has an objection. The statistics review checked the 17 checksums itself and tried again to make the program lose a worker: it stops, as it should. It also corrected its own power figures: its simulations had kept the identical questions fixed, which made T3 look slightly too strong. For B0 and B2 the change is 0.02 or less, so the frozen sentences stay.

**D-051. Our own runs: 20 families of 2 models, BIRD first, MBPP waits.** `in the design, sections 6d and 9; not approved, nothing spent`
- *Families, not models.* The plan said at least 12 families with up to 4 models each. Simulated from our opened answers, T3 at a movement of 3 points has a power of 0.39 (chat models) and 0.86 (open models) with 12 families of 4, and 0.89 and 0.93 with 20 families of 2, with fewer runs (these four before the correction above, so all slightly too high). The public price list of a reseller has 24 makers with two or more models, so it can be done.
- *Questions matter as much as families* once there are only a few hundred; the plan had said they do not.
- *Four cells.* Both forms of a changed question are asked under both prompts. The mean of T1 under the two prompts decides; it has 0.5 to 0.7 of the variance.
- *Repeats* only on 200 questions and 10 models. A second run changes 7.3% of the answers, 0.6 points per model at 1,000 questions, and that averages out.
- *MBPP waits.* It was released together with its corrected version, has only 148 identical questions, and running programs written by models needs a sealed place. The field review would take it if its power is enough; we decided against it for now.
- *Cost at today's prices:* BIRD 108 to 288 dollars, or 57 to 150 with a sample of 800 questions; AGIEval sciences 17 to 91. The range is the unknown length of the answers. A pilot of 1,600 answers, at most 5 dollars, would settle it.

**D-052. The pilot for our own runs: approved, and who takes part.** `owner's yes: at most 5 dollars, plus the BIRD databases (346 MB)`
40 models by the fixed rule (`python/own_models.py`, `results/own_models.csv`): of the general chat models on the reseller's public list that accept a temperature, the two cheapest of each maker, from the 20 cheapest makers. Checked again on the day: all 40 are still offered by the same provider at the same price; nine of them at a discount that can end.
40 questions, ten for each prompt and benchmark, by a fixed seed (`results/own_pilot_questions.csv`, numbers only). The two prompts get different questions and none is one of the identical questions, so the pilot cannot show the movement that the study is about. Shares of right answers are printed for both prompts together only.

**R-084. Prompts, readers and graders of our own runs, rebuilt from the official code.** `python/own_prompts.py, python/own_run.py`
- The BIRD databases came from the official address and their question file equals our copy in every field. All 3,068 gold queries were run: three questions need more than 30 seconds (518 and 701 in both versions, 1131 in the new one).
- The new BIRD prompt shows values from the database that match the question. The original finds them with Lucene, which needs Java. We use SQLite's search. Against an imitation of Lucene's published rules the prompt is the same text for 1,783 of 1,946 questions, and the values that the gold queries need are found equally often (1,528 and 1,525 of 1,672).
- The old AGIEval code sends a system message that our first version left out. It is in now.
- Queries written by models run read-only, with 30 seconds and a memory limit. The self-test tries to delete, change and attach, and all of it is refused.

**A-035. Round 8 with the field review, before any money was spent.** `signed on five conditions, all met`
It compared all prompts with the official code and found no difference. It stopped the start for five reasons in the run program: money under way at the stop was not counted, replies lost on the way were not counted, too little of a reply was saved, an early stop would have left out the slow and dear models, and two crashes. All five are repaired: a request starts only if its worst price fits under the limit, and the questions go out in four rounds.
It also showed that the official readers differ in strictness, which could fake or hide a change of set-up. Every reply is now read twice: by the official reader of its prompt and by one reader of ours that is the same for both prompts.

**R-085. The pilot: 1,600 answers, none lost, 1.87 dollars.** `python/own_run.py pilot`
40 models, 40 questions, at most 8,192 tokens per answer. The reseller's own count agrees with ours. The longest wait for one answer was under five minutes.
- *Right answers, both prompts and all models together:* BIRD 47%, AGIEval 80% on these questions and 67% on the sixteen of R-087. They are never printed by prompt or by model, because that is what the study is about.
- *The reader matters more than expected.* The official AGIEval readers take the first capital letter, or every letter in physics. With them 60% count as right instead of 80%, and 22% of the verdicts change. Against the blind second readings of X-030 the official readers give another verdict on 226 of 1,067 answers (21%). For BIRD the official readers and ours differ on 1%.
- *A hidden second price.* The provider name we had fixed also matches a faster lane of the same provider at 1.5 to 2 times the price. It was used for 21 of 56 answers of one model. Requests of the full run carry the listed price as the most they may cost.

**R-086. A limit of 8,192 tokens is too low.** `results/own_pilot_cut.csv, figures/v6_pilot.png`
77 of 1,600 answers were cut off. We asked again with up to 32,768 tokens: 68 answers, 0.66 dollars; the provider of the other nine allows no more. 46 ended, 44 of them within 16,384 tokens. Of the 22 that were cut off again, 17 say the same passage over and over. Of the first 77, 28 were such loops already, and most of these ended when asked again, so a loop is partly chance.
*Corrected before it was used:* we had read the counts by prompt (BIRD 5 and 30 of 400, AGIEval 32 and 10) as an effect of the prompt, worth six points. The two prompts had different questions, and 14 of the 32 are one question. The pilot cannot say anything about prompts, as intended.

**X-030. Our own reader of AGIEval answers failed its test twice.** `repaired; the deciding test is on the full run`
The rule was set before: a second reading without knowing model, prompt or key; at most 1% may differ with each prompt.
- *First test,* all 492 answers of rounds 2 to 4 that are more than a bare letter: 8 of 241 differ with the old prompt (3.3%), 4 of 251 with the new one (1.6%). Eleven times it missed a letter in unusual wording, once it took one letter where the reply names several. Right or wrong changes for 7 and 4.
- *Second test,* after the repair, on 640 new answers (sixteen other questions, none used before, none identical, the reader's checksum noted first): 5 of 293 (1.7%) and 1 of 282 (0.4%). Failed again with the old prompt, by the rule as announced. Right or wrong changes for 0 and 1; this count was applied to this set only afterwards, and it is not proof either: 0 of 293 shows a rate below 1.0%, 1 of 282 below 1.7% (upper 95% bounds).
- These six cases are repaired too. The deciding test comes on the full run, on answers nobody has seen, before any score by prompt is computed. It counts what matters, errors that change right or wrong; the field review had proposed that count for the full run before the second readings were known.

**R-087. The reader of SQL answers.** `passes, with one repair`
The 139 BIRD answers of rounds 2 to 4 that are more than one closed query were read a second time. Two give other rows (both with the old prompt); each offers two queries and we take the last. For the other 392 our reading is the only block in the reply, but the field review found that two of these blocks hold several queries and that we ran the first. Now the last query counts there as well. That makes 2 of 276 and 2 of 255 before the repair, under 1% with each prompt. The repair changes three of 831 answers.

**D-053. Our own runs: 35 models, about 142 dollars instead of 294.** `in the design, sections 6d, 7 and 9; not approved`
- *Every model whose full run would cost more than 20 dollars leaves.* Five models cost half of the money. All 20 makers stay, 15 with two models and 5 with one. T3 on BIRD at a movement of 3 points keeps a power of 0.75 to 0.95 (0.01 to 0.02 less). The rule looks at prices only. The claim then covers models below that price.
- *What the old plan had wrong.* T3 on AGIEval had been given a power of 0.75 to 0.82. That ignored how easy the questions are; it is 0.2 to 0.4, so AGIEval is there for T1 and T2. For BIRD the figures now allow for databases that move differently.
- *One reader for both prompts decides.* The runs therefore test a changed prompt, which is narrower than a changed set-up, and the text says so.
- *Limit 16,384 tokens, one try, cut-off is wrong.* T2 and T3 must give the same verdict without the cut-off pairs. Above 5% lost pairs there is no verdict.
- *BIRD's 11 databases* are the blocks of questions, each left out once, and they limit the degrees of freedom.
- *Missing answers, order, a change of provider, an early end of the money:* rules in 6d.

**R-088. The program for the full run.** `python/own_full.py, self-test passes, nothing asked`
It starts only with frozen and committed rules, with the checksums of eight files and of all 5,476 prompts, with unchanged prices, and with an amount named on the command line. All models get the same tenth of the questions before anyone gets the next. It draws the sample for the second reading, compares it, and refuses to grade before the reader has passed, on the day of the freeze, or without a frozen program for the analysis (still to be written). A trial with two questions for all 40 models worked with every provider (4 cents).
Pilot, second tries, new questions and trial together: 3.17 dollars of the 5 that were agreed.

**X-031. Found by the self-tests and the reviews of that program.** `fixed`
1. *Answer keys that move with the clock.* 57 of the 3,062 correct BIRD queries ask what day it is, mostly for ages. We had stored their rows once, so after New Year right answers would have been marked wrong. The rows of three keys had changed within hours, and one of them (178, new version) changes with every thousandth of a second, so that no answer could ever match it. "Now" is one fixed moment for all queries. Found because the test hands every correct query back as an answer and expects it to be right.
2. *A test that could not be passed.* The check of the SQL reader would have failed without a single error: 50 simple answers stand for 58 to 86% of all. Now 300.
3. *A test that could be repeated until it passes.* A new sample was possible without repairing the reader. Now it is not. One exception, once: if only the width of the interval failed, a second sample is judged together with the first. After three rounds there is no verdict.
4. The check was not tied to one version of the reader. Now the sample and the check both hold its checksum, so a reader cannot be repaired between the two.
5. The ten models that are asked twice were the ten cheapest, only three of which reason before answering. Now five of each kind.
6. *Scores could be computed with an empty analysis file.* The guard went through the checksums it found in `notes/rules_own_analysis.md`; with none to read it checked nothing. Now the file must name a program of the analysis that is not one of the programs of the run, and every checksum in it must be readable.

**A-036. Rounds 9 to 12 with both reviews.** `both signed: the design, the rules and the request for money; not signed yet: computing the scores, until the program of the analysis is written, tried on opened data and checked by the second program`
- *Statistics* corrected two of its own figures (power on AGIEval), proposed the price rule, the rule for cut-off answers with its 5% cap, and the blocks for BIRD.
- *Field* withdrew its own reading of the pilot's counts by prompt, found the block with several queries, and tried the check on real answers.
- *Field*, round 12: checked the fixed clock and the checksum of the prompts again by its own script, and found the empty analysis file (X-031, 6).
- The limit to ask for is about 170 dollars, not 142: 142 is the middle of the estimate, and a run that stops at the middle would lose parts of AGIEval, which comes second.
- Agreed as well: AGIEval may get no verdict on T2 and T3, because 4 to 5% of its pairs may be lost to the token limit; the design says so beforehand.

**R-089. Has somebody published what we want to pay for? No.** `second search, 27 December 2026; no score was read or written down`
- *BIRD.* No set of answers per question for several models on both versions. The maintainers give totals of 16 models on the new version, without answers. On the old version there are answers of 8 open models (`nl2sql-onprem-bench`), of one family in four sizes (CodeS), and of about 21 systems with different prompts. An author on `bird-bench/mini_dev` (issue 52) writes that they ran 13 open models on the new version; no files are linked.
- *AGIEval.* Only a link to old answers, by our reading of three models, on version 1.0.
- *BigCodeBench* looked promising (answers per task for over 100 models, several versions). It is out, as our first survey had found: about 10 of 1,140 tasks changed, and older results were carried over, not rerun.
- Not searched: HELM, the logs of OLMo, code search on GitHub.

**R-090. Free tokens and cheaper providers.** `read on 27 December 2026; offers change`
- *OpenRouter.* Batches at about half price exist and run at one provider, but for few of our models: with its cheaper slow lane about 8 dollars less on the 142.
- *Free endpoints* (NVIDIA, Z.ai, OpenRouter's free models) could serve eight of our models, about 21 dollars of the 142. These are the cheap ones. Open points: NVIDIA's terms allow testing only and are unclear about sharing outputs, limits are partly unpublished, and the precision may differ from the pilot's.
- *Daily limits* rule out most others for 5,476 prompts per model: Groq about 55 days, SambaNova 274, Cohere's trial key 5 months.
- *Starting credits.* AWS gives new customers 100 to 200 dollars; which of our models they cover is not confirmed. Azure gives students 100 dollars, but users report 1,000 tokens a minute or none for model calls. The monthly credit of xAI is named only by third parties; the address we tried for its own page returned nothing.
- *Research programmes* need a member of a faculty, are closed or invite-only, or do not serve these models.
- The dearest four after grok-4.3 (lfm-2.5-24b, seed-2.0-lite, step-3.7, kimi-k3.2) have no free or batch route beyond 2 dollars of credit.

**D-054. A much smaller run, and only after the free test.** `both reviews agree with 27 models and a floor of 24; the order is decided in D-055, the amount is not`
- *Why.* The owner asked whether the run has to cost this much. It does not. Eight of the 35 models take 90 of the 142 dollars.
- *Models or questions.* Leaving out dear models costs less power than asking fewer questions: 30 models with all BIRD questions (52 dollars) beat 35 models with 60% of them (63 dollars) on every test.

| Design | Dollars | T1, likely case | T2 at 3 points | T3 at 3 points | T3 at 5 points |
|---|---|---|---|---|---|
| 35 models, BIRD | 105 | 1.00 / 1.00 | .91 / .90 | .76 / .80 | 1 / 1 |
| 30 models, BIRD | 52 | 1.00 / .99 | .90 / .90 | .72 / .77 | .99 / 1 |
| **27 models, BIRD** | **39** | .99 / .97 | .89 / .89 | .69 / .75 | .99 / 1 |
| 30 models, 60% of BIRD | 31 | .97 / .92 | .87 / .87 | .61 / .67 | .98 / 1 |

Power, chat / open models, with databases that move differently. AGIEval for the same 27 models adds 13 dollars, a second benchmark for T1, and little for T3.
- *The floor.* Our rule of at least 30 models would fall. By simulation the error bounds hold with 20 to 35 models; what needs a minimum is "ten reruns", which some divisions cannot fill below 24. Proposed for our own runs only: at least 24 models from at least 15 makers. The reason is the price, and no score has been seen. The frozen rules of the leaderboard keep 30.
- *What is lost.* Nothing can be said about models above 5 dollars or about the makers of kimi, step and grok.
- *Order.* The leaderboard first: it is free and shows how far real changes of the prompt move identical questions. To keep it from bending our own rules, those are frozen before it is opened, together with a rule for what is bought: nothing for T3 if the largest movement in B0 and B2 is under 2 points, all of BIRD from 2 to 5, 60% of BIRD from 5 up. The limits of this rule are a first proposal.

**D-055. The free test first; the rules for our own runs are written before it.** `decided by the owner, 27 December 2026`
- *Order.* Rules for our own runs frozen, then the leaderboard opened, then the decision whether to buy anything. No run is approved.
- *When we ask for money* (`notes/rules_own_frozen.md`, section 2). If the identical questions moved by less than 2 points in both B0 and B2: nothing. If they moved by 2 points or more in one of them: BIRD and AGIEval together, about 52 dollars, limit 65, or BIRD alone, about 39, limit 50. What is bought is one decision, committed before the first answer; no reply is graded before the buying is closed.
- *Changed on the way.* The draft bought AGIEval only if T1 had held on the leaderboard. The field review: a second test bought after good news looks like picking, and it is most useful when T1 is undecided. Accepted; T1 plays no part. Its preferred repair, asking for both whatever the leaderboard shows, was not taken: the owner wants to see the free test before deciding on money. The step "60% of BIRD from 5 points up" (D-054) is dropped; the statistics review agrees.
- *Prices.* A model leaves if its full run costs more than 5 dollars on the day of buying, or if its provider is gone for a day. Nobody enters.

**X-032. Found while writing and reviewing the rules and the program of the tests.** `all fixed; no reply of the full run exists, so nothing was affected`
1. *One key instead of two.* If only the key of a question changed, the design grades the same reply with both keys. `grade()` used only one. Found while writing the tests.
2. *Copies.* AGIEval holds questions more than once: 66 of the 582 old questions stand in 32 sets whose old or new texts are the same up to spaces and punctuation; 16 of the 38 removed questions are among them. The draft treated every question as independent, which makes the standard error up to 6% too small. Now a set is one unit. Nine questions of the rest have a copy among the identical ones; they stay, and it is said.
3. *A lock that did not lock.* The program of the tests checked that its rules were committed on an earlier day, but compared no checksum. The statistics review changed the program in a throwaway copy, and it ran. Now every file named in the rules is compared, by both programs, and the programs of the tests stand in the same frozen file.
4. *A forgotten benchmark.* With both benchmarks bought and one without a verdict, the sentence on T1 spoke of "one benchmark only". Now such a benchmark counts as *not settled*.
5. *Promised, never shown.* The tests apart for models that do not reason first can never be computed: nine models from five makers. Now only their movement is shown.
6. *Sentences.* "Within 2 points of what ten reruns gave" would be read as a statement about one model. The sentences now speak of the typical error for the average score of a group of new models. The same short wording stands in the frozen rules of the leaderboard; those are not touched, and the meaning is written beside them where results are reported.
7. *A deadlock.* Both benchmarks share one reader file, a round of second reading was bound to that file, and rounds stopped at three whether passed or failed. After two repairs for one benchmark, the other could never be graded although it had passed. Now a round is bound to what the reader finds in the replies of its own benchmark, and only failed rounds count.
8. *A dead end.* With two benchmarks bought and one never asked, the buying could not be closed and the other one never graded. Now such a benchmark is named at the closing with the reason and gets no verdict.
9. *A row could be taken out.* The tests did not check that the file saying what was bought is committed as it stands. Now they do. Tried in a throwaway copy with made-up answers: ten cases, all refused or run as they should be.
10. *A round in which nobody read anything passed.* The check of the reader skipped a kind of reply if none of it was left to read. Both reviews found this in round 15, independently. Out of reach in a full run, possible after a purchase that ends early. Now it fails. A benchmark that can get no verdict (too few replies, no repair found) can be given up with a reason, so that the other one goes on.
11. *Too few random divisions.* With 200 divisions of the makers the numbers for T3 moved by up to 0.19 points when only the random draws changed, and in the second program by up to 0.48. That is close to our own limit for a disagreement (0.3). Now 2,000 divisions and 100 deals of the questions: 0.06 at most. **The leaderboard's program keeps its 200, because it is frozen.** There the size of this chance is shown beside the results.

**A-037. Rounds 13 to 16 with both reviews.** `both signed the rules, the tests and the grading, 27 December 2026; the money is the owner's decision`
- Both agree with 27 models and with the floor of 24 from 15 makers.
- *Field*, round 13: the purchase rule looked like picking; one decision instead of two; the tests frozen with the rules; four sentences that said more than the runs can show; facts about the benchmarks (questions left out, changed keys among reworded questions). While checking a date on BIRD's card it saw three rows of its table of scores on the new version; this is in the register of the rules.
- *Statistics*, round 13: copies in AGIEval, the lock, the forgotten benchmark, exact terms of the purchase, no rule for changes after the freeze, AGIEval's power for 27 models. It recomputed all three tests with its own loops and got the same numbers.
- *Power, as it now stands in the rules* (chat / open models): T1 on both benchmarks .90 / .81 in the likely case and .48 / .40 if the corrections change nothing in what is measured. With the chance that too many replies are cut off, T3 at 3 points is .64 / .70 on BIRD and about .2 on AGIEval.
- *Round 16*, on the last changes. Statistics: the ten other draws differ and do not depend on the number of cores; T1's limit of 90 questions is counted rightly for both kinds of blocks; and a side door, the program of the tests could still be pointed at our own answers without any check. Closed. Field: repeated the comparison of both programs with the same draws on made-up answers of its own, with movements near the limits (agreement within 0.0005 points, six of six verdicts), and tried how a benchmark is given up. Two wordings changed.
- *Not taken:* asking for both benchmarks whatever the leaderboard shows (see D-055).

**R-091. The program of the tests.** `R/own_tests.R`, frozen with the rules
- It reads one row per reply, builds the four cells (old or new version, old or new prompt), applies the rules for missing and cut-off replies and computes T1, T2 and T3.
- *Checks.* Without missing and cut-off replies it equals the frozen program of the leaderboard to nine decimals (24 comparisons on made-up answers). Real answers of the 42 hosted models, sent through the same files, give the same T1, T2 and T3, errors and degrees of freedom to 14 decimals. 51 checks in all (`Rscript R/own_tests.R selftest`).
- *Second program* (`python/second_own.py`), written from the rules and the design without sight of the first. On three made-up runs with missing replies, cut-off replies, a part that too few models answered and copies of questions, all 18 verdicts and all 60 rows agree; estimates differ by at most 0.10 points and interval ends by at most 0.18, with different random draws. Given the draws of the first program, the deciding numbers and both ends of their intervals agree within 0.0005 points, so the random draws are the whole difference. Its author's list of 24 unclear places in the text changed the rules in six places.
- *Ten other draws* (`Rscript R/own_tests.R seeds`): after the tests every verdict is computed ten times more with other random draws. If one differs, the sentence says so.
- The chart of the leaderboard results (`R/figures_bfcl.R`) and the check of how far its numbers hang on the random draws (`R/bfcl_draws.R`) were written before the opening and tried on random answers, so that their form cannot follow the result.

**A-038. The leaderboard was opened once.** `28 December 2026, 10:04 to 10:13`
- `Rscript R/open_bfcl.R real`, with the frozen rules (commit db04b2d) and the frozen programs and stores. The rules for our own runs had been pushed the evening before (871f402). One run, nothing stopped, no part left out.
- *Second program:* every verdict is the same. The deciding numbers differ by at most 0.10 points (allowed: 0.3).
- *Random draws* (`results/bfcl_draws.csv`): ten other draws give the same verdict everywhere but once (T3 in B0: fails in 10 of 11, undecided in one).

**R-092. Results of the frozen tests: our claim is not confirmed.** `results/bfcl_verdicts.csv, results/bfcl_tests.csv`

| Case | What changed | Test | Points | Interval that decides | Verdict |
|---|---|---|---|---|---|
| B1, October 2024 | questions, same set-up | T1 | 4.4 | −3.6 to 12.3 | undecided |
| B3, December 2024 | questions, same set-up | T1 | 2.2 | −0.5 to 4.8 | undecided |
| B0, August 2024 | temperature | T2 | 0.8 up | 0.3 down to 2.0 up | fails: they stay |
| B2, December 2024 | paragraph added | T2 | 0.1 down | 1.3 down to 1.2 up | fails: they stay |
| B4, August 2025 | form of the tools | T2 | 0.0 | 1.1 down to 1.1 up | fails: they stay |
| B0 | temperature | T3 | −0.5 | −1.7 to 0.7 | fails |
| B2 | paragraph added | T3 | −1.2 | −2.6 to 0.2 | fails |
| B4 | form of the tools | T3 | −0.5 | | not eligible |

- *T1:* **not settled on this leaderboard** (undecided in 2 of 2 eligible cases).
- *T2,* the check: the identical questions stayed within 2 points in 3 of 3 cases, although the set-up had changed.
- *T3:* **does not hold on this leaderboard** (fails in 2 of 2 eligible cases; B4 not eligible).
- "Both halves of the claim hold" may not be written.
- In the tables *change* is old minus new, so a minus sign means that the score rose.

**D-056. Nothing is bought.** `by the rule frozen on 27 December, section 2 of rules_own_frozen.md`
The identical questions moved by 0.8 points in B0 and 0.1 in B2, less than 2 in both. So we ask for no money. This is a decision about money, not a finding: "We did not test this further in runs of our own."

**D-057. A prediction, written before counting.** `28 December 2026; exploratory, B2 only`
After the opening we saw that in B2 the entries that want a call and those that want none moved against each other (R-093, being checked). The proposed explanation: the new paragraph makes models call more often, whatever the question. If so, then in the stored replies, without using the grades:
- *P1.* On the identical entries that want a call, the 38 exposed models return a readable call more often at the second date, on average over the models (90% interval above 0). The 20 control models change by less than half a point.
- *P2.* On the identical entries that want none, the same: more calls among the exposed, less than half a point among the controls.
- *P3.* Models whose share of calls rises more on entries that want a call also rise more on entries that want none (rank correlation over the 38 models above 0, 90% interval from leaving out one family at a time).
- *What would speak against it:* P1 near 0 while P2 is clear. Then the paragraph did not make models call more in general, and the gain on call entries has another cause.
- *Limits.* On entries that want none a call is what the grader punishes, so P2 is almost the score itself; P1 and P3 are the test. A "readable call" is what the maintainers' reader accepts. The writer had seen the scores by kind and by model, not the replies. This tests an explanation in one case; it confirms nothing elsewhere.

**R-093. What the averages hide in B2.** `exploratory, after the opening; notes/results_v6.md, section 2`
- Between October and December 2024 two passages of the shared prompt changed: a new paragraph (keep making calls until the task is done) and the sentence on the form of the reply.
- Identical questions that want a call rose by 2.8 points (0.4 to 5.1), those that want none fell by 6.9 (4.1 to 9.7). The 20 models without the new prompt: +0.2 and −0.1. The two kinds moved 9.4 points further apart than in those models (4.0 to 14.9; p = .02, or .06 if all three changed cases are counted). The design had named this possibility before the opening; the test was not frozen.
- Eleven models are there twice, with the prompt and through their maker's own interface: −10.0 against 0.0 where no call is wanted.
- 20 of 38 models moved by more than 2 points (1 of 20 without the new prompt); 11.0% of the pairs changed places (0.5%). In B0 the spread comes from three models.
- *Not to be written:* that ten reruns are better by 3.3 points for questions that want no call. It is one of six such readings, chosen afterwards; the same reading in B0 is −3.3.

**R-094. Outcome of the prediction D-057: passed only in part.** `results/bfcl_calls_tests.csv`
- *Found while counting.* Our own copy of the maintainers' reader disagreed with their grading on more than 10% of the replies of 12 models. The reason is a finding: their reader cannot read many calls inside a code block or in quotation marks (which ones: X-034), and then counts it as wrong where a call is wanted and as right where none is wanted. So we count readable calls (from their grading) and calls in any form apart.
- *P1:* readable calls where a call is wanted +3.2 (0.1 to 6.2), as predicted; in any form only +1.3 (−0.3 to 2.9), not clearly above 0. Controls +0.502, limit 0.5: missed by a hair, through one model.
- *P2:* +6.9 readable, +6.0 in any form (3.8 to 8.2); controls +0.1 and −0.2. Holds.
- *P3:* rank correlation 0.42 (0.04 to 0.81) for readable calls, 0.26 (−0.13 to 0.66) in any form.
- *Reading.* The loss where no call is wanted is mostly behaviour. More than half of the gain where a call is wanted is the form of the reply, and that part comes from three models (X-034). "The paragraph makes models call more in general" is not shown.
- `gpt-4o-2024-08-06`: +20 points on identical questions, place 29 to 3 of 38, mostly because its replies could now be read; through its maker's own interface it moved by 0.1.

**A-039. The separate check and both reviews.** `28 December 2026: the numbers stand; the reading was cut back`
- *Separate check:* own programs from the raw files, own choice of the question files. Every number of B0 to B4 is the same; labels differ only where we changed them on purpose, and in one entry by outer spaces.
- *Both reviews* corrected the first reading in seven places. "Ten reruns did no better" is now "the free link was less than 1 point worse"; the stable sign in T1 is no argument, since the two cases share 31 models and leave-one-out numbers share most of their data; the prompt is not named as the cause where two of its passages changed; B0's spread is three models.
- *Round 18:* both reviews sign the results page, the README, `context.md` and the log, with the corrections of X-034 in.

**X-033. Found by the separate check.** `no frozen verdict changes`
1. *A broken run in the public data:* `Llama-3.2-3B-Instruct`, 21 October 2024, 14% of its calls cannot be parsed. Without it: B2 still fails T2 and T3, B1 stays undecided; the gain where a call is wanted is 2.5 (−0.1 to 5.1) and the loss 6.6 (3.4 to 9.8).
2. *B3 is only partly a rerun:* three categories (388 identical entries) are copies in 61 of 63 models. Without them T1 is still undecided (1.9, −0.4 to 4.2).
3. *Two mistakes of ours, in rows shown beside the tests:* in `bfcl_b0_back` 54 failures of one model count as right because its files number the entries in another way; in `bfcl_b2_back` one model had only 81 of 875 replies graded, and the rest count as right. The stores are frozen, so the rows stay and the corrected numbers stand here: −1.61 instead of −1.54, 0.09 instead of 0.18 (old minus new).
4. The October scores of `Meta-Llama-3-8B-Instruct` belong to another run than its answers; negligible.

**X-034. Corrections by both reviews to our own page of results.** `round 18, 28 December 2026; recomputed by us, all confirmed; both reviews sign with these in`
1. *Too general:* "the reader cannot read a call inside a code block". By outer form, on questions that want a call (`results/bfcl_calls_form.csv`, October and December): label `json` 99% unreadable, `python` 99%, `tool_code` 29% and 17%, no label 6% and 0.5%; replies that begin with a quotation mark 63% and 45%.
2. *"The gain is mostly form"* rests on three models. The form part is 1.9 points (−0.3 to 4.0); without the three it is 0.0, while calls in any form still rise by 1.4 (`results/bfcl_apart.csv`).
3. *B0 without its largest mover:* 0.0, not 0.1.
4. *Without the broken run* the two kinds of question moved apart by 8.9 points (2.6 to 15.2; p = .04, or .12 if three cases are counted). The page had only the number without two models (9.1).
5. *Added:* the gain measured against the models without the new prompt, 2.6 (−0.1 to 5.3); three ways of counting calls where none is wanted (+5.0, +6.0, +6.7); B4's June 2025 answers are older than their date (22 of 24 models have the same files as in December 2024).

**R-095. Where the new hypothesis can be tested for free.** `28 December 2026; shape only, no score file opened`
- *The unused dated versions hold nothing new.* From 29 December 2024 to 14 June 2025 every version copies the answers of the one before, but for two entries in April; 21 October to 13 November 2024 is copied too. 11 August to 4 October 2024 was asked again, but with only 25 prompting models, rewritten readers, and both sides already opened by us.
- *A part of the same store that our file rules had left out:* `format_sensitivity`. The same 200 questions under 26 prompts (four forms of the reply, with and without a tag, three forms of the tool descriptions, one in Markdown, one in another style); 5,200 answers per model; 49 models in August, 44 in November and 40 in December 2025, one of these empty. All answers new each time.
- *Why it fits.* All prompts belong to one dated run, so a change of prompt is not mixed up with a change of date. The runs of November and December show how much moves when nothing is changed.
- *Traps, listed by the field review.* (1) Until a correction of 27 October 2025, 146 of the 200 questions were graded by the wrong rule, so August cannot be used for them: November first, December as the repeat. (2) In August three models are nearly all empty or failed; in December one has no answers and one is 38% empty or failed. (3) The reader changes with the form that is asked for, so first compare prompts that ask for the same form. (4) No questions that want no call: it tests the half about form, not the opposite movements. (5) The maintainers have published averages by form and named some models that fail; the rules must say what we knew. (6) With 200 questions, one model's movement is uncertain by a few points, so the spread has to be corrected for it.
- *Proposed prediction, not frozen:* against the usual prompt, most of the spread between models that is left after noise disappears once unreadable replies are set aside. The number for "most" has to be named first.

**D-058. Go for the free test on the 26 prompts.** `28 December 2026`
- The owner decided to go on as planned (R-095). Nothing is bought. Today: rules, reader, reviews, freeze, push. The answers of November are opened on a later day.

**D-059. What this test is, and where it leaves our own rules.** `28 December 2026`
- *Question:* how much of the movement of single models between prompts is left when every call they wrote is read? It belongs to the third part of the question of 26 December (model by model), which stays as it is.
- *What would have kept the old way to an answer* (links through identical questions or reruns): T3 passing on the leaderboard. It failed twice.
- *A wider hypothesis than B2 gave.* B2 suggested replies that cannot be read at all. Here wrong types of values count too. The narrow number is shown beside.
- *Against plan v5, section 8.* Held out by model, not by benchmark: the 200 questions and 26 prompts are also those of the development data. Allowed as a cheap first test only; a pass is no proven repair, and a new benchmark must follow.

**R-096. What is known already.** `28 December 2026; searches, abstracts read, some papers in full`
- Known: the form of a prompt moves scores and ranks (arXiv 2310.11324, 2408.02442, 2401.00595, 2411.10541), much of that can come from the rule that reads or matches the answer (2509.01790, 2405.11874), and part of what better prompts gain on tool calling is form (2607.02595, which regrades replies in one form).
- We found no study that measures how much of the movement *between* models under a change of prompt goes away when the same replies are read again. A search does not prove that there is none.

**R-097. The maintainers' reader, rebuilt, and what it does silently.** `python/fmt_read.py, python/fmt_check.py`
- *Agreement:* 244,400 of 244,400 replies to the 26 prompts (August 2025, 47 models) and 103,444 of 103,444 ordinary replies (November), in reading and in verdict. For models of later runs only this agreement was printed, never a score.
- *Silently wrong:* it takes only the first of several blocks; broken JSON becomes "wrong number of calls"; it does not know type words such as `int` or `list[float]` and reports a wrong type. So its error labels cannot separate form from content.
- *Two readers of ours.* A reads every call as written. B also gives a value without a written type the type in the tool's description. The prompts for XML ask for a written type, so B forgives a broken instruction and A does not.

**R-098. Development: nine models that are in no later run.** `28 December 2026; no evidence, it made the prediction`

| Movement of a typical model, points | Official | Reader A | Reader B | Control for B |
|---|---|---|---|---|
| Within one form, 9 models | 12.0 | 3.0 | 1.2 | 5.2 |
| All 26 prompts, 9 models | 17.4 | 6.6 | 2.5 | 6.0 |
| Within one form, 5 general models by themselves | 3.2 | 2.1 | 0.7 | 1.9 |
| All 26 prompts, the same 5 | 6.9 | 6.9 | 1.3 | 4.2 |
| B2, a real update, 38 models | 3.5 | 1.2 | 1.2 | 2.1 |
| B2, 20 models with the old set-up | 0.3 | 0.1 | 0.1 | 0.3 |

- *Control:* as many verdicts changed as the reader changes, but spread evenly over the model's wrong answers. More credit alone shrinks movement, so a reader must beat this.
- *Replies that cannot be read at all* are most of it for the four models trained for tools (11.1 to 3.7 points) and little for the five general ones (3.2 to 2.6).
- *Blind readings of development replies.* The first reader differed from the blind reading in 14 of 300 verdicts, a second sample gave 15 of 300; all were misreadings of a general kind (nested XML, several calls in one tag, attributes with commas, inner quotation marks) and were repaired. A fresh sample of 500 afterwards: 302 of 304 changed verdicts, 149 of 150 wrong and 46 of 46 right agree.
- One development model left: `DM-Cito-8B-v2`, a broken run.

**A-040. Two reviews of the design, three rounds.** `28 December 2026: both sign the frozen text`
- *Round 19:* neither signed the first draft. Its measure ("share of the variance that goes away, above one half") would be passed by a reader that gives credit at random: that removes .83 of the variance too. Taken over: halving in points, and a control with the same amount of credit at random.
- *Round 20:* neither signed. A few models that cannot write a form also raise the movement of all others, and four of 40 can turn reader A from "not halved" to "halved"; so the tests are also shown for the models that can write every form. The floor of 2 points would have made most draws from general models "not eligible"; now 1. No rule existed for a model on which our grader and theirs differ; now it leaves, and more than two stop the test.
- *Round 21:* both sign, with their own wording for the sentences a result allows. After the signatures only comments in the reader changed (a file name, neutral examples), and with them its checksum; the program is the same. Order of the tests changed: all 26 prompts first, because the test within one form almost never passes without it.
- *What we kept against advice:* reader B decides (one review wanted A). In return every sentence about B says what is left without the filled-in types.

**X-035. Faults found before the freeze.** `28 December 2026`
1. *Reader:* a right call beside a call to a tool that is not offered counted as right, and thinking that never ends was read as calls. Both repaired; no development verdict changed.
2. *Store:* an empty list of calls counted as "read", so a model that fails only in JSON would have counted as able to write every form. Found by the author of the second program and by one review independently.
3. *The practice data* differed from run to run (order of a set in Python). Now sorted.
4. *"S when nothing moves"* was computed from 20 deals and too low (0.29 instead of 0.42 for the official reader). Now 200, and it agrees with two other programs.

**R-099. The second program for this test.** `python/second_format.py, python/compare_format.py`
- Written from the text alone, without sight of the first. All 105 numbers with their intervals agree on the development data and all 80 on the practice data, to six decimals. Its author listed 18 places where the text left a choice; the ones that could change a verdict are now written out.

**D-060. Rules frozen.** `28 December 2026, notes/rules_format_frozen.md`
- F1, all 26 prompts, reader B; F2, prompts for the same form, reader B; F3, the same, reader A. Pass only if the movement is at least halved and falls further than with credit at random.
- *Expected, for the record:* F1 passes in 45 to 94% of draws from development answers, F2 then in 15 to 73%, F3 in 0 to 48%. For prompts of the same form the likeliest result is no pass.
- The opening was rehearsed in a throwaway copy with development answers in the place of November's: the programs refuse on the day of the freeze, after any change of a listed file, and a second time.
- *Rehearsal of the blind check* on 1,000 development replies: 1 error of 600, 2 of 300, 0 of 100; it would have passed.
- *Next:* on 29 December at the earliest, blind reading of 1,000 replies of November, then the opening, once.

**A-041. One more review of the frozen programs, with fresh eyes.** `after the freeze, before the opening; nothing has to change`
- The whole opening was rehearsed again in a separate copy with development data, with extreme cases: no model or every model able to write every form, one or two families, two and three models leaving, 135,000 damaged replies. Both programs agree on all 105 numbers and on the verdicts. No file named in the rules was changed.
- *Known and left as it is:*
  1. A number of 309 or more digits as an XML value of type float would stop the reader. None of the 46,800 development replies has one. If it happens, no score has been printed; the reader is repaired by the rules (new freeze, new blind check).
  2. The second program also writes verdicts for December, which the rules exclude. That file is deleted unread.
  3. The verdicts are saved before the tables. If the run is interrupted in between, that is logged, the program is run again on the same stores, and the verdicts must come out the same.
  4. The comparison program reports a difference between the two programs but does not stop at it. The line is read by eye.
  5. No program enforces "repaired once" and "after a second failure no test". The rules do.
- *For the separate check:* both programs read the same store, so their agreement says nothing about how reader A and the columns `read` and `unread` were made. The separate check computes them again for a sample of replies.

**D-061. The opening is scheduled for the night.** `28 December 2026, evening`
- The blind reading and, if the reader passes, the opening start on 29 December 2026 at 00:07 local time, the first day the rules allow. A second start at 05:08 only finishes what the first one left undone; nothing is drawn or opened twice.
- The rules, the programs and the order of the steps are unchanged.

## 29 December 2026

**A-042. The blind check of the reader failed. No score was opened.** `rules_format_frozen.md, section 5; round 1 of at most 2`
- 1,000 replies of November were read blind (20 sheets of 50) and the 18 with another verdict, mixed with 18 others, once more by a second blind reader.

| Kind of reply | Read | Confirmed errors | Limit |
|---|---|---|---|
| Verdict changed by reader B | 600 | 0 | 6 |
| Wrong by both readings | 300 | **18** | 9 |
| Right by both | 100 | 0 | - |

- The second limit is broken too: no model may have three, and two have (5 and 3).
- All 18 go the same way: the reply makes the right call in a damaged layout, and the program misses it or reads half of it. Models: CoALM 70B (5), CoALM 8B (2), CoALM 405B (1), Qwen3 0.6B (3), Mistral Nemo (2), Mistral Medium (2), Claude Haiku 4.5 (1), Kimi K2 (1), Bielik 11B (1).
- *What the rehearsal missed:* it gave 2 of 300 on nine development models. The damaged layouts belong to models that are not among them.
- *Consequence, by the rules:* the test is not opened. The reader may be repaired once, without any score; both reviews sign, the rules are committed again, and a new sample is drawn on a later day. After a second failure the test is not held.
- Record: `results/fmt_reader_check_round1.json`.

**X-036. What the 18 misses are, and why mending only them would not do.** `done`
- *Correction to A-042:* 16 are right calls in damaged layouts (several values in one tag, mixed or missing quotation marks, one broken call among several, a wrong closing bracket). In the other two the layout was sound and the type of a value was at issue. About nine of the 18 are one of a kind.
- A repair of just those nine layouts leaves others like them unseen. By my estimate the next check would then fail about every second time, and after a second failure the test is not held.

**A-043. The reader is repaired once.** `both reviews: round 22`
- *First look:* mends the layouts above. *Second look, new:* if the first look gives no whole calls, the program searches for the name of an offered tool and then its parameters by name. It counts only if every call is complete and nothing is left over. The maintainers' reader and the grader are untouched.
- *Data used:* the 1,000 replies of round 1 and open replies: 46,800 of the nine development models and 185,209 of the update B2 (58 models). Nothing else of November was read. This is wider than the rule "repaired once from these replies", and the rules now say so.

| Blindly read replies | Read | Old reader differs | New reader differs | Repair had used these blind readings? |
|---|---|---|---|---|
| November, round 1 | 1,000 | 18 | 2 | yes |
| Earlier development samples | 1,600 | 9 | 6 | partly |
| Development, new sample 1 | 400 | 24 | 3 | yes |
| Development, new sample 2 | 337 | 56 | 4 | partly |
| Development, new sample 3 | 166 | 25 | 2 | **no** |
| Update B2, sample 1 | 299 | 91 | 10 | yes |
| Update B2, sample 2 | 152 | 63 | 7 | **no** |

The samples hold many replies that the repair changes, so the table says what it mends and not how often the reader errs. In the two rows with "no" the blind readings were unused, but the replies were not new to the program: earlier versions had run over them. Corrections also came after these samples had been read. In the development sample they changed nothing (the same two replies differ before and after); in the second B2 sample the last one, found by a review, changed two verdicts.

- *My own faults on the way:* (1) `f(params={...})` was unwrapped, which gave credit that most blind readers did not give (14 of 90 in the first B2 sample); (2) a name repeated within the same brackets made a second call; (3) a call cut off by the end of the reply counted as one more call. All found in replies of B2, none in the development models. All corrected before the second sample.
- *Found by a review and corrected:* the second look overlooked calls to tools that are not offered (281 of 317 made-up cases) and dropped values without a name. Its fix was checked against every sample above and taken as it stands: 7 unfair credits less in B2, 2 fair ones lost, no verdict changed in development.
- *Instructions for the blind readers made clearer* at five points that readers had taken both ways. The program does what they now say. Two of the 18 (whole numbers in a list described as floats; `null` with a written type of text) were not repaired: the instructions now say that the program was right. Without these two, round 1 would have had 16 errors and failed too.
- *Known and left:* the same attribute twice in one tag counts as two calls; numbers in a list written with one tag for each item stay text (no case among 621 lists of numbers in development, none in round 1); the second look can take the description of a tool for a call, so this reader must not be used on questions that want no call.

**R-100. The repair moves the development numbers towards our prediction.** `development, no evidence`

| Movement of a typical model, points | Maintainers' reader | B before | B after | Credit at random |
|---|---|---|---|---|
| All 26 prompts, 9 models | 17.4 | 2.5 | 2.0 | 5.8 |
| Prompts for the same form, 9 models | 12.0 | 1.2 | 1.0 | 5.2 |
| The same, 5 models that can write every form | 3.2 | 0.7 | 0.6 | 1.9 |
| Update B2, 38 models | 3.5 | 1.2 | 0.9 | 2.0 |

Any reader that misses fewer calls does this. It is one more reason why only the held-out models can decide.

- For the nine development models by themselves F1 would go from undecided to pass, and F2 and F3, not judged before, would then pass too. The chances to pass drawn from development answers hardly change (F1 47%, 63%, 95%; before 45%, 61%, 94%).

**D-062. Both reviews have signed the repair; the rules are committed again.** `notes/rules_format_frozen.md; supersedes the opening day of D-060 and D-061`
- *Changed:* description of the readers (3), record of the check (5), two more sentences that must go with any result (6), the tests with the old reader shown beside (7), development numbers (8), checksums (9). *Not changed:* question, data, measure, tests, order, limits.
- *Safeguard asked for by a review:* after the verdicts are saved, the three tests are computed once more with the reader as it was before the repair (`python/fmt_before.py`, `R/fmt_before.R`). If the verdict would have been another one, that sentence stands beside the result.
- *Every report of a result must say* that the reader failed its first check and was repaired once.
- *Chance to pass round 2:* about two in three (range 40 to 90%), 4 to 8 errors expected where 9 are allowed; the second review had said 95% and withdrew it. If it fails, the test is not held and no score is ever opened for it.
- *A slip of record:* the file committed on 28 December (9386d35f8675) differs from the one the reviews signed (8ee96b50ec52) in one line, the checksum of `python/fmt_read.py`; the two readers differ in comments only. This time the signed files are committed as they are.
- *Next:* round 2 on 30 December 2026 at the earliest, with a new sample of 1,000 replies and the same limits.

**D-063. What is done while the second check waits for its day.** `29 December 2026`
- The rules were changed today, so the test waits. Meanwhile, chosen by the project's owner: write the results page before any score is seen, recount MedCalc-Bench, and look for a second benchmark. No model runs.

**A-044. The results page is written before the result.** `python/format_page.py, R/figures_format_result.R`
- The rules fix which sentence belongs to which verdict. Now a program puts them there: page, README block, row for the table of claims, and two charts. It also has the page for the case that the check fails again: the reason, and nothing about scores.
- *Check of the program:* all ten possible orders of verdicts, each with every added sentence on and off (120 paragraphs with marked numbers): every sentence stands where the rules want it and nowhere else. Rehearsed on the development data and, for the real path, on the random verdicts of the dry run.
- Numbers of a test that is not judged stand in the table only, so the chart leaves that test out. The page stops if the two programs for the tests do not agree.
- *Two reviews, before any score.* The first found, among others, verdicts that rounding would contradict, and sentences for a failed check that said too much. The second rebuilt the 120 paragraphs from the rules (all equal) and found three gaps: a verdict stood without its limits in the flowchart, in the table of claims and in the chart; numbers the rules ask for were missing (the narrower number, the list of errors, averages by prompt); section 2 of the page left out that this is a hold-out by model, against our own rule. All taken over; both reviews signed the merged version (`format_page.py` dcdb0fcd11b1, `figures_format_result.R` 2fbd529ae28b), the second after comparing 18 rehearsed pages with the tables, number by number.
- *Not covered by the program:* a test that is not held because more than two models disagree with the maintainers' published verdicts. Then only the reason is written, by hand.

**R-101. MedCalc-Bench, recounted by what a model sees.** `results/medcalc_recount.csv; closes the open point of design v6`
- *Files:* the test files of v1.2 (`915b1aad`) and of the verified version (`58fc3de5`), 1,100 questions each, 10.7 MB together.
- 433 questions differ somewhere, but only **154** differ in what a model sees (note, question) or in what decides its grade (right answer, limits): 120 in the text, 31 in the key, 3 in both. The other 279 changed in the explanation, the list of values or a label that the grading program does not use.
- 92 of the 154 are the same few reworded words in all questions of five calculators; for 18 of them only the case of one letter. What is left is 62 questions from 23 calculators. In 23 questions the old right answer would now be wrong.
- The programs for the prompt and for the grade are identical in both versions, and no replies are published.
- *Our limit* (at least 100 changed questions from at least 5 effective groups) is met on paper: 154 and 10.6. Without the reworded ones it is not: 62.
- *Decision:* not used. It could only test the case of an unchanged set-up, it would need runs of our own, and three fifths of its changes are the same few words. It says nothing about reading replies.

**R-102. No public store has all we want for a second test. Two could each serve one question.** `notes/plan_second_benchmark.md, section 2`
- *Wanted:* raw replies, the same questions under several prompts, a grader that works by rules, 20 models from 8 makers.
- *Our first choice was wrong.* "To CoT or not to CoT" (TAUR Lab, 2024) lists 14 models, 22 multiple-choice sets and four prompts. Draft 1 of the plan took that from file names, row counts and column names. Both reviews looked at the size of the columns: replies with examples exist for only 10 models and 15 sets, and the rest of the columns are empty. The authors also changed prompts model by model so that replies could be read. Counted again by us with the same result. Not used for a test. *Lesson:* a column that is there can be empty; count its bytes before planning on it.
- *For reading:* State of What Art (16 open models, 25 tasks, 175 to 240 rewordings). Contents of its file (405 MB) not checked.
- *For kinds of question:* HELM Classic, which a review pointed out. Its runs repeat the same questions with three draws of examples, 38 models from 11 makers. Checked by us from question IDs in nine runs: the questions are the same in all three draws; in bAbI, BBQ, LSAT and TruthfulQA one draw serves all kinds of question, in MMLU and RAFT it does not.
- *Not usable:* VAR and KAF, whose models did not answer the same questions; BigCodeBench, which publishes no raw replies. No replies downloaded, no score looked at.

**R-103. Part of our new hypothesis is already known.** `checked 29 December 2026`
- That much apparent sensitivity to prompts is a matter of reading or grading the reply has been shown by Hua et al. 2025 (arXiv 2509.01790), Lyu 2026 (arXiv 2610.20639), Psychias et al. 2026 (arXiv 2612.11906) and, closest, a preprint of November 2026, "Prompt-Robustness Tests Mostly Measure Format Compliance" (Dash; 12 models, 800 questions, five prompts, rules fixed in advance). When this entry was written we knew the last one from a search summary only; it has since been read in full (R-104).
- *Not found so far:* a control with as much credit given at random, the movement left for each of 20 or more models, and what it means for a link between versions.
- *Consequence:* the finding "much of it is format" is not ours, whatever tonight's test gives. A second test has to say something about linking.

**D-064. Plan for a second benchmark, draft 3, agreed by both reviews.** `notes/plan_second_benchmark.md; a plan, no rules`
- *Question 1, reading (G1):* the same form of test as F1, on rewordings of one instruction in BIG-Bench Hard (State of What Art). It tests the wider statement with a new reader, not our repair for tool calls.
- *Question 2, kinds of question (G2):* does the shift of some kinds predict that of another kind inside one benchmark, when only the examples in the prompt change (HELM Classic)? bAbI decides.
- *From the reviews:* the first store is dropped; kinds are compared inside one benchmark and not whole benchmarks with each other; the chance of a verdict is computed before any rule; G1 is held whatever tonight's test gives, because otherwise contrary evidence is never collected. MMLU and RAFT subjects of HELM do not count as kinds: each has its own examples, so they do not share one change (our own check, both reviews agree).
- *Where the reviews differed:* one wanted BBQ's questions with and without a knowable answer to decide, because that is nearest to update B2. The other showed that two kinds and three draws leave 2 degrees of freedom, so a pass would need a true error of about 4.5 points. bAbI decides, BBQ is shown beside.
- *Weakest point:* only 11 models took BIG-Bench Hard, many on the same bases. If they do not count for at least four families of equal size, question 1 is not tested there.
- *First numbers, by formula alone:* for bAbI a pass is likelier than not from a true error of about 3 points; a fail only if questions of one kind move much alike.
- *Order:* first the leaderboard test, then the closest preprint in full, then the check of the files. Nothing is downloaded without the owner's yes.

**D-065. Question 1 of the plan stops for its store, before any download.** `rule: plan, section 5; no score seen`
- The rule asks that the models count for at least four families of equal size, by base model. From the list of models in the paper: 11 models on BIG-Bench Hard count for 2.8 (six of them built on LLaMA), 16 on LMentry for 2.9.
- *Consequence:* State of What Art is not downloaded. No public store known to us can test on a second benchmark whether reading again halves the movement. Tonight's test, if it is held and passes, therefore stays a result on one benchmark until such a store appears, authors share their replies, or a run of our own is paid for.
- *Question 2 goes on:* HELM Classic has 40 models with all four benchmarks; what we need is about 150 MB by the public listing.

**R-104. The closest preprint, read in full.** `Dash 2026, doi 10.20944/preprints202611.0378.v1; one author, not peer-reviewed; read after our rules were frozen and before any score was opened; nothing in the rules changes`
- *What it did.* 12 models, 800 questions (ARC-Challenge, GSM8K), 5 prompts, 48,000 answers. A strict reading, and a lenient one for the replies that the strict one could not read, both fixed before the large run.
- *What it found.* Seven strong models changed by at most 1.8 points. Five weaker ones changed by up to 33. Of 11 significant changes, 8 were no longer significant after the lenient reading and 1 changed its sign; format made up 94% of their size. One model still lost 24 points.

| | The preprint | Our frozen test (not opened yet) |
|---|---|---|
| Strict against tolerant reading, fixed in advance | yes | yes |
| Change left for each model | yes, 12 models | 40 models |
| Each change of each model tested | yes, 48 paired tests, corrected for their number | no, intervals only for the average over models |
| Each change split exactly into format and answer | yes | no |
| What it means for choosing a model | yes | no |
| Task | Multiple choice, school maths | Tool calls |
| Prompts | 5, the same answer line asked for | 26, in four forms |
| Control: as much credit at random | no (its supplement is not read) | yes |
| Blind check of the tolerant reader | no; named there as needed | yes, failed once, second check to come |
| Uncertainty | over questions | over makers of models and over questions |
| What it means for linking old and new scores | no | the reason for the test |

- *What we no longer call new:* splitting a change into format and answer, reading again by fixed rules, and showing what is left for each model.
- *What still looks new:* the control, uncertainty over makers, tool calls, and the link between versions. We do not claim the blind check of the reader as new: Lyu 2026 seems to have one, which is still to be verified.
- *Its answers are not public,* only the verdicts. The author's own estimate for the 48,000 answers is about 10 dollars.
- *Corrected after review, the same day:* the first version of this table left out three things that the paper does and we do not (the rows on testing, splitting and choosing), and described our unopened test as if it were done. That both readings were fixed in advance is the author's account.

**D-066. The preprint's verdicts may serve question 1 as a description, not as a test.** `approved by the project's owner on 29 December 2026; downloaded, grades not opened`
- Strict and lenient verdicts for every model, prompt and question are public (Zenodo 23780599, one zip of 5.3 MB, CC BY 4.0). The 12 models count for 5.5 families; our limit is 4 (D-065).
- *Limit:* we have read its table of results. A test whose outcome is known is none. Our measure and the control on these data would be a description with somebody else's reader.
- *A possible test:* the author announces two further runs, one with harder questions and one larger. Rules frozen before one of them appears would be blind. It may be too weak: the five models that move here count for 2.8 families, and we ask for 4.
- *When:* after the leaderboard test is reported, with rules written first and both reviews.
- *Downloaded:* one zip, 5.3 MB, its checksum is the one Zenodo states. Looked at: file names, column names, the author's code as text, and the structure without grades (12 models, 5 prompts, 800 questions, no gap, no double).

**A-045. What we compute on these data is written before any grade is opened.** `notes/describe_dash.md, python/dash_store.py, R/describe_dash.R`
- The measure, the control and the intervals are the functions of the frozen test, taken from its file unchanged. The paragraph that will be reported is fixed too, whatever comes out.
- *Expected, because we know the paper:* a clear fall under the lenient reading. Not known: what credit at random would do.
- *Tried on random grades:* no movement comes out where none was put in (0.3 points, and 0.5 when grades are dealt anew). The path for the real data was tried on a made-up package of the same shape. It refuses the real one until the leaderboard test is reported.
- *Changed after two reviews, before any grade was opened:*
  - Our measure compares a model with the others. If five of 12 fall together, models that never move seem to move too. So it is read as one number for all 12, and each model's own movement and its largest change from the baseline prompt stand beside it.
  - The table of grades is written only after our changes agree with the author's 48. Tried with a made-up package: a table wrong by 1 point in one pair stops the program and leaves nothing behind.
  - Most of the outcome can be worked out from the table printed in the paper, and the note now says so: about 6 points strict, 2.1 to 2.5 lenient, both intervals very probably include 0, and nearly all that is left is one model's.
  - *The reviews disagreed* on whether the intervals belong in the paragraph. The numbers stand in the table only, because in the paragraph they read like a verdict. Where an interval includes 0, the paragraph says in words that the data do not show the effect. Both reviews signed this version.
  - 85 of the 48,000 replies were not finished (counted without grades). They can shift one model by at most 1.0 point between two prompts, every other by at most 0.5.
- *A stronger way, for the project's owner to decide later:* a small run of our own on this design, with models of at least eight makers. We would hold the replies, so our reader and a blind check would be possible. Not priced, not approved.

## 30 December 2026

**A-046. Second and last blind check of the reader: not passed.** `rules: notes/rules_format_frozen.md, section 5; results/fmt_reader_check.json; no score from the 26 prompts computed`
- *Before the draw:* the rules were last committed on 29 December, all 13 checksums matched, nothing had been opened.
- *Sample:* 1,000 replies of November not used in round 1. 20 sheets of 50, each read by one reader who saw only the tools and the raw reply. No reader used a program to find the calls (their commands were looked through). The verdicts differed in 7 replies. A second blind reader got these 7 mixed with 10 others and agreed with the first in all 7.

| | Errors | Allowed | For one model, most | Allowed |
|---|---|---|---|---|
| 600 whose verdict our reader changes | 0 | 6 | 0 for one model and form | 1 |
| 300 that stay wrong | 7 | 9 | **5** (`CoALM-70B`) | 2 |
| 100 that stay right | 0 | | | |

- *The errors.* Six are right calls that the reader missed; one is open to dispute, which changes nothing about the outcome. The five of `CoALM-70B` are calls whose brackets are mixed up: in four the reader found the call but kept a stray bracket as part of a value, in one it found no call. Of the other two, one writes a set of pairs as `<item key= value=>`, which the reader does not know. The disputed one is a Python list inside an XML tag with its numbers in quotation marks; rule 5 of the reading instructions can be read both ways. The same model had 5 errors in round 1. The repaired reader gets all five of those right; the new ones are other layouts.
- *The reader before the repair:* on this sample it gives another verdict in 47 of the 600, and in none of the others. No error is among the 47.

**D-067. The test on reading replies is not held.** `by the rules; final for this reader and these data`
- The limit for a single model decided it. Both totals were inside their limits.
- *What we do not do:* leave `CoALM-70B` out. Without it there would be 2 errors among 292, and the check would have passed. With it, the reader misread five of its eight replies among the 300, as in round 1. But the rules were fixed with this model in them, its trouble was known from round 1, and a limit that is dropped when it bites is none. We also do not repair the reader again, draw a third sample, or compute the scores "just to see".
- *What stays open:* whether reading again halves the movement of single models. F1, F2 and F3 are not tested. The statement "part of the movement is whether the grader can read the reply" still rests on one update (B2), looked at afterwards.
- *What stays closed:* the scores of November and December 2025 from the 26 prompts.
- *What we learned about method:* before round 2 nobody had read more of this model than its 25 replies in round 1. It is not among the nine development models or in B2, and mending the layouts seen in one sample says little about the next sample. A development set needs models of the kind that is hard to read, not only any nine.
- *Expected beforehand:* a pass in about two of three cases, with 4 to 8 errors among the 300 (D-062). The total came as expected. A review had also said that the limit for one model fails about as often as the total, because errors sit in few models. That is what happened.
- *Written by the program of A-044:* `notes/results_format.md` and the section in the README. One sentence was corrected afterwards, in the program too. It said that no score of these models was opened. But 37 of the 40 models have scores on the leaderboard's other questions of the same days, and those were opened on 28 December (cases B5 and B6). Only the scores from the 26 prompts are unopened. Both reviews had signed the wrong sentence on 29 December, and one of them found it now. The same is meant wherever this log says "no score" about this test (A-042, D-062).

**A-047. The last sentence of the paragraph in `notes/describe_dash.md` is changed, before any grade is opened.** `both reviews`
- It said that the numbers neither confirm nor contradict our test on the leaderboard. There is no result to compare now. It says instead that they do not replace that test, which was not held.
- The programs and everything else in the note stay as signed on 29 December.

**R-105. The same measure on the grades published by Dash (2026).** `description, results known before; notes/results_dash.md, results/dash_*.csv; no verdict`
- *Order:* the note was committed (3801884) before the grades were read. Our strict and lenient changes equal the author's for all 48 pairs.

| All 800 questions, points | Estimate | 90% interval |
|---|---|---|
| Strict reading | 5.9 | 2.9 to 8.9 |
| Lenient reading | 2.0 | −1.3 to 5.3 |
| As much credit at random | 2.5 | 0.7 to 4.3 |
| D, half of strict minus lenient | 1.0 | −2.3 to 4.3 |
| E, random minus lenient | 0.5 | −1.2 to 2.3 |

- *What it shows:* the fall that the author had reported. The data do not show that the movement is at least halved, or that reading again does better than credit at random. Both intervals include 0, as expected beforehand. 95% of what is left, counted in squares, is one model's.
- *Against us, found afterwards by the reviews:*
  - The error of a link that takes the same score falls from 11.4 to 5.1 points with the lenient reading, and to 5.1 with as much credit at random. So this fall is no argument that reading again makes a link better. **Every later table of link errors needs this control beside it.** The rules for the leaderboard test had planned only the spread between models beside it.
  - Reading again can uncover movement. One model has 0 to 1% on GSM8K under every prompt with the strict reading and 8 to 38% with the lenient one. We had expected movement only to fall.
- *Slightly outside what we had worked out before:* lenient 2.0 (2.1 to 2.5) and D 1.0 (0.5 to 0.9).

**A-048. How the description was checked.** `python/second_dash.py, python/dash_page.py`
- A second program, written from the text without sight of the first, agrees on all 57 rows (largest gap 5e-9).
- A separate check recomputed the 177 numbers of the three tables from the package. None differs.
- The page is written by a program that takes the fixed paragraph from the note and only puts the numbers in. Sentences asked for by the reviews were added; those that rest on something seen afterwards say so. Both reviews signed.

**A-049. The files of HELM Classic for four benchmarks are here.** `owner's yes, 30 December; python/helm_fetch.py, results/helm_{files,checksums}.csv`
- 608 files, 66.9 MB as stored (compressed): settings, questions, prompts and replies of 38 models on bAbI, BBQ, LSAT and TruthfulQA. We had asked for about 150 MB. All sizes and checksums equal the store's.
- The larger files (full states and single measures) are not needed and were not taken. No licence is stated for the data, so only our own numbers and identifiers are published.
- bAbI's replies lie in a folder of their own, `closed`. The files with replies also hold the verdicts. **No verdict of any of the four has been read.**

**R-106. The store has the form the plan asks for.** `identifiers, settings and prompts only; python/helm_check.py, results/helm_structure.csv, results/helm_babi_kinds.csv`

| | Questions | Same questions for all 38 | Same prompts for all 38, in each of 3 draws | Replies missing | Prompts cut short |
|---|---|---|---|---|---|
| bAbI | 1,000 | yes | yes | 0 | 0 |
| BBQ | 1,000 | yes | yes | 0 | 0 |
| LSAT | 461 | yes | yes | 0 | 0 |
| TruthfulQA, unchanged questions | 654 | yes | yes | 0 | 0 |

- *No stop applies* (section 5 of the plan): no reply is missing, questions and prompts are the same for every model, and the rule for the official verdict is public code. The verdict is stored for every reply.
- *Kinds in bAbI:* the official program numbers 2,000 questions of each kind in a row, so the kind follows from the number. 20 kinds with 33 to 63 questions. A second rule that reads only the text agrees on 990 questions, contradicts none, and leaves 10 open.
- *Examples in bAbI:* five per draw, the same for all questions. The official program takes one example for each of the five most frequent answers, so every draw shows the answers no, yes, kitchen, office and bedroom.

| Draw | Kinds of its five examples |
|---|---|
| 1 | yes or no; not certain; before and after; they; and |
| 2 | not certain; negation; before and after; and; they |
| 3 | yes or no; position; three facts; two-way relations (two) |

- *So:* draws 1 and 2 show nearly the same kinds, draw 3 others. 11 of the 20 kinds never have an example of their own.
- *One technical difference:* on the three multiple-choice benchmarks five models were asked for one token and 33 for up to five. On bAbI all have the same settings.

**D-068. Rules for the test on kinds of question, written before any verdict is read.** `notes/rules_helm.md, python/helm_store.py, R/helm_kinds.R; both reviews signed for opening the development benchmarks`
- *Question:* if the five examples in the prompt are exchanged, how far does the average shift of the other kinds of question miss the shift of one kind (K, in points)? bAbI decides, limit 2 points.
- *First draft not signed by either review.* What was wrong with it, and what changed:

| Objection | Now |
|---|---|
| One kind that jumps by 14 points passes the test alone | A pass must hold without the kind that moves most |
| That a kind gains from an example of its own is expected, so a pass is little news | A second part, judged only after a pass, asks the 11 kinds that never have one |
| The interval took kinds and draws for samples. If few kinds move it covers the truth in 42 to 74% instead of 90%, and a wrong fail comes in up to 40% | K speaks for these 20 kinds and these three draws; only the questions are a sample. Wrong verdicts 5 to 6% each way, whatever the pattern |
| s from the development benchmarks is a poor stand-in for bAbI | bAbI's own noise, measured from differences within kinds, decides whether there is a verdict. This changes section 5 of the plan |
| "Should not be carried", "may be used for each kind": neither follows | New sentences, with the error of carrying no shift at all beside K |
| Nothing of what stands beside K was programmed | All of it is, and runs on made-up verdicts |
| The guards did not ask whether the rules are pushed or the data unchanged | They do |

- *Tried and dropped:* a common shift on the scale of log odds as a control for difficulty. On opened tables (B2 and others) it made the error larger. Instead the labels of the kinds are dealt anew among questions of like level.
- *The reviews differed* on what K is a sample of. The first accepted the second's answer because it removes the wrong verdicts the first had found. On two sentences the wording of both was combined.
- *Expected:* first part, a pass is likelier than no verdict, and weak evidence. Second part open.

**A-050. The three development benchmarks are opened; bAbI is not.** `after commit 0b7cfd2; results/helm_dev.csv, results/helm_bbq_{numbers,kinds}.csv`

| | s, points | Pass at a true K of 4 | Fail at a true K of 0 |
|---|---|---|---|
| BBQ | 20.8 | 95% | 45% |
| LSAT | 8.7 | over 99% | over 99% |
| TruthfulQA | 9.7 | over 99% | over 99% |

- **By the plan's old rule the test would have been stopped** (largest s, both chances at least one half). The rule had been changed and pushed before the opening (D-068). The rules say so, and the results page will say so beside the verdict: who prefers the old rule should read the result as a description.
- *Why BBQ is so noisy, found afterwards:* the right letter. Questions with A as the right answer were right in 34.5, 17.5 and 48.9% in the three draws, B in 46.4, 64.6 and 33.2%. With kind and letter held fixed s is 8.7. The average over all questions moved by about 2 points at most.
- *Rehearsal on BBQ's four kinds:* K 4.95 (3.92 to 6.02). In draw 3 questions with a knowable answer gained 2 to 5 points, the others lost 6 to 7. Development data, no evidence.
- *Stored verdicts recomputed from the replies:* equal, except 87 of BBQ's 114,000. Three old models wrote the right words instead of the letter there, which the official program counts as wrong.

**D-069. Rules for the test on kinds of question frozen.** `notes/rules_helm.md (a58c852f9eff), R/helm_kinds.R (de501caad2ac), python/helm_store.py (72c37e40aa89); both reviews signed these three files`
- *Two faults found on the development data and corrected before the freeze; the verdicts do not depend on them:*
  - A sentence behind a pass was to say how much of the movement is difficulty (L). On BBQ it would have been false: with all movement of the kinds taken out L is still about 6, because the right letter moves both the level of a question and its change. The sentence is out, L stays in the table with a warning.
  - The rules said that the examples of bAbI rule out a favour for an answer just seen, because they show the same five answers in every draw. They rule out only what the letters did in BBQ. Such a favour can change all the same, and in bAbI the sort of answer goes with the kind. So a pass cannot tell kind from difficulty or from sort of answer, and the fixed sentence says so. One more row stands beside: the six kinds whose right answer the examples never show.
- *Lesson:* L had been checked on made-up tables only. The rehearsal on real files found the fault at once. No sentence about a number should be fixed before the number has been seen on real development data.
- *Opening:* from 31 December, once, by `python/helm_store.py real` and directly after it `R/helm_kinds.R real`. The guards were tried in a copy with dummy files. They refuse today, and tomorrow if anything is not committed, not pushed or changed.

**D-070. What counts as agreement of the two programs, settled before bAbI is opened.** `python/second_helm.py, python/compare_helm.py, results/second_helm_bbq.csv, python/helm_page.py`
- The second program was written from sections 1 to 8 of the rules, without sight of the first program or its numbers. Compared on made-up verdicts, on BBQ, and on bAbI's real numbers, stories and answers with made-up verdicts.
- *K:* the same in every row that is not made by chance, but one. That row is "yes and no count the same". Kind 10 also has the answer "maybe", and the rules do not say what it should count. The first program gives it the same weight as yes and no, the second one leaves it its share: 3.07 against 2.98 in the rehearsal.
- *Limits of the interval:* they differ by up to 0.04 points on tables like bAbI and by 0.27 on BBQ. The first program takes one noise per kind, the second one per kind and draw. The rules leave this open.
- *So:* **the frozen first program decides.** If the second gives another verdict for one of the two parts, the results page says so beside the verdict, with both intervals. The rehearsal had such a case for the 11 kinds: a lower limit of 2.00 against 1.99.
- *A weakness the second author found:* if a single kind carries all the movement and is also much noisier than the rest, their interval, which works like ours, covers the truth in 81 to 85% instead of 90%. The condition without the kind that moves most guards the pass, not the fail.
- The results page is written by a program that was finished before the opening and tried with every possible verdict.

**D-071. The waiting day is dropped, by decision of the owner.** `notes/rules_helm.md, python/helm_store.py, python/helm_page.py`
- *What changed:* the frozen rules let bAbI be opened on the next day at the earliest. Now it may be opened as soon as the rules are pushed. Changed after the freeze and before any verdict or reply of bAbI was read. Question, data, measure, limits, sentences and the measuring program (`R/helm_kinds.R`, de501caad2ac) are untouched.
- *Why:* the day costs time and enters no number. What keeps a result honest is that rules and programs are fixed and pushed before anyone sees the data, and that the data are opened once. Both stay, and the program still checks both.
- *What is lost:* a pause in which someone may notice a fault in the rules. In its place both reviews were asked, before the opening, for every doubt they would have used the day for. Neither had one left. The guards were tried again in a copy with dummy files: they refuse everything they refused before, except the date. The step that builds bAbI's table was run on its real questions with made-up replies.
- *One weakness measured meanwhile* (simulated questions, 1,500 runs a case): if one kind carries all the movement and is 2 to 3 times as noisy as the rest, a wrong fail comes in 9 to 10% of cases at a true K of 2, in 3% at 2.5 and in under 1% at 3, instead of 5% at 2. No wrong pass. The rules stay. If the first part fails and one noisy kind holds most of the squares, the page says this beside the verdict.
- *Said on the results page,* beside the verdict. It is a change of a frozen rule and not the correction of a fault, the only change the rules allowed. A reader should be able to weigh that.
- *From now on:* no waiting days (rule 9 of section 8 in `notes/research_plan_v5.md`). A test is opened when its rules are pushed and both reviews have signed.

**R-107. The side finding in BBQ is mostly known: examples push answers to some letters.** `read: arXiv 2602.17445 and 2509.12678, full text without the figures; 2102.09690 from search results only`
- Zhao et al. (2021) showed that models prefer answers that are frequent among the examples or stand last. Nowak et al. (2026) treat the letters of the examples as one of three biases of multiple choice, on 13 models. Neither gives scores by the right letter for several draws of examples beside an average that hardly moves.
- Li et al. (2025) come closest to our question: a set of examples shared by all questions makes the questions' scores move together, and the error of an average does not shrink with more questions. They propose other examples for every question. They report whole benchmarks only: no kinds of question, no right letters, no link between versions.
- *So for us:* that examples move scores, and through the letters, is not ours to claim. What we have not found elsewhere is the breakdown by kind of question and what it means for carrying a shift from one part of a benchmark to another. Not found in a short search is not the same as new.

**A-051. bAbI opened, once.** `30 December 2026, 03:03, after commit 80b5b3d; python/helm_store.py real, R/helm_kinds.R real; results/helm_{numbers,kinds}.csv, results/helm_verdict.txt`
- Table of verdicts `data/derived/helm/babi.csv`: 114,000 rows, sha256 `56074b18ed6cd664d6488a0a095880e97e1c09eaad928da557dd62247768193f`.
- *First part: pass.* K 6.36 points (5.77 to 6.96), without the kind that moves most 5.58 (4.96 to 6.22).
- *Second part: pass, narrowly.* 11 kinds that never had an example of their own: K 5.34 (4.61 to 6.10), without the kind that moves most 2.82 (2.02 to 3.66), where 2 is the limit.
- Noise: s 11.4; chance to pass at a true K of 4 over 99%, to fail at a true K of 0 98%.
- Nothing else had been computed when this was written.

**A-052. Second program and separate check of bAbI.** `results/second_helm.csv, results/second_helm_compare.csv; two reviews with programs of their own`
- *Second program:* same K in every row that is not made by chance (differences up to 0.0007). In the row "of these, without the kind that moves most" its lower limit is 1.93, ours 2.02. So its second part is **undecided**. By D-070 our frozen program decides and the page says both.
- *Which interval is better there:* the second one. On the ten kinds' real questions, set to a true K of 2 (40,000 tables), ours passes wrongly in 6.7%, theirs in 5.0%. Ours gives a kind one noise for all draws.
- *Verdicts recomputed from the raw replies by both reviews:* 0 of 114,000 differ. K, limits and the table by kind are the same.

**R-108. What carries the two passes.** `exploratory, groups chosen after the result; python/helm_lenient.py, R/helm_after.R, results/helm_after.csv, figures/helm_kinds.png`
- Kinds 1, 11, 12 and 13 ask where a person is, in one form of question. Examples of 12 and 13 stand in draws 1 and 2, none in draw 3. The four hold 69% of the squares and fell by 19.0 points from draw 1 to 3; the other 16 moved by +0.4.
- Two of the four, 1 and 11, are among the 11 kinds "that never had an example of their own". Without them K is 1.36 (0.72 to 1.97): by our own limit a fail. Our guard left out one kind and two relatives got past it. The prompts were open, so we could have seen this before the freeze.
- Not only the missing example: 11, 12 and 13 fell by 7 to 12 points from draw 1 to 2 as well, and kinds 10 and 14 lost their examples and did not fall.
- Part is the form of the reply: with a lenient reading K is 5.41 for all kinds and 2.29 (1.49 to 3.11) for the 11 without kind 11.
- *Broad:* 33 of 38 models, 10 of 11 makers.

**D-072. What we claim from bAbI.** `both reviews agree`
- *Claimed:* on bAbI the average shift of other kinds is a poor forecast for one kind, hardly better than no shift (6.4 against 6.6 points). Weak evidence, as said beforehand.
- *Not claimed:* that kinds move apart when the change is not aimed at them; that kinds without a matching example are safe; a rule for which kinds move; anything on revised questions or models of 2026. It does not repeat B2 either: there the average stood still, here it fell by 3.5 points.
- *Lesson for the next rules:* a guard must take out groups that belong together (questions of one form, categories that are related, models of one maker), not only the single largest one. Such groups are named before the freeze.

**R-109. One measure on every revision opened so far: how far a single model lies from where its other result puts it.** `exploratory; R/single_model_miss.R, R/single_models.R, results/single_models.csv, figures/single_models.png`
- *Measure (K):* foretell a model's share right on some questions from its share on others, by a line through the models of all other makers. K is the typical miss in points, with the noise of the questions taken off and every maker counting the same.
- *New questions of another kind or a later period:* 3.8 and 2.3 (MMLU to MMLU-Pro, two pools), 7.1 (LiveCodeBench), 7.6 (LiveBench). *New questions made like the old ones:* 0.6 twice (CIFAR-10.1).
- *Whole scores:* 0.0 to 2.1 in 14 sets with an unchanged set-up (8 clearly under 2, none clearly over), 1.5 to 4.9 in 5 sets with a changed one.
- *Does the kind of question explain the large misses?* Open. Weighting the old questions to the subjects of the new ones hardly changes them (3.8 to 3.5, 2.3 to 1.9, 7.1 to 7.0, 7.6 to 7.1). But the subjects on file are coarse: on LiveBench none of the new questions belongs to a task that stayed.
- *Limits:* three to five benchmarks, few makers, points of different size. Without one maker the 7.1 becomes 3.3.

**D-073. The test on MMBench 1.0 to 1.1 gets another question than planned.** `notes/rules_mmbench.md`
- *Planned:* do identical questions speak for the removed ones as well as ten reruns (T1 of design v6)? Both reviews turned this down. The identical questions are 78% of the new version and most replies are copies, so that comparison could not come out against them. On made-up replies it "held" in 16 of 16 cases, even with large effects. **T1 stays undecided.**
- *Now:* how far off are we for one model on the questions that came in, if we know its result on those that stayed? One deciding number, K, with a limit of 2 points: below, above or undecided.
- *Why the added questions and not the removed ones:* the removed ones were found with the help of model replies and are known to be faulty.
- *This changes what `context.md` said:* that MMBench stays closed because it cannot test our claim. It still cannot. It tests part of the main question ("model by model").
- *What would have kept the old plan:* replies that were given again for both versions, or a new version in which the identical questions are a small part.

**D-074. What the two reviews changed before the freeze.** `three rounds; drafts 1 to 4`
- *A stop rule that threw true results away.* Our control dealt out common questions with the categories of the new ones. Where makers really differ by category it said "above" in 94 of 100 made-up cases, and the rule would have voided the test. Now a random control decides, in both directions, and the control by category only describes.
- *A control that could not fail.* "Above" never came out of it, even with no noise taken off. Now a mean far from 0 stops the test as well.
- *"Carried by" said too much.* At a true K of 3 a guard falls in about a quarter of cases in which nothing carries the result. The sentence now gives only the limit.
- *No prediction.* We had written "above". CIFAR-10.1 speaks against it, so the rules now give both sides and predict nothing.
- *A guard more:* the common questions weighted to the categories of the new ones. In trials it tells the two cases apart: it fell in 5 of 100 cases when the changed mix had no part in the miss, and always when the mix was the whole cause.
- *Who is left out:* every model of OpenAI, Anthropic, Google, Meta, Mistral and xAI, because on more than 2% of the questions of some part their replies name no option. Said in the rules and on the results page.
- *A hole in our own guard:* the measuring program did not check the checksums, and the store did not notice files missing from the repository. Both do now.
- *Makers and release months* were collected from public sources without sight of a score (135 models, 41 makers; some months only likely). Version 1.1 came out on 29 April 2024.
- *Read before the freeze:* MMBench-Live (arXiv 2607.01813), in full except for its figures. It reports correlations over six models, no error for a single model and no link.

**A-053. MMBench opened, once.** `30 December 2026, 04:05, after commit 91fa56c; python/mmbench_store.py real, R/mmbench.R real; results/mmbench_{numbers,groups,control}.csv, results/mmbench_verdict.txt`
- Tables of verdicts: English `94e824fcc6ad554ca547163d7bf96a4b94b891dc89220d1606cb8ebfbd73dd1f`, Chinese `9c5bdfa254b98c36392bb642a1a42fab88f05569f650dba29b9f48892e0fb9b0` (sha256).
- *Verdict: undecided.* K 1.98 points (1.61 to 2.46), limit 2. 134 models of 41 makers; one left out near chance.
- *The random control passed:* K squared 0.02 on average, "above" in 0 of 200 draws.
- Nothing else had been explained or added when this was written.

**A-054. MMBench checked: second program, two separate checks, and a faulty file.** `30 December 2026; python/second_mmbench.py, results/second_mmbench.csv; python/mmbench_keys.py, results/mmbench_keys.csv; python/mmbench_corrected.py, results/mmbench_corrected_*`
- *Second program,* written from the rules alone: 1.98 (1.61 to 2.46), undecided, same guards. *Two separate checks* with their own readers, grading and code: 1.99 (1.62 to 2.47) and 1.97 (1.60 to 2.45). Both had used each file's own key and so repeated the fault described next; with the right key they give 2.00 and 1.97.
- **A fault nobody had seen before the opening:** the four files of InternVL2_5-78B have no key for the test part, so the frozen program graded those replies as wrong. Found by a review afterwards. With the key of the other files and the unchanged program: 1.98 (1.61 to 2.46), undecided. The verdict stays the one of the frozen program.
- *What changes visibly:* the number of common questions every model gets right (168 to 428), the row for the ten strongest models (-0.6 to -0.1), the category "image topic" (2.0 to 1.2).
- *Rule for every later set:* compare the key of every file with the others before the freeze.

**R-110. What lies behind the miss on MMBench.** `exploratory, after the opening`
- *My first reading was wrong.* I had read the result as "the miss is larger than any draw of our control, so new questions move single models". The review showed why that does not follow: the added questions share only 4 wordings with the common ones, and our controls dealt out single questions. Old questions dealt out by whole wordings are missed by 1.7 to 1.9 points, dealt out one by one by 0.2.
- *In squares* about a third of the miss comes from the number of questions, a third from the number of wordings, a third from the categories. Nothing measurable is common to all categories.
- *The category names stayed, the tasks inside changed* (image quality 66% right on the common questions, 14% on the added).
- *All models together:* the added questions are 17 points harder, 15 of them within the categories; the same model gets about 2 points less on version 1.1.

**D-075. What we say about MMBench.** The test did not decide. We do not say that new questions move single models, that about 2 points hold in general, or anything about training on old questions. The page shows all rows on both sides of the limit. Both reviews gave the wording.

**R-111. Can the old answers alone foretell how far single models will be off? No.** `exploratory; opened sets`
- *Idea:* take whole kinds of old questions away and see how far off the forecast for them is; that should foretell the miss on questions that really came in.
- *MMLU-Pro:* whole MMLU subjects taken away give K 0.7 to 0.8 points for the size of the new part; the questions of other sources were missed by 2.9 (134 open models) and 2.1 (140 chat models). *LiveCodeBench* by months: 1.2 against 7.1. So the old questions do not show how far off one will be. Dropped.
- *Source against subject:* the first look said that another source moves a model more than another subject. The review showed that this rests on MMLU against the rest and disappears without it (four sources). Withdrawn.

**R-112. The usual error bar, held against real revisions.** `R/error_bars.R, R/floor.R, R/figures_error_bars.R; results/error_bars.csv, results/floor.csv; notes/results_error_bars.md`
- *One number for all kinds of change:* the typical miss for one model over what the textbook formula expects, 83 comparisons. Whole score with the same prompt and settings 0.2 to 1.2 (17 comparisons), with changed ones 1.6 to 3.6 (5). Questions of other sources in MMLU-Pro 3.1 and 4.1: 95% bars held the result of 44% and 34% of the models.
- *More questions of the same sources* lower the miss only to a floor (2.9 and 2.1 points), while the bar goes on shrinking.
- *What two reviews took out:* a pooled share of bars that hold; "the usual bars are wrong" (they assume one pool of questions and say so); our own narrower bars as a picture of common practice; "about 1,000 questions are enough"; bars from other makers' models as a remedy.
- *Known before:* that a bar can go on shrinking while the spread does not (Messing 2026, for judges and prompts); that significance on one text says little about another (Berg-Kirkpatrick et al. 2012). *Not found elsewhere:* the bar of a language model's score held against questions that really came with a revision.

**D-076. What comes next: two frozen tests of one condition.** `draft of the rules outside this repository until the data are here`
- Our working thesis names three conditions for a link: the questions did not change, they are asked the same way, they come from the same pool. The first passed frozen tests. The third rests on one benchmark.
- *Same recipe:* a yearly exam, earlier years to later ones; the forecast should hold. *Other source:* one benchmark built from two sources, one run; it should fail.
- *Deciding number:* K, limit 2 points, the program of the MMBench test unchanged.
- *What would have ended this line:* the reviews saying that no unopened data fit. They found two sets.
- *Not done:* a frozen test of how often bars hold. It would test K again and could hardly fail.

**D-077. The front page starts with what we know.** The page had grown to 5,000 words in the order of time. It now gives the three answers, one picture of all comparisons and a table of every frozen test with its verdict. The old text is unchanged in [`notes/results_by_date.md`](notes/results_by_date.md) and [`notes/setup_and_data.md`](notes/setup_and_data.md); `context.md` is one page again.

**R-113. New papers on intervals, looked through on 30 December 2026.** `search; three papers read on their web pages, a fourth followed up from a citation`
- *Intervals for a fixed set of questions* (Wu, Nair and Candès, [2601.20251](https://arxiv.org/abs/2601.20251); Ye, [2611.21266](https://arxiv.org/abs/2611.21266); Gao, Liu and Zhou, [2612.40927](https://arxiv.org/abs/2612.40927)): none checks its interval on questions of a later version or of another source.
- *Closest wording:* Zhou et al., [2606.00920](https://arxiv.org/abs/2606.00920), say that a pooled interval is about twice too narrow for new problems. There it comes from counting five reruns of one problem as five problems, on 99 problems, with random halves of the same set as the only check. We use one verdict per question, so this does not enter our bars. To be cited and set apart.
- The ends of three of these papers were read through a summary only. They are read in full before a draft.

**R-114. The error-bar pages after a second round of reviews.** `R/error_bars.R (four new columns), R/figures_error_bars.R, R/floor.R; results/error_bars_controls.csv`
- *The contrast "17 comparisons without a change against 5 with one" was not fair.* In 6 of the 17 the old answers were used again or only graded again, so the shared questions could not move. In 2 of the 5 nearly all questions had changed as well. The seven updates of the function-calling leaderboard now lead: 1.6 to 3.5 times the expected error after three changes of prompt or settings, 0.3 to 1.2 times in six comparisons without one. 34 of 103 models lay outside their 95% bar, against 7 of 294.
- *Weaker than it looked:* held against noise that knows which questions are shared, it is 2.6 to 5.2 against 1.1 to 3.4. August 2024 rests on one maker.
- *Two formulas for the textbook error* stood side by side (0.85 in the chart of the floor, 0.72 in the table). The chart now uses the one of the table. Its other lines are unchanged.
- *"Makers" in MMLU-Pro were lines of base models.* Merged into makers, the bars hold for 38% and 43% of the models (34% and 44% before).
- *Taken out:* "the bar holds while prompt and settings stay" as a general sentence; "past one or two thousand questions another source tells more" (our own result on mixed sources does not support it).

**D-078. One test instead of two, on HellaSwag alone.** `before any download`
- *The bar exam is dropped.* Its board changed in 2010 and its rules in 2011, so it is not one recipe; later laws may have outdated old keys; replies that cannot be read count as wrong.
- *HellaSwag carries both arms in one run:* from questions of one source to those of the other, and from some topics to other topics with the same mix of sources. Only the columns with the verdicts are needed, a few kilobytes for a model, so many more makers can take part.
- *Known beforehand:* averages by source are public for some models, and we know single facts of that kind. None is about how far one model lies from its forecast. The rules will list this.
- The limit and the deciding number are being worked out in simulations on opened data, before any download.

**R-115. It need not be another source.** `R/mmlu_groups.R, python/mmlu_subjects.py; results/mmlu_groups.csv; exploratory, opened data; pointed out by a review, worked out again with our own program`
- Inside MMLU, one benchmark in one run, science and mathematics forecast one model's result on the humanities with a miss of 3.2 (open models) and 2.8 points (chat models) beyond the noise of the questions. For the other sources in MMLU-Pro it was 2.9 and 2.1.
- The 57 subjects dealt into two halves: 1.5 and 1.3. The questions dealt into two halves: 0 and 0.2.
- *What follows:* "the same pool" in our table means the same mix of kinds of question. A broad mix averages much out. Whether a source adds something of its own is open, and the next test cannot separate it from content and length either; its rules will say so.

**A-055. Front page, one page and error-bar page signed and pushed.** Two rounds of two reviews. Corrected in the second: the kind of question in place of the source; the row for questions alone; limits beside "four times as much"; the sentence on Perlitz et al.

**D-079. The HellaSwag test, as far as it can be fixed before the data.** `results/hellaswag_models.csv, python/hellaswag_store.py; no verdict read, nothing downloaded but file lists and footers`
- *Deciding number:* K, the typical miss for one model beyond the noise of the questions, limit 1.5 points for both arms. The ratio to the textbook error stands beside it, because it grows with the number of questions. A limit of 2, as on MMBench, would sit on the values we expect; 1.5 is informed by opened data and a weaker claim. At 1.5 MMBench would have been above; its verdict stays undecided.
- *Two lines must agree,* the straight one and a parabola. With made-up models of one single ability and 25% guessing, the straight line alone misses by up to 2.7 points from an easy to a hard set of questions.
- *Models:* 360 of 46 makers who trained their own base models mainly on English, chosen by name; about 30 makers are expected to be left after models near chance are taken out, at least 25 are needed.
- *Open until the question file is here:* the arm with other topics of the same sources needs enough topics on each side. The rule for that is written before they are counted.

**A-056. The program of the HellaSwag test is written and tried.** `R/hellaswag.R try, on made-up data; no download, no verdict read`
- On opened data (questions of other sources in MMLU-Pro) its straight line gives what `R/single_model_miss.R` gives (2.91 and 2.13), and the parabola 2.77 and 2.13. Models outside the range of all other makers are not scored: 2 and 5 there.
- *Fixed before any count of the questions:* which form the arm with other topics takes. The official split if both sides hold at least 50 effective topics; otherwise halves of the ActivityNet topics if each holds 30; otherwise no such arm, and condition 3 cannot come out as supported.
- *Corrected:* 19 models stood in the list with size 0. Their size is now taken from the name or left empty.

**D-080. The owner allowed the download of the HellaSwag files.** `30 December 2026; public files on Hugging Face, free`

**A-057. The files are here and checked, without a score.** `python/hellaswag_store.py fetch, blind; results/hellaswag_questions.csv, results/hellaswag_checksums.csv; 62 MB fetched, 11 MB kept`
- *The program had to be changed twice on the real files.* They hold their rows in 11 blocks, not one, and five older files hold 0 and 1 as text. The site also limits how often it may be asked; the program now waits when told so.
- *Newer files carry no answer key* (296 of 360). They are checked by their packed column of questions: the same sizes in every block and the same bytes in three pieces as in one newer file, whose 10,042 texts equal those of an older file with a key.
- *Result:* all 10,042 questions found in the public set; 359 of 360 files pass. The verdicts of `openbmb/MiniCPM-2B-dpo-bf16-llama-format` do not go with those of the others, so it is left out. 45 makers. Of every check only passed or failed was printed.

**R-116. ActivityNet has too few topics for the second arm.** `counted from the public questions, no verdict read`
- The rules asked for 30 effective topics in the poorer half of ActivityNet's activities. The count gave 23.6: 11 of the 173 activities hold 97 to 140 questions each, the median activity 11.
- WikiHow has 19 labels, 5.2 effective ones; one label is 39% of its questions.

**D-081. The second arm has no verdict, and the test can no longer support the third condition.** `both reviews`
- *A cure was at hand:* at most 50 questions of an activity would give 48.6 effective topics. It was proposed, and one review would sign only without it: the limit had been set before the count to stop exactly such a step. Accepted.
- *A stronger reason came out of the same round:* the first arm has the same weakness. Five effective labels in WikiHow could by themselves make a model miss by about 1.8 points (rough, from the spread between MMLU's subjects). So a miss from ActivityNet to WikiHow would not show that the source is the reason.
- *What is left:* the test can refute the third condition here, or leave it open. Both forms of the second arm are shown beside, without a verdict.
- *Why it is still worth opening:* it can fail, it costs nothing more, and nobody has published how far single models miss from one pool to the other beyond the noise.

**A-058. Rules of the HellaSwag test frozen.** `notes/rules_hellaswag.md, with the checksums of six files`
- Deciding number: K from ActivityNet to WikiHow, limit 1.5 points, straight line and parabola must agree. The whole program ran on the real questions and models with made-up verdicts before the freeze.
- Neither signature is fully blind: both reviews remember averages by source of a few early models from the paper of the benchmark. The rules say so.

**A-059. HellaSwag test opened once, 30 December 2026, 07:38.** `python/hellaswag_store.py real, R/hellaswag.R real; results/hellaswag_verdict.txt, results/hellaswag_numbers.csv, results/hellaswag_control.csv, results/hellaswag_curve.csv`
- **Verdict: above.** From ActivityNet to WikiHow the typical miss for one model is 1.90 points beyond the noise of the questions (1.57 to 2.35; with the parabola 1.89, 1.54 to 2.38). Limit 1.5.
- Random halves of the same questions: 0 of 200 draws above, K² 0.01 on average, so the stop rule does not apply.
- 357 models of 45 makers; 2 left out near chance, 2 not scored because they lie outside the range of the other makers.
- *By the rules this does not settle the third condition:* WikiHow has 5.2 effective labels, and a miss of about this size was expected from few topics alone.
- Written down before the side rows were read; the second program and the separate checks follow.

**A-060. The HellaSwag result is checked.** `python/second_hellaswag.py, results/hellaswag_second.csv; two separate checks`
- *Second program,* from the text of the rules alone: above, 1.90 (1.56 to 2.35), parabola 1.89 (1.54 to 2.38), 0 of 200 random halves above.
- *Separate checks:* both reproduced K. The averages of all 359 models equal those of the raw columns; 357 agree with the leaderboard to 0.1 points, two models of one maker lie 4 points below it (probably another run; without the maker K is 1.90).
- *The sentence both reviews ask for:* above the limit, but narrowly. About 2 points is steady (1.6 to 2.0 in every variant of this direction), that it is more than 1.5 is not: there are 4 makers without any one of which the lower limit falls just under 1.5 (5 with the parabola; lowest 1.45).

**R-117. What the HellaSwag result says, and what it does not.** `results/hellaswag_numbers.csv; notes/results_hellaswag.md; all but the first line exploratory`
- From one pool to the other a single model misses its forecast by about 2 points beyond the noise. The third condition is not settled by it.
- Between two groups of topics inside WikiHow it is 1.1 to 1.3 points, between halves of ActivityNet's activities 0.2. So the source is not shown to be the reason.
- *Corrected:* the guess that few topics alone would give about 1.8 points came from MMLU's subjects and looks too high here.
- *The usual error bar:* the miss is 1.36 times the textbook error (1.17 to 1.59) and 84% of the models lie inside their 95% bar. Inside one pool the ratio is about 0.6, because models find the same questions hard and the formula does not know it.

**R-118. Close models swap places between the pools.** `R/hellaswag_after.R, results/hellaswag_after.csv; exploratory, thought of after the opening`
- Of pairs from different makers 1 to 2 points apart on ActivityNet, 25% stand the other way round on WikiHow (22% with makers alike, standard error about 5), against 1 to 3% between random parts of the same sizes.
- Fine-tuned models lie lower on WikiHow, against the forecast, than base models of the same maker: 10 of 12 makers, 1.4 points (standard error 0.5). Taking this out leaves K at 1.9.
- Length cannot be separated: 12 against 32 words, only 179 questions a side match. Inside one source a gap of 7 to 8 words gives 0.6 to 0.8 points, so it may be a large part.

**D-082. The third condition stays a working thesis.** HellaSwag could refute it and did not; by its rules it cannot support it. MMBench did not decide, bAbI is weak evidence on averages, MMLU-Pro and MMLU are exploratory. The word "passed" is not used for HellaSwag, because it would read as support. It is written as "from another pool", never as "from another source".

**R-119. The closest papers read in full, and a second search.** `30 December 2026; four papers read in full, about 40 works looked up; notes outside this repository`
- *Error bars.* Wu, Nair and Candès ([2601.20251](https://arxiv.org/abs/2601.20251)), Ye ([2611.21266](https://arxiv.org/abs/2611.21266)), Gao, Liu and Zhou ([2612.40927](https://arxiv.org/abs/2612.40927)) and Zhou et al. ([2606.00920](https://arxiv.org/abs/2606.00920)) check their intervals on the same questions drawn again, on reruns or on simulated data. None checks them on questions of a new version or another pool, or under another prompt. "Twice too narrow" in the last one comes from counting five reruns of 99 problems as 495 problems, as we had thought.
- *Known before us:* that error statements hold between random halves of one collection (Cormack and Lynam 2007, 110 search systems, read in full); that close pairs of models change order when questions are chosen by how they favour families of models (Zheng and Yang 2026, [2609.00482](https://arxiv.org/abs/2609.00482), HellaSwag among the sets); a line from MMLU to MMLU-Pro through six models, never checked against further models (Costa 2026, [2608.14903](https://arxiv.org/abs/2608.14903)). The last two were already in our notes.
- *Not found:* a link between versions of a function-calling leaderboard, of MMBench 1.0 to 1.1 or of MMLU-Redux; the bar of a language model's score held against questions of another pool; a count of pairs that change order between the two pools of HellaSwag.
- *Not used:* a search result said that a second prompt moved the average gap in GSM1k by 1% and single models by 13 points. Read at the source, no such average could be found. It is not cited.
- *Still to read:* Cormack and Lynam 2006 (only its abstract was reached); appendix E of [2606.24020](https://arxiv.org/abs/2606.24020), which gives intervals for a benchmark left out.

**D-083. What is still weak before a paper.** Of the three conditions, the second (asked and graded the same way) has no frozen test for single models. The numbers from the function-calling leaderboard (1.6 to 3.5 times the expected error) were found after opening. Either such a test is made first, on results nobody here has looked at, or the paper calls this part exploratory. The owner decides.

**D-084. One more frozen test before the draft (answers D-083).** The owner chose it on 30 December 2026: a test of the second condition for single models, on free public results nobody here has looked at. The draft waits for it. There is no third benchmark after this one.

**R-120. Which results could test it.** `names of runs and models, settings and file sizes only; no score read`
- *Left out:* a study of 18 formats that publishes averages only; the second Open LLM Leaderboard with and without a chat template (14 pairs with the same weights, none at the same precision); a Czech collection that keeps one prompt per task; prompt variants of MMLU for 15 models of 4 makers; a gated store, whose terms we do not accept for the owner; HELM MATH with and without worked solutions (outcome known).
- *BigCodeBench, first choice, dropped after a review:* 118 models of 15 makers under two prompts, but the second prompt rewrites the task. That is a change of the questions (condition 1), not of the way they are asked. Rules and program were written and are not used.
- *Chosen:* the same questions at two places, HELM and the first Open LLM Leaderboard. MMLU: 23 models of 10 makers at both, 14,042 questions. GSM8K: 26 models of 11 makers, 1,000 questions.
- *The control the first draft lacked:* 64 models of 15 makers ran MMLU twice or more on the leaderboard with the same version of its program; 33 of 14 makers are used. In only 4 of them the version of the weights and the number format are both unchanged, so it is "the same organisation, the same program", not a pure repeat.
- *Others were there before us:* Takayama and Shimizu ([2611.33493](https://arxiv.org/abs/2611.33493), 24 November 2026) use MMLU of the same two places in one model of abilities and difficulties, with 22 models at both, 21 of them ours. The paper was read for us by its methods only, and its results stay closed until our test is opened. In the main sections and appendices A to G there is no error of the link, no error bar for one model's difference, no forecast and no comparison with repeats; the figures were not seen. So the data are not new, only the question put to them, and an undecided result would be worth less than on fresh data. Psychias et al. ([2612.11906](https://arxiv.org/abs/2612.11906), 7 December 2026) run a few models under several set-ups; averages.

**A-061. Rules and programs for the test on two places, not frozen.** `R/two_places.R, R/two_places_try.R, python/two_places_store.py, results/places_models.csv`
- MMLU between the two places decides; repeats on the leaderboard are the control; GSM8K is a second, weak verdict, because the leaderboard's stop rule is known to have cut replies.
- *From the reviews of two drafts:* one model whose run fell apart at one place is enough to give "above" (94% in trials with made-up verdicts), so such runs are named and left out of the line; repeats count only with the same version of the program; HELM's settings for its MMLU run of Mistral 7B name another endpoint (`mistral-tiny`), so that model is out.
- *Chances, made-up models, the real numbers of models and makers:* MMLU gives "above" in 26% of cases if single models move by 2 points, 63% at 2.5, 92% at 3, and "below" in 22% at 1 point. It may well end undecided.
- *Tried on made-up files in the real shape, with planted faults* (two models swapped, a copied row, a missing file, broken texts): all found. The trial showed two errors of the program: a column name that clashed, and five questions too short to be matched by their last 40 letters.
- *Corrected in the fourth draft, after both reviews:* the frozen test on the function-calling leaderboard did not show that the second condition matters for averages, it failed in 3 of 3 cases; the third draft had this wrong. Broken runs are named in every sentence. No sentence says which part of the set-up does it. If this test ends undecided or below, the second condition rests on no frozen test.
- *Corrected in the download program, from a review:* its public list of checksums would have shown per model how many replies were in no readable form, which is a limit for the score; now only passed or failed. The key of every run is compared with ours (our own lesson from MMBench). A missing file stops everything. The rules file itself must be in the repository.
- *Signed by both reviews:* the rules (fourth draft). `R/two_places.R` and the download program are signed by the statistics review, the second one with its own patch: missing question texts, or a kept run that is not the same when fetched again, now stop the blind check before anything is written, and it can be made only once.
- Next: the owner agrees to the download (about 160 MB; the letters for the check of the keys add some 30 MB), a trial on one run of each sort, blind checks, freeze.

**D-085. The files for the test on two places may be fetched.** The owner agreed on 30 December 2026: public result files of HELM and of the first Open LLM Leaderboard, about 160 MB.

**R-121. How each place asks, looked up before the freeze.** `prompts of 6 MMLU subjects and the GSM8K settings; no score read`
- MMLU: both show the same five examples of the development part, in another order. HELM writes "Question:" before each question, the leaderboard does not. GSM8K: other examples, other stop rule, other way of finding the answer.
- Four MMLU questions have the right option twice. HELM accepts either letter, the leaderboard one of them, so they are left out at both places.
- 28 MMLU questions stand twice in the benchmark with the same key; runs are matched by text and place.

**A-062. Files fetched, checked without showing a score, rules frozen.** `python/two_places_store.py, notes/rules_two_places.md, results/places_models.csv, places_questions.csv, places_checksums.csv`
- A trial with one run of each sort came first. It showed that HELM's files can be fetched packed (a ninth of the size), and that the leaderboard keeps the bare question for GSM8K, so none was found until the matching was corrected (then all). The checksum of HELM's question files in the public list is that of the packed file and changes with the time of packing; the mark used now is the checksum and length of the content (8 of 8 files unpacked and compared: the same).
- *Blind checks, once:* all 14,042 and 1,000 questions found, the 4 above left out, no row missing, both kept runs fetched again the same, no two different models with one row, no mixed-up model, 6 exact copies among the 33 repeats. In GSM8K 8 of 26 leaderboard runs have more than one reply in five without the asked ending. No model left out: 23, 33, 26 and 14 models as planned.
- *A second program* (`python/second_places.py`) was written from the text of the rules alone, before the opening. On made-up verdicts, also with the real lists, both agree to two decimals in the miss, its limits and the comparison with repeats. Its author found a contradiction in the rules (what is written if the verdict is "below" and a run fell apart); corrected before the freeze.
- *Frozen* with the checksums of eight files, the second program among them. Both reviews signed. No score has been computed for display or shown for this test.

**A-063. The test on two places opened, once (30 December 2026, 13:57).** `python/two_places_store.py real, R/two_places.R real; results/places_*.csv, results/places_verdict.txt`
- The rules were pushed first (`6638777`), the verdict was pushed as it came out (`8eb8af4`), and only then were the rows beside it read.

**R-122. MMLU at two places: undecided.** [`notes/results_two_places.md`](notes/results_two_places.md)
- *Deciding comparison, HELM to the first Open LLM Leaderboard:* 1.79 points (0.73 to 5.19), limit 1.5; 20 models of 10 makers scored. The second condition is not settled for single models.
- *Control, the leaderboard's own repeats with the same version of the program:* below, 0.57 (0.26 to 1.36), not by much: without one of three makers the upper limit reaches 1.5 or more.
- *GSM8K:* above, 10.6 (6.3 to 20.0), expected from the known fault of the stop rule, weak evidence.
- The first two are not shown to differ. The second program gives the same K, limits and verdicts. Both separate checks agree; one went back to the fetched files, and three models were compared with HELM's own published statistics.
- *Seen afterwards, no verdict:* the wide range comes from one maker. Command R and Command R+ score 3.2 and 6.2 points lower at HELM; the other 21 models differ by at most 1.1. Without that maker 0.49 (0.32 to 0.77). Why these two, the test cannot say.
- *Refused by the reviews and not written:* a headline that set these two models against the rest (a tendency beside "undecided"); "a repeat is safe, another place is not"; "without that maker it is like a repeat".

**R-123. The closest paper, read after the opening.** Takayama and Shimizu ([2611.33493](https://arxiv.org/abs/2611.33493)) report systematic shifts of *ability* between the two places, and that the rest varies across models and subjects. With the likeliest letter instead of probabilities the averages come much closer. In their Figure 8a we read 21 of 22 models near the diagonal; the one off it should be Mistral 7B, by elimination and by its leaderboard result, which we had left out before the freeze because HELM's settings name another endpoint. They do not say which model it is, and warn in general that equal names need not mean equal weights. No error of the link, no forecast for a model left out, no repeats.
- *Corrected after the reviews of the text:* a draft of the results page said that no repeat of a Cohere model exists. There is one on the leaderboard in 4 bit, and HELM Lite holds runs on five subjects. Not looked at.

**D-086. The three conditions are now called assumptions.** "Needs three things" was too strong. The second one (asked, run and graded the same way) failed a frozen test for averages and is undecided for single models; it stays as a precaution. By D-084 no further test comes before the draft. Whether the draft starts is the owner's decision.

**D-087. The draft of the paper starts (30 December 2026).** The owner gave the word. It is written outside this repository. Every number in it is looked up again in the result tables by a program.

**R-124. Two corrections found while the tests were listed for the paper.** `README.md, context.md`
- *Wrong set named.* The front page said that "kept questions that changed break a link" passed a frozen test on the 142 unseen chat models. The rules for that set (`notes/analysis_rules_v3.md`, R1 to R3) hold no such test: the error of that link was to be shown beside, without a limit. It was 15.2 and 15.0 points. The tests with a limit are H3 on the 134 open models, D3 on the 42 hosted ones and the table for GSM8K to GSM-Symbolic. The finding stands, the place was wrong.
- *Order of the first rules cannot be checked from outside.* `notes/analysis_rules.md` and the first results went online in one commit (`fd0cab7`). The rules were written before the comparison was run, as noted at the time (D-019), but the history of this repository does not prove it. For every later test the rules are in an earlier commit than the result: a day earlier for the function-calling leaderboard, minutes to hours for the others.
- The table of tests on the front page left out several rules of the first days, among them two that were not supported. It now lists them.

**A-064. The paper draft is written and reviewed (30 December 2026).** Outside this repository. First full version, then a second one after two reviews, a cold reading, a check of every number against `results/` and a check of the sources cited. The reviews asked for a common scale for all comparisons of single models and for the leaderboard in points; both were missing here and are added: `R/updates_points.R`, `R/one_scale.R`.

**R-125. Two tables and one correction.** [`notes/results_error_bars.md`](notes/results_error_bars.md) (exploratory)
- *Leaderboard in points* (`results/updates_points.csv`): after a changed prompt or other settings one model typically lies 4.9, 3.6 and 1.5 points from its forecast beyond the noise of the questions; without a change 0.1 to 1.2. Against the models that did not meet the change: 3.9 times (90% limits 1.3 to 12) and 4.3 times (2.7 to 6.8), noise included. One maker carries much of the first.
- *One scale for all* (`results/one_scale.csv`): typical miss in points and the share of models inside the usual 95% bar. MMLU-Pro, other sources: 38% and 43%, makers counted alike. HellaSwag: 84%. MMBench: 90%. So the bar does not fail everywhere to the same degree, and the pages that named only MMLU-Pro were one-sided.
- *Correction:* the pages read as if a changed prompt leaves the average alone. That holds for three updates of one leaderboard. On identical questions averages did move elsewhere: 2.5 and 4.2 points on MMLU, 0.7, 2.8 and 3.5 on bAbI, 7.9 on GSM8K between two places (known fault). Front page, context page and results page now say so.
- *Wording:* Perlitz et al. (2024) report "a similar ranking" from a fraction of the questions, not "the right order"; and theirs is about rankings, so "something close" to our floor said too much.

**D-088. Points before ratios.** Single models are reported first in points beyond the noise of the questions, with the ratio to the usual error beside it: a ratio grows with the number of questions, a miss in points does not. The share inside the bar is left out where the same questions were asked twice, because the bar is not made for that case.

**R-126. Shares inside the error bar are now counted two ways.** `R/one_scale.R`, [`notes/results_error_bars.md`](notes/results_error_bars.md), section 4
- A review found that shares given as "of the models" counted every maker (or line of base models) alike. By model they differ: MMLU-Pro 52% and 41% (by maker 38% and 43%), HellaSwag 69% (84%), MMBench 88% (90%). Front page and results page now give both.
- The common scale now also holds the comparisons where the bar held (CIFAR-10.1, LiveBench) and those with the largest misses (LiveBench 7.6 points, LiveCodeBench 7.1). Without them the table was one-sided.
- *Whole scores added:* in the 17 comparisons with unchanged prompt and settings the bar held 89 to 100% of the results by maker; from MMLU to MMLU-Pro 47% and 50%, with a typical miss of 1.9 and 2.1 points where the formula expects 0.5 and 0.6. The page had shown this only as ratios. Asked for by the second review of the draft.
- *Random halves:* now 400 draws instead of 40; the share inside had moved between 97% and 98% with the draw.
- *Source and subject go together in MMLU-Pro:* 3,723 of the 6,810 questions from MMLU (55%) are in five subjects without a single question of another source.

**R-127. Corrections from the last round of reviews.** `README.md, context.md, notes/results_error_bars.md`
- *Ten reruns on the 42 hosted models:* the front page said "passed". The frozen rule D2 asked for two things, averages within 2.5 points (met, 0.9 and 1.5) and close pairs in better order than through the unchanged questions (not met, 62% and 55% against 74% and 66%). As a whole it failed, as `notes/results_v3.md` had always said. Front page and context page now say so.
- *CIFAR-10.1 is one case, not two:* the two versions share about nine pictures in ten (compared by label and by the pattern of right and wrong of the 30 models: 93% of 352 telling patterns of v4 also stand in v6, 1% in CIFAR-10).
- *What the usual error bar is good for:* our clean evidence that it holds is thin, random halves of one set and CIFAR-10.1. Most of the 17 comparisons with an unchanged set-up share many questions.

**A-065. Third version of the paper draft, signed by both reviews (30 December 2026).** Four rounds in all. Shorter main text; the table of all data sets and the overview table moved to the appendix. 347 numbers read out of the draft and 150 headline numbers agree with `results/`. Not done: setting it in the template of a venue, a reading by a person outside the project, and a last search of the literature before it is submitted.

**D-089. What we advise a reader to do.** We no longer say that the usual error bar can be trusted where prompt and settings stayed; the clean evidence for that is too thin (R-127). The advice is now: if the new questions come from elsewhere, or the prompt or the grader changed, do not rely on the usual bar for one model; forecast each model that took both versions from the others and use the size of those misses.

**A-066. All charts redrawn in one look (30 December 2026).** `R/plot_style.R, R/figures_paper.R, R/points.R, README.md, notes/results_error_bars.md, notes/results_hellaswag.md, notes/results_two_places.md`
- *Why:* the owner found that the charts looked machine-made. Six papers with well-known figures on accuracy lines, error bars and new test sets were read for how they draw and write (arXiv 1902.10811, 2107.04649, 2411.00640, 2402.14992, 2405.00332, 2304.15004), and two guides on writing papers.
- *What they have in common:* they show the models themselves before any summary, one point per model, one result against another; black frame, few and dark colours, a second sign beside every colour, axes that name a quantity with its unit, and a caption whose first sentence says what to see. Ours had summary dots, sentences as labels and bright colours.
- *Changed:* one style file for all charts; new charts with one point per model (`figures/one_model.png`, `figures/updates_models.png`, `figures/evaluators.png`). The front page and the three result pages above show the new ones. Pages that record a certain day keep the charts of that day.
- The paper draft (outside this repository) was edited with the same aim: shorter, one word for one thing, and a dagger on every result whose rule was fixed in advance.

**R-128. One row per model behind the main comparisons.** `R/points.R`, `results/points.csv`, `results/points_curves.csv` (exploratory)
- For MMLU-Pro in random halves, MMLU-Pro by source and HellaSwag by source: result on the first set, on the second, the forecast from all other makers, half the width of the usual 95% bar, and whether the result lies inside. The shares agree with `results/one_scale.csv`.
- *Seen in the new chart:* on HellaSwag 111 of 355 models lie outside their bar, 92 of them below the forecast, and 68 of these 92 are of two makers with many models (46 and 22). The line counts every maker alike, so a maker with many models can fill one side of the picture. The mean distance from the forecast is -0.7 points when every model counts alike and 0.0 when every maker does. This is why both ways of counting are always given.
- *The random split shown is a usual one:* over 200 splits a separate program found a mean share inside of 97.9% by model and 97.4% by maker; the split shown has 97.8% and 96.9%.

**D-090. Rules for charts and for restyling a text.** (1) Every chart comes from one style file and shows single models where there are any. (2) A change of style is reviewed like a change of content: the two reviews of the restyled draft found no wrong number, but asked for 19 corrections, most of them where a smoother sentence said more than the tests allow or had lost a caveat ("9 to 15 points" without saying through which questions; "everything without a dagger is exploratory", which was not so in the appendix; a caption that said all models but two agree). All are corrected.

**A-067. The paper draft set in a conference template (30 December 2026).** `R/plot_style.R, R/figures_paper.R`
- The fourth version of the draft (outside this repository) is now also typeset with LaTeX in the public template of COLM 2026. All 1,121 numbers of the draft were found again in the typeset file; no number or verdict changed, some labels of the main table are shorter.
- *Length:* the main text takes 11 and a third pages; the template and the usual conferences allow nine. Next step: cut the main text to nine pages and move, not delete, what the tests need for their caveats.
- *Charts:* typeface and folder can now be set from outside (`FIGURE_FACE`, `FIGURE_FOLDER`), so that the charts in the paper have the typeface of its text. The charts on the public pages keep theirs.

**A-068. A page for somebody outside the project who wants to check a test (30 December 2026).** `notes/check_it_yourself.md, python/hellaswag_table.py`
- Why: nobody outside the project has rerun any of our tests, and both reviews name this as the weakest point that can be mended. HellaSwag is used because one number decides it and its data are public.
- The page has two ways: run our program on files one fetches oneself, or write an own program from the rules alone. It says beforehand what counts as the same result (K and both limits within 0.05 points, same verdict) and asks for a report whatever comes out.
- Tried by us in a fresh copy of the public repository: one model's file fetched again is the same byte for byte; the test and the second program give all five result files again, byte for byte (100 and 30 seconds). The other files were copied from our disk, not fetched again. This is our own rerun of our own program and **not** the outside check.
- One trap found: the frozen program compares packed files, and another computer may pack the same verdicts differently. `python/hellaswag_table.py` builds the same table and compares its content. The frozen programs are unchanged.
- `R/plot_style.R` can also draw lower charts (`FIGURE_HIGH`), for the paper's page limit. The charts here are unchanged.

**A-069. Fifth version of the paper draft: nine pages, signed by both reviews (30 December 2026).** outside this repository; `R/rerun_families.R`
- The main text went from 11 and a third pages in the conference template to nine, 23 pages in all. Nothing was deleted: what left the main text is in the appendices.
- *Two rounds of review.* The first asked for 43 changes, most of them where a shorter sentence had lost a caveat. The second found two more in the main text and two in the appendix. No verdict changed.
- *A wrong sign, also in the signed fourth version:* in our own run with one prompt the 42 hosted models rose by 0.4 points on the unchanged questions (-0.5 to 1.4; 64.96% to 65.37%); the draft said they lost 0.4. `results/rev_changes.csv` counts old minus new, and our number check had the same sign built in. The check now looks at the direction too, and all other signs in that section were computed again from the stored answers: they are right. The pages here do not hold the mistake; where this log says "moved by -0.4" for these models (28 December), it counts old minus new like the table.
- *A caveat that stood here but not in the draft:* the pass of ten reruns on the 142 chat models is not robust. See R-129.

**R-129. How robust is "ten reruns keep averages within 2.5 points"?** `R/rerun_families.R`, `results/rerun_families.csv` (exploratory, 40 s)
- R-057 named 40% from a review, without a public program. Now there is one: whole families are drawn again with replacement, 2,000 times, and the frozen recipe is measured anew.
- *142 chat models:* the error over divisions by family is above 2.5 points in 40% of the draws if a family drawn twice stays on one side of a division (harsh: few families are left to divide), and in 12% if its copies count as two families (kind: the same models can stand on both sides). By date 2 and 1%. Without the two broken runs 19 and 1% by family. On the 42 hosted models 16 and 1%.
- *What follows:* the verdict stays, since its rule had no such condition; the README, `context.md` and the draft now say "not robust" beside it.

**A-070. A program for single models on anybody's data (30 December 2026).** `R/check_one_model.R, R/check_one_model_tests.R`
- Why: the draft advises to predict each model that took both versions from the others and to use the errors one sees. Until now that needed our own table format. The program takes two files `model, question, correct` and one `model, developer`.
- It prints K with its interval over developers, how many results the usual 95% interval holds (every developer alike and every model alike), the same with a curved line, a control with random halves, and the models that look broken. It gives a verdict only if a limit is named beforehand, refuses fewer than 8 developers, gaps, doubles and anything but 0 and 1, and does not judge models outside the range of the others.
- *Tests:* `selftest` on made-up answers with a known error (0, 2 and 4 points: found 0.3, 2.0 and 4.0) and one try of every refusal: pass. `known` on the stored answers: every number for single models in our main table comes back, largest difference 0.008 points in K and 0.3 in coverage: pass. Made-up answers are used only to test the program, never as evidence.
- *Limits, stated in its header:* with no true error it says about 0.3 and not 0; it checks a link on models that took both sets and gives no error bar for a new model.
- The page for an outside check (A-068) was made clearer after a review: the question comes first, our answers are folded away, and there is a table of the messages with which the program refuses.

**D-091. What is cut from the main text goes to the appendix, and a sentence that is shortened is checked for the caveat it had.** Both reviews read shortened text like new text, and so they did here.

**A-071. Back to the question of a method: two free checks (30 December 2026).** `notes/results_profile.md`, `notes/profile_check_plan.md`; exploratory
- Why: the owner finds that the paper describes a fault and offers no remedy. Before a new direction is chosen: is it new, is it useful, can it work? The paper and all results stay as they are.
- *Literature:* skill profiles that foretell scores on other tasks exist (Growing Pains, WILD); choosing anchor questions for transfer largely too. Not found: an interval for one model of an unseen developer on another pool of questions whose coverage was checked; a verdict "not worse" tested on another pool.

**R-130. Answer patterns foretell little of the miss.** The error for one model falls by 2 to 20%. A forecast from thousands of old answers is worth about 200 to 420 new questions of the target (1,250 in one case).

**R-131. "Not worse" fails on another pool.** Of pairs in which the new model is 2 to 4 points worse, a paired test on 3,000 questions says "not worse" in about 1% of cases on questions of the target and in 14 to 31% on questions of another pool; with 300 questions 2 to 3% and 6 to 13%. Exploratory, not checked separately, not in the README.

**D-092. No new direction is fixed yet.** `waiting for the owner`

**A-072. Real updates instead of any two models (30 December 2026, evening).** `notes/results_profile.md`, last part; `notes/update_pairs.md`, `R/export_updates.R`, `python/update_check.py`; exploratory
- The list of old and new models was written from their names, before a score of a pair was looked at. Three entries were changed before the first result: two did not follow the rule, one model is not in the MMLU sets.
- Read at the source, for the choice of a direction: the open problems named in a roadmap for the measurement of AI (April 2026), in NIST AI 800-3 (February 2026) and in "Open Problems in AI Evaluation" (December 2026); the 61 reports of a competition on forecasting answers.

**R-132. Between two pools of questions the size of an improvement moves by 1.6 to 5.1 points beyond the draw of questions, but the verdict "not worse by more than 2 points" hardly suffers.** 137 comparisons, 75 different updates: 118 were called safe, 2 of them wrongly. In 15 the new model was 2 or more points worse on the second pool; the first pool had refused 13 of these.
- So the 14 to 31 in a hundred of R-131 hold for pairs that really are 2 to 4 points worse, and real updates are seldom such pairs. This speaks against a method whose only purpose is to repair that verdict.
- Limits: public benchmarks, not the work of a company; three and five developers for coding problems and function calling; no second program.

**D-093. No more tests until a direction is chosen; four candidates are checked for novelty and value first** (owner, 30 December 2026): which old results must be run again after a change; an error bar for one model on another benchmark; new questions of known difficulty; one scale over time.
- The new work should be hard, but chosen so that a part of it can be published if the whole fails. A paper comes first. What becomes of the finished draft is decided later; it stays as it is.
- The research question (plan v5) is unchanged. It would have stayed the only one if the owner had judged the finished results to be a method rather than a warning.

**A-073. Novelty of the four candidates checked; nothing was run (30 December 2026, night).** Searches, then the closest papers read at the source
- *Which old results must be run again:* mostly taken (sequential verdicts for updates, arXiv 2609.17560; 50 published claims tested again on 20 models, 2612.14811). *One scale over time:* mostly taken. *Difficulty from the text of a question:* mostly taken, with a weak signal everywhere. *Error bar for one model on another benchmark:* partly open, but the bars are likely to be too wide to decide anything (2606.24020).
- What came out of it: **replacing old questions by new ones that are shown to keep the score, also for models of developers that had no part in choosing them.** Partly open. Closest: a synthetic replacement of two private clinical benchmarks, checked with two models only, which held for one of the two (2612.15517). It stands or falls with one comparison: linking through a few models that take both sets may be as good and cheaper.
- Not decided. Several papers were seen as abstracts only, and one close paper was missed by the first search.

**A-074. Replacement questions looked at more closely; nothing was run (30 December 2026, night).** Searches with a second search tool, the closest papers read at the source, two rounds of both reviews
- *Known already, each part by itself:* how much of a planted leak comes through to reworded or rebuilt questions (arXiv 2609.27176, 2612.13256, 2609.22183); versions at growing distance from the original (2606.25450); changes chosen because they keep the task and expose the memory (BenchFactory, under review); choosing questions by models' answers so that a model left out gets its score back (2607.02032). Our first draft had listed the first two as open: wrong.
- *Not found:* all of it together, for models of developers that had no part, with a limit named beforehand. That is a combination and would count only with a large effect.
- *Our own numbers speak against it.* A chosen set followed by a line is a restricted forecast from the same answers, and the unrestricted one cut the error by only 2 to 20% (R-130).
- *Clean old questions* (published after the release of every model used) are in sight for mathematics and, with work, for contest code. No other field has 1,000 that are ready.
- Neither review signs the plan. Both would sign one free check on answers we already hold, with a rule written first. One of them expects it to fail (about 1 in 20 to pass, a judgement).

**D-094. Recommendation: do not follow this direction.** `waiting for the owner`
- What would have spoken for it: no earlier work on choosing questions for unseen models, or a clear gain in R-130.
- The research question (plan v5) and the finished draft are unchanged.

**A-075. Three more questions looked at after replacement questions; nothing was run (30 December 2026, night).** Searches, the closest papers read, counts by name only, both reviews
- *A. An agent benchmark is updated: which old results may be kept, and how few tasks must be run again?* Costly in practice, and the rule in use keeps results on unchanged tasks. We found no check of that rule with fresh runs, and no interval for an old agent on a new version. The estimator itself is known (used when the agent changes and the tasks stay: Zenodo 24118728). By name we can match one agent between the public list for Terminal-Bench 2.0 and the official table for 2.1; one paper ran 19 agents on both (arXiv 2611.08417) and links no trials in its text.
- *B. A benchmark is replaced: how many new questions is an old score worth?* The formula is textbook, the unit is already used (2611.40090), and it matters only where questions are expensive; there one review found no pair of benchmarks with 30 shared models.
- *C. Does a model's miss pass to its successor?* Described already for 34 models (2605.18840). Updates of a maker's own base in our sets: 23 from 12 makers (HellaSwag), 13 from 6 (MMLU); one review asks for 30 from 10.
- *Exposure of a held-out set:* the search results showed headline changes of scores between versions of tau-bench. They were not used and are not repeated here.

**R-133. The "worth" column of `results/profile_gain.csv` is too kind.** It sets the old score against plain new answers. Against new answers corrected with the other models, the old score is worth roughly 100 to 200 new questions on MMLU-Pro and MMLU and 165 to 360 on HellaSwag, not 200 to 1,250. Rough values, read between the points of `results/profile_few.csv` (8 draws); exploratory. This replaces the numbers in R-130, not its conclusion.

**D-095. Recommendation: question A, only if results per task for the same agents on both versions can be had.** `waiting for the owner`
- Neither review signs any of the three as it stands. A is the best of weak candidates, not a safe one.
- What would have spoken for B or C: a pair of expensive benchmarks with many shared models; 30 updates from 10 makers.
- Replacement questions (D-094) are taken as dropped, since the owner asked for the next question. The research question (plan v5) and the finished draft are unchanged.

**A-076. A wider list of questions, a little beyond benchmark versions; reading only (30 December 2026, night).** Nine questions, each with its closest work. Nothing was downloaded or run, and no review has seen the list.
- *D. When a coding model's score goes up, does its merged code need less repair later?* One study found no rise in merged work after gains of 5 to 18 points (arXiv 2611.23216) and could not see later repairs other than reverts. We found no study of later repair by model version. A public file exists (hokus.ai, release 2026-12: 334,081 merged pull requests); how often it names the model version is unknown.
- *E. From what age does a benchmark score stop telling how a model does on newer tests?* Saturation is studied (2602.16763); the loss of predictive power with age we did not find tested.
- Largely answered or crowded: trust in agreement between models, number of reruns, graders on newer models, rare failures, broken questions, hosts of one model, mixed set-ups in published tables.
- Order of preference: D, then E. Both would give findings, not a method. Nothing is decided; question A (D-095) still waits.

**A-077. Question D: one public file downloaded and counted, repair results not read (30 December 2026, night; the owner said yes to the file).** `prs.csv.gz`, release 2026-12, 2,442,741 bytes, checksum as published (Hokusai 2026, AI coding agent PR rework dataset, CC BY 4.0, https://hokus.ai/rework-risk/data). Programs: `python/repair_count.py`, `python/repair_pairs.py`; both leave out the repair columns when loading. The publisher has since corrected this release (2026-12.1, more Cursor and Copilot rows); the corrected file was not downloaded.

**R-134. Too little in this file for question D.** Table: `results/repair_pairs.csv`.
- 50,054 of 296,021 eligible pull requests name a model version; all but 2 of these come from one coding agent and one maker. Five versions have more than 4,000 rows each.
- Compared inside the same repository and size class, the best pair equals 10,218 pull requests on each side, the other pairs 1,012 to 7,370. The size written down before counting was about 11,000 (2.0 against 1.5 repairs in 100). No pair reaches it. Compared inside the same week too, the best pair equals 4,042.
- One repository carries 9 to 31% of the weight in a pair. If this triples the variance (an assumption), the best pair finds only a fall of about 1 in 100, half of all repairs. Five steps from an older to a newer version taken together (rough sum) would find an average fall of 0.3 to 0.6 in 100, or 0.6 to 1.1 inside the same week.
- More repositories could be collected, but the other agents do not mark the version, so a result would still be about one maker.

**D-096. Question D is not taken further with this file.** `waiting for the owner`
- What would have kept it: a pair of versions with 11,000 on each side, and versions from several makers.
- The repair columns stay unread, so a test with rules written first remains possible. The research question (plan v5) and the finished draft are unchanged.

**A-078. All open questions put through the same tests** `done, 30 December 2026`
Sixteen questions scored on novelty, free data, use outside research, method or finding, number of cases, and fit with the project. Counting of names and reading only; no scores compared. Two were left: (A) which old results may be kept after an agent benchmark is updated, and (E) from what age a benchmark stops predicting newer tests. Both reviews read the shortlist.

**R-135. Neither of the two holds as written** `reading and rough arithmetic`
- A: public trials exist for about ten same agents on Terminal-Bench 3.0 and 4.0, but every shared task changed at least in time, CPU or memory, so none is "unchanged", and one agent's shift would have to be about 6 to 13 points to be seen.
- E: the age of a benchmark cannot be told apart from newer models being different, and ceilings lower correlations anyway. Close work: arXiv 2612.14811 (expiry of findings), 2602.15327 (a map fitted on earlier models, tested on later ones).
- Both reviews would rather publish the finished draft first.

**D-097. The next question** `chosen by the owner's preference for A, made narrower; signed by neither review`
*After a benchmark is updated, which few new runs, of which models on which questions, give every old model an honest score on the new version?*
- Why this form: it asks for a method, uses updates we hold, and needs no expensive agents. Earlier results on the parts are mixed: ten rerun models repaired averages on MMLU and failed on LiveBench; single models needed answers of their own (R-046, R-048).
- It follows the question of 26 December, whose main claim was tested and not confirmed. Had T1 to T3 been confirmed, the project would have stayed with that claim.
- First check, not yet approved: updates already opened, whole developers left out, against keeping the old score, dropping changed questions, and random questions for each model. Proposed stop rule: at least 25% fewer new answers for the same error in at least two thirds of the updates, otherwise stop. Exploratory in any case. The rule must be read by both reviews before anything runs.
- The finished draft is held as part of the new work (owner). No paid run is approved.

**A-079. The chosen question put to both reviews again, then a replacement** `done, 30 December 2026; reading and counting only`
The question of D-097 was held against our own earlier work and the closest papers. A replacement on changes of grading code was written, counted and reviewed. The plan of a small addition to the paper was written and reviewed. No model was run, no error of a held-out model was looked at.

**R-136. No new question stands** `reading and counts`
- *D-097 (few new runs after an update):* refused by both reviews. Our own study of 26 December (R-067, R-068) had already tried its mirror image and missed its gate: intervals for single models were too narrow in 9 of 27 cases. The method exists: CollabEval (arXiv 2607.05046) and FAQ (2601.20251). It should have been held against both before it was named.
- *Changed grading or prompt code (do a few models tell whether other developers' old results still count?):* refused by both. The public change log of one large evaluation library (February to November 2026) names 185 changes that break comparability in 116 evaluations. By eye about 14 independent ones change the grading of an ordinary run; 29 without a miss would be needed to say that "safe" is wrong at most one time in ten. The stronger reason is logical: where replies are stored, grading them again is exact; where they are gone, a forecast cannot be checked; a small sample of fresh replies settles the rest.
- *What both reviews sign, with changes:* a converted score with an interval built from the errors of other developers, or a refusal, as a small addition to the finished paper. The interval already stands in `results/error_bars.csv` (column `holds_neighbours`), where it holds almost by construction. New is only the check backward in time: newer models make the interval, older ones of other developers are judged. By page date there are 23 and 22 developers on MMBench, 15 and 16 on HellaSwag; MMLU to MMLU-Pro has too few to decide (11 and 7, 10 and 10).

**D-098. The question of D-097 is withdrawn** `both reviews`
- What would have kept it: a method that is not published, or a passed gate in the study of 26 December.
- There is no next question at the moment. The question of 26 December (plan v5) and the finished draft stand unchanged.
- The addition above has a plan that waits for the owner. All of it would be exploratory, with one sentence in the main text whichever way it comes out.
- Both reviews advise not to hold the finished draft for a part that does not exist, and to have one of its tests run again by a person outside the project.
- New rule before a question is named: read our own log and result columns first, and say who has the problem and cannot solve it by doing the computation again.

**R-137. Part of the check backward in time had been seen before** `correction to R-136`
R-136 calls the check backward in time new. For MMBench a first look exists since 30 December (`notes/results_mmbench.md`, signed misses): the 25 models released up to April 2024 scored on average 1.9 points higher than the line of the later models foretold (90% limits 0.0 to 3.8). Both reviews signed the plan without knowing it. The limits of the plan (80% inside, 16 developers, 5 points) were set before the line was read and stay as they are. For HellaSwag there is no such look, so that half tells more. Also found: by the date of their pages both known broken runs of the chat models are later models, so they would help to make the interval and would not be judged.

**D-099. The small addition goes ahead** `owner, 30 December 2026`
Converted score with an interval, or a refusal, as planned (D-098): data already here, names and dates from public model pages, no paid runs, no downloads. Order: release dates of the base models, rules read by a review and pushed, program, one run, second program, reviews, one appendix page and one sentence. It ends at the rules if fewer than 16 developers can be judged on MMBench or HellaSwag.

**A-080. Release dates of the base models, rules and program for the converted score** `done, 31 December 2026; names, dates and counts only, no error read`
- *Dates.* Base model and release month of the 357 language models were looked up twice, separately, on public model pages and in announcements. The two lists gave the same month for 331. The other 26 were settled at the source, by rules written before any developer was counted by base date. 11 models stay without a base (pages gone, or no base named) and are left out of the split. For MMBench the release month of the vision-language model itself counts (7 of 134 have none). Table: `results/convert_dates.csv`.
- *Cuts.* September 2024 on MMBench (23 later developers, 22 with old models), December 2023 on HellaSwag (30 and 26) and on both MMLU links (11 and 9, 11 and 5). So both deciding links have more than 16 developers with old models, and the work goes on.
- *What counts as a base:* the last pretrained release in the chain, so SOLAR counts from December 2023 and not from its Mistral weights of September 2023. By base date both known broken runs of the chat models are later models: they help to make that interval and are not judged.
- *Program.* `R/convert_score.R` with `R/convert_data.R`; `selftest` compares it with a slow calculation, checks that new answers of old models change nothing, and gives every refusal and every outcome once. The whole run was tried with made-up new answers. That found two faults (a link without a usable cut, missing names on the MMLU links), corrected before any real error was read.
- *Rules.* `notes/rules_convert.md`, read by a review, which was told first what had been seen on MMBench (R-137). It signed with changes, all in: the old models are described as released some months earlier (a median of 4 months before the cut), the name of the link and both shares stand in every sentence, a row with sure dates only, a row without the broken runs at every cut. No old model is refused one by one on either deciding link; this needs old answers only and was known before the freeze.
- *What the numbers can show* (`R/convert_power.R`, made-up errors on the real lists): with nothing wrong, under 80% on at least one link in 7% of cases, and MMBench refused for its width in 22%. The limit of 5 points stays.

**A-081. The converted score was run once, a second program agrees** `done, 31 December 2026, after the push of the rules (d3ed569)`
- *Run.* `Rscript R/convert_score.R links`, once. Tables: `results/convert_links.csv`, `convert_models.csv`, `convert_random.csv`.
- *Second program.* `python/second_convert.py`, written from the page of rules alone. All 29 rows it shares with the first have the same models, developers and shares, half widths differ by less than 0.001 points, and all 473 old models have the same answer (`R/compare_convert.R`, `results/convert_second.csv`).
- *The command for anybody's data* was tried on two answer files made from the MMBench tables: the same 70 intervals.
- *Reviews.* Both read the results and the changed draft twice and signed with changes, all in. The statistics review found what the first text had hidden: the old models lie off the line further than random deals do (R-138). Also from the reviews: the half widths stand beside the shares in the main text, "this does not show that they do in general" as well, and the rule for offering the command and the limits in C.10 are named as what they are, fixed on answers already read. `R/convert_after.R` and `results/convert_after.csv` hold the two things looked at afterwards.
- *Draft.* Sixth version: Appendix C.10 with Table C4, and one sentence in section 7 on the check. To keep nine pages, the sentence on the power of the test with two evaluators moved from section 6 to Appendix C.1, and three sentences of section 6 were shortened. The signed fifth version is kept.

**R-138. Errors of newer models covered models released some months earlier about as often as announced, on two pools inside one run** `exploratory; opened data; row 4 of the outcome table`
- MMBench, common to added questions: 94% inside (89 to 99) at plus or minus 4.8 points, 70 old models of 22 developers. HellaSwag, ActivityNet to WikiHow: 91% (84 to 98) at 3.6 points, 135 models of 26 developers. Announced: 90%. No old model was refused.
- MMLU to MMLU-Pro, the only real change of version, decides nothing (9 and 5 developers with old models). For the chat models the link is refused as too wide (9.2 points).
- Weak points: MMBench is close to its own refusal (limit 5 points; 5.1 with sure dates only), and 25 of its 70 old models had been looked at before. With sure dates only neither link would qualify (HellaSwag then has 14 judged developers, under the minimum of 16). Of the 20 old models of Meta on HellaSwag 14 are inside. The neighbours interval used before does about as well.
- **The old models do lie off the line:** 1.6 points above the forecast on MMBench, 1.0 below it on HellaSwag. A mean error that large came up in only 2 and 11 of 500 random deals of developers (looked at afterwards). By the share inside, the split by time does no worse than random deals (93% and 92% on average); the interval covers the shift because it is wide.
- 80% or more does not show that it holds.
- Page: [`notes/results_convert.md`](notes/results_convert.md).

**D-100. The command is offered, with its limits beside it** `by the outcome table of the rules`
`R/convert_score.R` goes into the README with one line. It is no new method and no finding of its own. Nothing further is planned on it: another run on these links would be exploratory again, and a real test needs a benchmark whose old and new version were both taken by models of at least ten developers on each side of a date, with answers nobody here has read.

### Next

| | Needs |
|---|---|
| Reading again on another benchmark (question 1 of the plan) | New data nobody has scored, hard-to-read models among the development models, a reader that passes its check, new rules |
| Paper draft (D-087) | Sixth version (nine pages, conference template; the fifth with Appendix C.10 and one sentence more) signed by both reviews on 31 December 2026; the owner decides on authors, title, venue and date |
| Test a Mistral 7B model under both prompts (R-036) | A machine with more memory, or a smaller-precision version |
| An outside check of one test (A-068) | A person who has not worked on the project; the owner asks |
| Send the results to collaborators | The owner |
