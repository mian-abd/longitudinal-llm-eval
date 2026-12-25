
## equateIRT direction and standard-error extraction

For `direc(mods, which = c("formA", "formB"), ...)`, the returned
coefficients transform the first form's scale into the second form's scale.

In the Simulation Insurance design, Group B is generated with a positive
ability mean shift. Independent calibration centers Group B back at zero,
which shifts its estimated item difficulties downward. Therefore:

- Form A -> Form B has target B = -mu_shift.
- Form B -> Form A has target B = +mu_shift.

The `eqc` object returned by `direc()` contains `A`, `B`, and `varAB`.
It does not provide a required `se` field. Standard errors are calculated as:

    sqrt(diag(link$varAB))

or extracted from:

    summary(link)$coefficients

## Constant-response items in the simulation grid

In the first 108-replication smoke test, one N=50, mu_shift=1
replication produced an anchor item with only one observed response
category. mirt correctly refused to estimate that item.

The grid now separates the item-parameter seed from the response seed.
For each requested replication:

1. Item difficulties are generated once and remain fixed.
2. Responses are generated using a deterministic response seed.
3. If any item is all-zero or all-one, only the responses are regenerated.
4. The item parameters, sample size, anchor count, and design cell remain fixed.
5. A maximum of 50 attempts is allowed.
6. The number of attempts and whether resampling occurred are saved.

Bias and RMSE are therefore calculated from the requested number of
estimable replications, while the resampling rate remains available as
an additional finite-sample estimability diagnostic.

## Benign MMLU convergence warning

> **Superseded.** This entry reads the warning as harmless. Later the same day
> the pooled fit was found not to have moved from its starting values, so its
> estimates are not usable. See `notes/research_plan.md` section 4.5 and
> `log.md` entry D-010. The text below is kept as a record.

The whole-matrix MMLU Rasch fit emits:

    M-step optimizer converged immediately. Estimates are either at the ML or
    starting values are causing issues and should be adjusted.

This is expected for a near-saturated fit with 14,035 items and only 395
respondents, where the M-step starting values are already at the maximum for
most items. `extract.mirt(fit, "converged")` returns TRUE and the resulting
difficulty estimates are well behaved. The warning is noted rather than chased.

It is a further reason to treat the per-subject MMLU fits as primary: each
subject block is far better conditioned than the pooled matrix.

## Fitted-model cache location and validity

Cached fitted models now live in `results/fits/{name}_rasch.rds`, matching the
naming convention used for every other artifact. Two Week 1 caches were moved
there from the `results/` root:

    results/arc_rasch.rds  -> results/fits/arc_rasch.rds
    results/mmlu_rasch.rds -> results/fits/mmlu_rasch.rds

`R/benchmark_timings.R` was updated to write to the new location. Week 1 log
files under `notes/` still record the old paths; they are historical records of
runs that happened and were deliberately left unedited.

Cache reuse is keyed, not merely existence-based. A saved fit is valid only for
the exact matrix and specification that produced it, so each cache carries a
sidecar metadata record (row and column counts, checksum of the retained item
names, checksum of the input matrix, R and mirt versions, item type, standard
error setting, creating script). A cache is loaded only when every field
matches current conditions; otherwise the model is refit and both files are
rewritten.

## Extreme-score models are retained, not removed

Constant items are removed before fitting because they are not estimable.
Models scoring 0 or 100 percent are a different case and are RETAINED.

Under marginal maximum likelihood the person distribution is integrated out;
individual abilities are not free parameters, and an extreme response pattern
still contributes information to item calibration. Removing the strongest and
weakest models would truncate the ability distribution and shift estimated item
difficulties toward the middle.

Policy: detect, report to CSV, retain. If any are present, additionally run a
retained-versus-removed sensitivity analysis and report the difference rather
than silently choosing one. See `notes/research_plan.md` section 4.1.

## itemfit person-estimation method: EAP fails, MAP adopted

`itemfit()` needs an ability estimate per model to form residuals. mirt's
default is EAP. On HellaSwag (8,692 retained items) EAP returns NaN for every
item:

    Unable to compute normalization constant for EAP estimates;
    consider using MAP estimates instead. Returning NaNs

The cause is numerical underflow, not a modelling problem. A model's
likelihood is a product of 8,692 response probabilities, which is far below
the smallest representable double, so the normalising integral evaluates to
zero. The shorter matrices are unaffected: the largest MMLU subject is 1,534
items and computes normally.

This failure is dangerous because it is quiet. The returned object keeps its
expected column names and row count, and the all-NaN values silently satisfy
the band comparisons, so HellaSwag initially reported a 100 percent flag rate
that looked superficially like a finding. `R/fit_rq1.R` now asserts that the
returned statistics are finite and non-constant, and stops otherwise.

Four methods were compared on all six matrices:

| Method | HellaSwag | Median infit (ARC) | Time at 8,692 items |
|---|---|---|---|
| EAP | all NaN | not computable | 2.7s |
| MAP | finite | 0.982 | 35.1s |
| WLE | finite | 0.980 | 466.0s |
| ML  | finite | 0.980 | 36.9s |

MAP, WLE, and ML agree to three decimal places on median mean-squares
everywhere. WLE is roughly thirteen times slower than MAP at HellaSwag's size,
which is prohibitive inside the null-calibration bootstrap. MAP is adopted for
all benchmarks, and the identical method is used for observed data and for the
null so that any estimator-specific behaviour cancels between them.

MAP's prior also keeps estimates finite for extreme response patterns by
construction, which matters here because extreme-score models are deliberately
retained. Two of 395 ARC person estimates reported convergence warnings under
MAP; these are recorded rather than resolved by dropping the models.

## Conventional fit bands are miscalibrated for this data

Generating data from each fitted Rasch model, where misfit is zero by
construction, and running the identical pipeline still flags 26.8 percent of
ARC items and 21.5 percent of TruthfulQA items under the strict band. Almost
all of that comes from outfit (26.2 and 21.0 percent); infit alone contributes
3.3 and 2.4 percent.

Outfit weights every residual equally, so its sampling variance grows as items
move off target, and these benchmarks are extremely off target: fitted ARC
difficulties span roughly ±15 logits. The 0.8 to 1.2 band assumes the targeting
typical of educational testing and does not transfer.

Raw band rates are therefore reported for comparability but are not the
headline. The primary quantity is the null-calibrated rate from
`R/rq1_null_calibration.R`. See `notes/research_plan.md` sections 3.1 to 3.3.

## Q3 = 1.0 pairs are a saturation artifact, not duplicate content

Yen's Q3 reaches exactly 1.000 in ARC, Winogrande, and TruthfulQA, meaning
some item pairs have perfectly correlated residuals. Checking response
patterns directly shows large groups of items with byte-identical response
vectors across all 395 models: 2,681 items in HellaSwag (30.8 percent), 57 in
ARC, 44 in Winogrande, 12 in TruthfulQA, and none in GSM8K.

The obvious reading is duplicated questions. That reading is wrong, and the
check that rules it out is the item difficulty of the duplicated items:

| Benchmark | Duplicated items | With p in [0.05, 0.95] | Largest group |
|---|---|---|---|
| HellaSwag | 2,681 | 0 (0.0%) | 545 items, all at p = 0.9949 |
| ARC | 57 | 0 (0.0%) | 14 items, all at p = 0.9975 |
| Winogrande | 44 | 0 (0.0%) | 7 items, all at p = 0.9975 |

Not one duplicated item in any benchmark sits at a non-extreme difficulty.
HellaSwag's largest group consists of 545 items that exactly two of the 395
models answer incorrectly, and it is the same two models every time. Once an
item is easy enough that only the weakest one or two models fail it, every
such item necessarily carries the same response pattern, because the same
models are the weakest ones throughout.

So this is the saturation result again rather than a separate finding about
question duplication, and it must not be written up as evidence of repeated
content. It does show how far saturation propagates: a third of HellaSwag
carries no information that another HellaSwag item does not already carry.

It also explains the perfect Q3 values, and is a further argument for
reporting the centred statistic Q3* rather than raw Q3 against a fixed
cutoff: the extreme upper tail here is generated by item targeting, not by
local dependence between distinct questions.

## Fantastic Bugs: join keys and two caveats

Item identity across our fit statistics, their metric outputs, and the curated
expert set uses a persistent identifier minted at preparation time from the
item's position in the original unfiltered matrix (`gsm_00000`, `gsm_00001`,
and so on). Position after filtering is not stable, because constant items are
dropped before fitting, and question text is not unique.

**Caveat 1: the curated text join needed an encoding repair.** The curated
parquet files store question text as UTF-8 bytes decoded through the MacRoman
code page, so a degree sign appears as `¬∞` and a right single quote as
`‚Äô`. Joining on the stored text matches 373 of 404 curated items and loses
28 of MedQA's 49. Re-encoding as MacRoman and decoding as UTF-8 restores the
text and the join reaches 404 of 404. The repair is applied in
`python/prep_fantastic_bugs.py` and the coverage is asserted there.

**Caveat 2: question text is not unique, so curated membership can be
one-to-many.** OpenBookQA has 498 distinct texts across 500 items, MMLU-math
265 across 271. Because the curated set identifies items only by text, a
curated question whose text is duplicated flags every matching item: MMLU-math
has 8 curated questions but 9 items marked as curated. This affects the
curated-overlap analysis only, and it is a further reason that analysis cannot
support precision or recall. The independent expert labels used for the
ground-truth analysis are attached per column and are unaffected.

**Independent labels are effectively GSM8K only.** `platinum_label` is present
for two datasets: GSM8K with 88 problematic items of 997, and MMLU-math with 3
of 271. Three positives cannot support precision or recall estimates, so
MMLU-math is reported descriptively and the ground-truth analysis rests on
GSM8K.

**Three matrices have missing responses.** BoolQ is 1.24 percent missing,
LegalBench 0.53 percent, WikiFact 0.14 percent. Missingness is preserved as NA
rather than coerced to an integer, which would have written arbitrary values.
Rasch estimation handles missing responses natively.
