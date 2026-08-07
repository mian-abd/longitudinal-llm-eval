
## Rasch timing: ARC

- Date: 2026-08-06 10:39:38 PDT
- Matrix used: 395 models × 1093 nonconstant items
- Constant items removed: 79
- Standard errors requested: FALSE
- Converged: TRUE
- Elapsed time: 6.434 seconds
- Saved model: `results/arc_rasch.rds`
- Saved model size: 19.87 MB

## Rasch timing: MMLU

- Date: 2026-08-06 10:40:36 PDT
- Matrix used: 395 models × 14035 nonconstant items
- Constant items removed: 7
- Standard errors requested: FALSE
- Converged: TRUE
- Elapsed time: 13.984 seconds
- Saved model: `results/mmlu_rasch.rds`
- Saved model size: 165.37 MB

---

**Path note (2026-08-06).** Both cached models above were subsequently moved
from `results/` to `results/fits/` to match the repository naming convention,
and `R/benchmark_timings.R` now writes there directly. The paths recorded in
the timing entries above are the paths used at the time of the runs and are
left unedited as historical record.
