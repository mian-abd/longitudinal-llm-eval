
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
