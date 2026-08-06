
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
