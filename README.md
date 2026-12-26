# Toward Longitudinal Comparability in LLM Evaluation

Linking benchmark variants with validated anchor items.

When a benchmark ships a "v2," scores on v1 and v2 are not on the same scale,
yet they are routinely compared as if they were. This project applies the test
equating machinery developed for educational measurement to that problem: it
(1) audits benchmark items with Rasch fit statistics to identify which shared
items are trustworthy enough to serve as anchors, and (2) uses those anchors to
estimate a scale transformation placing two benchmark versions on a common
latent ability scale.

> **Current status (2026-12-25).** The project now asks whether questions that were
> *changed* in a benchmark revision can still link the two versions. Start with
> [`context.md`](context.md), then [`notes/research_plan_v2.md`](notes/research_plan_v2.md)
> and [`log.md`](log.md). Results for MMLU to MMLU-Pro and GSM8K to GSM-Symbolic are in
> [`notes/results_v2.md`](notes/results_v2.md). The rest of this page describes the August 2026 work.
> Its simulation results were corrected on 2026-12-25 (`log.md`, X-004).

The pipeline has two stages:

1. **Fit audit.** Fit a Rasch (1PL) model per benchmark and compute infit and
   outfit mean-square statistics per item. Items whose response patterns are
   inconsistent with the model are unfit to serve as anchors.
2. **Equating.** Using fit-passing shared items, estimate the transformation
   `theta* = A·theta + B` by the Stocking–Lord and Haebara characteristic-curve
   methods.

Analysis conventions, definitions, and pre-registered decision criteria are in
[`notes/research_plan.md`](notes/research_plan.md). Exact versions and
checksums of every external input are in
[`notes/data_provenance.md`](notes/data_provenance.md).

---

## Repository layout

```
longitudinal-llm-eval/
├── R/                       Psychometric analysis (mirt, equateIRT)
│   ├── verify_equateirt.R      toolchain check against the equateIRT tutorial
│   ├── benchmark_timings.R     time a Rasch fit on one real benchmark
│   ├── sim_insurance.R         single-cell known-truth pipeline validation
│   ├── sim_grid.R              anchors × models × shift grid (3 run modes)
│   └── threshold_interpretation.R  threshold grid vs the sqrt(2/N) limit
├── python/                  Data preparation only (no psychometrics)
│   ├── prep_tinybenchmarks.py  lb.pickle -> six per-benchmark response CSVs
│   └── environment.yml         conda environment `psy`
├── csv/                     Response matrices (gitignored, regenerable)
├── data/                    Raw external downloads (gitignored)
├── results/                 Tables and summaries; small files committed
│   └── fits/                Cached fitted models (gitignored, regenerable)
├── figures/                 Figures; committed selectively
├── notes/                   Decisions, provenance, run logs, interpretations
├── renv.lock                R package pins
└── README.md
```

All psychometric modelling is done in R with `mirt` and `equateIRT`. Python is
used only for extracting and reshaping data. This split is deliberate: the
Python IRT libraries do not compute infit/outfit or characteristic-curve
equating.

---

## Setup

### R

R 4.5.1 for Apple Silicon. Either run the signed installer from
<https://cran.r-project.org/bin/macosx/big-sur-arm64/base/R-4.5.1-arm64.pkg>,
or use [rig](https://github.com/r-lib/rig) so
that the genuine CRAN `R.framework` arm64 build is used and CRAN binary
packages remain ABI-compatible:

```bash
brew install --cask rig
rig add release
rig default 4.5.1
R --version   # expect: aarch64-apple-darwin
```

Fortran is required for any source-build fallback. Install the official
`gfortran-14.2-universal.pkg` from
<https://cran.r-project.org/bin/macosx/tools/> (it installs to `/opt/gfortran`).
Homebrew's `gcc`/`gfortran` is ABI-incompatible with CRAN R and produces
`library not found for -lgfortran` errors.

Restore the exact package versions:

```bash
Rscript -e 'renv::restore()'
```

### Python

```bash
brew install --cask miniforge
conda env create -f python/environment.yml
conda activate psy
python -c "import platform; print(platform.machine())"   # expect: arm64
```

---

## Acquiring the data

### tinyBenchmarks (RQ1)

395 models × 28,659 items across six benchmarks. Roughly 86 MB.

```bash
git clone https://github.com/felipemaiapolo/tinyBenchmarks.git data/tinyBenchmarks
conda activate psy
python python/prep_tinybenchmarks.py
```

This writes six response matrices to `csv/` and validates every shape against
its expected value, failing loudly on any mismatch. Expected output:

| Benchmark | Shape (models × items) |
|---|---|
| arc | 395 × 1172 |
| hellaswag | 395 × 10042 |
| winogrande | 395 × 1267 |
| gsm8k | 395 × 1319 |
| truthfulqa | 395 × 817 |
| mmlu | 395 × 14042 |

TruthfulQA correctness is not natively binary and is thresholded at ≥ 0.5; the
script verifies that all other benchmarks are already 0/1 so the same threshold
is a no-op for them.

### Fantastic Bugs (RQ2)

**Do not use a bare `snapshot_download`.** The dataset includes a ~40 GB
`raw/long.pkl` that is only needed for their LLM-judge pipeline. Acquisition
must restrict to `data/*.parquet`, `raw/*_results*.pkl`, and
`raw/model_info.csv` (~385 MB). See `notes/data_provenance.md` for the pinned
revisions.

---

## Running the analyses

Scripts are ordered by dependency. Every script writes its outputs to disk and
prints a `PASS:` line on success; nothing exists only in the console.

```bash
# 0. Verify the toolchain reproduces a known equating result.
#    Must return A = 1.21061, B = -0.14242.
Rscript R/verify_equateirt.R

# 1. Validate the full two-stage pipeline against known ground truth.
Rscript R/sim_insurance.R

# 2. Simulation grid. Always run the smoke mode first.
Rscript R/sim_grid.R smoke        # 108 replications, seconds
Rscript R/sim_grid.R full         # 7,200 replications, ~3 min at 8 workers
Rscript R/sim_grid.R threshold    # 3,200 replications at 600-1600 models
Rscript R/threshold_interpretation.R

# 3. Time a Rasch fit on a real benchmark and cache the model.
Rscript R/benchmark_timings.R arc
```

Long runs should be wrapped so that the machine stays awake and the full
console output is captured:

```bash
set -o pipefail
caffeinate -i Rscript R/sim_grid.R full 2>&1 | tee notes/sim_grid_full.log
```

---

## Reproducibility

- **Package versions** are pinned in `renv.lock`; run `renv::snapshot()` after
  any installation and commit the lockfile.
- **Input versions** are pinned by commit SHA, dataset revision, and file
  checksum in `notes/data_provenance.md`. Package pins alone are insufficient,
  because upstream datasets change.
- **Seeds** are set in every stochastic script. Parallel loops use
  `future.seed = TRUE`. In simulations, item-parameter seeds are separated from
  response seeds so that response data can be regenerated without disturbing
  the item design.
- **Cached fits** carry sidecar metadata (matrix dimensions, checksums of the
  input and retained item names, package versions, estimation settings). A
  cache is reused only when every field matches; otherwise the model is refit.
  File existence alone is never treated as evidence of validity.
- **Large artifacts are not committed.** Response matrices, fitted models, and
  raw downloads are regenerable from the pinned inputs and the scripts above.
  Summary tables and figures are committed.

---

## Verified checkpoints

| Check | Expected | Observed |
|---|---|---|
| equateIRT tutorial, mean-mean test1→test2 | A = 1.21061, B = −0.14242 | A = 1.210612, B = −0.1424233 |
| Simulated single-cell recovery (shift 0.5) | B ≈ −0.5 within 2 SE | Stocking–Lord B = −0.538 (SE 0.082) |
| Stocking–Lord vs Haebara agreement | close | Δ = 0.0004 logits |
| Simulation grid | no failed replications | 7,200 replications, 0 failures |
| tinyBenchmarks extraction | 28,659 items total | all six shapes matched |

**Precision finding.** RMSE of the equating constant B tracks `sqrt(2/N)`, the
sampling limit for the difference between two independently drawn ability
distributions, plus a penalty that shrinks with more anchors: about 45, 29, 17
and 7 percent at 5, 10, 20 and 40 anchors. Against the gap between the specific
models being compared, error has no such floor and keeps falling as anchors are
added. This corrects an earlier statement that more than 20 anchors buys nothing.
See `notes/threshold_interpretation.md` and `results/anchor_count_targets.csv`.

---

## Licensing of inputs

| Source | License | Note |
|---|---|---|
| tinyBenchmarks | MIT | |
| Fantastic Bugs | MIT | |
| EvalPlus | Apache-2.0 (HumanEval+ data MIT) | |
| MMLU-Redux 2.0 | CC BY 4.0 | |
| metabench | **CC BY-NC-SA 4.0** | Non-commercial, share-alike; fine for academic use, restricted for redistribution |
