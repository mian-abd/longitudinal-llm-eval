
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
