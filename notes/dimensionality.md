# Dimensionality verdicts

> The fit audit assumes a dominant single trait within each fitted matrix. If
> that assumption fails, an item flagged as inconsistent with the Rasch model
> may simply be measuring something the model was never given room to
> represent. This note records the evidence and states a verdict per
> benchmark.
>
> Produced by `R/rq1_dimensionality.R` over all 70 fitted matrices (four
> single-matrix benchmarks, nine HellaSwag blocks, 57 MMLU subjects).

---

## 1. Why M2 is not reported

M2 is the usual limited-information global fit statistic, and it is not used
here. At these item counts the underlying contingency table is astronomically
sparse, the statistic is not computable in reasonable time or memory, and with
395 respondents against thousands of items its reference distribution would
not be trustworthy even if it could be computed.

This is a deliberate omission rather than an oversight. The three diagnostics
below address the same question more directly at this scale, and the item
counts that defeat M2 are the same ones that defeat the estimator itself
(`notes/research_plan.md` §4.5).

---

## 2. Evidence

### Tetrachoric eigenstructure

Computed on seeded item subsamples of at most 300 items, because a tetrachoric
correlation matrix over more than a few hundred items with only 395
respondents is poorly conditioned and frequently not positive definite.
Matrices at or below the subsample size admit only one possible subsample and
are analysed once; their stability is recorded as not assessable rather than
as perfect.

| Benchmark | Matrices | Eigenvalue ratio (1st/2nd) | Variance on 1st component |
|---|---|---|---|
| GSM8K | 1 | **13.33** | **45.2%** |
| HellaSwag | 9 | 5.18 | 42.3% |
| MMLU | 57 | 3.09 | 24.8% |
| Winogrande | 1 | 2.35 | 14.3% |
| ARC | 1 | 2.24 | 19.6% |
| TruthfulQA | 1 | **1.68** | **16.9%** |

### Yen's Q3

Reported as a distribution rather than against a fixed cutoff. Because the
trait is estimated from the same items, Q3 carries a nonzero baseline that
depends on test length, so the centred statistic Q3* = Q3 − mean(Q3) is the
comparable quantity.

| Benchmark | Mean Q3 | SD | % pairs with Q3* > 0.2 | Max Q3 |
|---|---|---|---|---|
| HellaSwag | 0.0117 | 0.212 | **8.76%** | 1.000 |
| MMLU | −0.0009 | 0.140 | 7.95% | 1.000 |
| Winogrande | 0.0008 | 0.124 | 4.90% | 1.000 |
| TruthfulQA | −0.0001 | 0.107 | 3.85% | 1.000 |
| ARC | −0.0003 | 0.107 | 3.69% | 1.000 |
| GSM8K | −0.0003 | 0.090 | **2.07%** | **0.679** |

The maximum of exactly 1.000 in four benchmarks is a saturation artifact, not
evidence of duplicated questions: the item pairs involved are all at extreme
difficulty, where the same one or two weakest models fail every item and
identical response patterns follow necessarily. See `notes/decisions.md`.
GSM8K is the only benchmark with no perfectly correlated pair.

### Parallel analysis

Suggested component counts are large everywhere (median 14 for GSM8K, 30 to 38
for the weaker benchmarks) and unstable across subsamples in every case where
stability could be assessed. With 300 items and 395 respondents the ratio of
variables to observations is high enough that parallel analysis is not
reliable in absolute terms; the instability is reported rather than averaged
away, and the counts are used only as ordinal evidence.

---

## 3. Verdicts

Framed as adequacy for a fit audit, not as proof of strict unidimensionality.

**GSM8K — adequate.** A clearly dominant first factor (eigenvalue ratio 13.3,
45% of variance), the lowest local dependence of any benchmark, no perfectly
correlated item pairs, and almost no saturation. The Rasch fit statistics here
can be read as being about the items. This is also the benchmark with the
lowest combined misfit rate, and the two facts are consistent.

**HellaSwag — adequate within blocks, with a caveat.** The eigenvalue ratio of
5.18 and 42% first-component variance are respectable, but this benchmark has
the highest local dependence (8.76% of pairs) and 54% of its items carry
near-zero discrimination. The dominant factor is real, but much of what the
model is fitting is the distinction between saturated and non-saturated items
rather than a graded ability continuum. Fit statistics here should be
interpreted alongside the saturation figures, never alone.

**MMLU — heterogeneous by construction, adequate per subject at best.** The
per-subject average eigenvalue ratio of 3.09 conceals enormous variation:
subjects where models perform near chance have almost no detectable ability
variance at all, and their fit statistics are degenerate rather than good.
The per-subject design is necessary, and it is also the only computable one.

**ARC — weak.** Eigenvalue ratio 2.24 and only 19.6% of variance on the first
component. A single dominant trait is a rough approximation. Fit flags here
carry real risk of reflecting multidimensionality rather than item behaviour,
and this should be stated wherever ARC misfit rates are quoted.

**Winogrande — weak.** Eigenvalue ratio 2.35, 14.3% first-component variance,
the lowest estimated ability variance of any benchmark (0.18). It is also the
benchmark whose raw and calibrated rates disagree most sharply, which is what
a weak trait plus a narrow ability distribution produces.

**TruthfulQA — weakest.** Eigenvalue ratio 1.68 and 16.9% first-component
variance. The first factor is barely distinguishable from the second. Rasch
fit statistics for TruthfulQA should be treated as descriptive only, and any
use of TruthfulQA items as equating anchors would need dimensionality evidence
this analysis does not provide.

---

## 4. Consequence for the project

Dimensionality tracks the combined misfit rate in the expected direction:
GSM8K is the most unidimensional and the least misfitting, TruthfulQA and ARC
are among the weakest on both. That coherence is reassuring for the
diagnostics, and it is also a warning: part of what the fit audit is detecting
is departure from unidimensionality rather than item defect.

This does not undermine Stage 1. Its purpose is to identify items whose
behaviour is consistent enough to anchor a linking, and an item that misfits
because the benchmark is multidimensional is genuinely a poor anchor,
regardless of whether the question itself is well written. It does constrain
the *language*: the audit identifies unsuitable anchors, not bad questions.
