# Research Plan — Analysis Conventions and Pre-Registered Criteria

> This document records the scientific decisions governing the analyses in this
> repository: what each research question means, how quantities are defined,
> what language is permitted when reporting them, and which thresholds were
> fixed **before** the corresponding results were inspected.
>
> It exists so that the reproducibility of the science does not depend on
> context that lives outside the repository. Decisions recorded here are
> binding on the analysis scripts. When a decision is revised, the revision is
> appended with its date and reason rather than overwriting the original.

Last updated: 2026-08-06 (start of Week 2).

---

## 1. Thesis and research questions

**Thesis.** Psychometrically validated anchor items — those surviving a Rasch
infit/outfit item-fit audit — can support characteristic-curve equating
(Stocking–Lord, Haebara) that places successive versions of an LLM benchmark on
a common latent ability scale. Equated latent rankings differ from raw-score
rankings in ways that matter for tracking model progress.

**Two-stage pipeline.**

1. *Fit audit.* Fit a Rasch (1PL) model per benchmark; compute infit and outfit
   mean-square statistics per item; identify items whose response patterns are
   inconsistent with the model.
2. *Equating.* Using fit-passing shared items as anchors, estimate the scale
   transformation `theta* = A·theta + B` (equivalently `b* = A·b + B`,
   `a* = a/A`) via Stocking–Lord and Haebara.

**RQ1.** What proportion of items in major LLM benchmarks fall outside
productive Rasch fit ranges?

**RQ2.** How much do infit/outfit-flagged items overlap with items flagged by
correlation-based anomaly detection (Fantastic Bugs), and how do both compare
against independent expert labels?

**RQ3.** For benchmark pairs with genuine continuity, does equating with
fit-passing anchors change model rankings relative to raw scores?

---

## 2. Reporting language (binding)

Rasch item fit measures **consistency between an item's observed response
pattern and the Rasch measurement model**. It does not measure question
quality. An item may be inconsistent with the model because of
multidimensionality, local dependence, unusual discrimination, dependence
structure in the model pool, an extreme score distribution, or a genuine
content or annotation defect. Only the last is "a bad question."

Therefore, throughout results, figures, notes, and paper text:

- **Permitted:** "X% of items are inconsistent with the Rasch model under the
  strict band"; "flagged by the fit audit"; "outside the productive range."
- **Not permitted without external evidence:** "X% of questions are bad";
  "X% are broken/defective/mislabeled."

Claims about item *quality* require external evidence — expert labels, answer
key review, or corroboration from an independent detector. RQ2 is the step that
can license stronger language, and only for the items it covers.

---

## 3. Fit bands and per-format primacy

Two mean-square bands are computed and **both are always reported**:

| Band | Range | Flag rule | Source |
|---|---|---|---|
| Broad ("productive") | 0.5–1.5 | `infit<=0.5 \| infit>=1.5 \| outfit<=0.5 \| outfit>=1.5` | Linacre, conventional |
| Strict (MCQ) | 0.8–1.2 | `infit<0.8 \| infit>1.2 \| outfit<0.8 \| outfit>1.2` | Wright & Linacre 1994 |

Wright & Linacre's stricter guidance is explicitly motivated by
well-controlled, constrained response formats such as multiple choice. It is
not a universal standard across response formats.

**Primary band by benchmark format:**

| Benchmark | Format | Primary band | Secondary |
|---|---|---|---|
| ARC | multiple choice | strict 0.8–1.2 | broad |
| HellaSwag | multiple choice | strict 0.8–1.2 | broad |
| Winogrande | binary choice | strict 0.8–1.2 | broad |
| TruthfulQA (mc) | multiple choice | strict 0.8–1.2 | broad |
| MMLU | multiple choice | strict 0.8–1.2 | broad |
| GSM8K | free-response numeric | **broad 0.5–1.5** | strict |

The primary band is what headline statements and abstract-level claims use for
that benchmark. The secondary band is reported alongside it as a sensitivity.

**Directional reporting.** Mean-square above the band ceiling indicates
underfit: the item is noisier than the model predicts. Mean-square below the
band floor indicates overfit: the item is more predictable than the model
expects (often redundancy or local dependence). These are different phenomena
with different implications for anchor selection and are reported separately,
never pooled into a single "misfit" count without also giving the split.

### 3.1 Raw band rates are not interpretable on their own

*Added 2026-08-06, after measurement rather than in anticipation.*

The conventional bands were calibrated for educational tests whose items are
reasonably targeted to the people taking them. LLM benchmark data violate that
premise badly: a pool of 395 models spans a very wide ability range, and a
large share of items are answered correctly by nearly every model or nearly
none. Fitted item difficulties for ARC span roughly ±15 logits. The outfit
mean-square weights every residual equally, so its sampling variance grows
without bound as items move off target; the infit mean-square weights by
information and does not.

This was quantified directly, by generating data **from each fitted Rasch
model** — where misfit is zero by construction — and running the identical
pipeline:

| Reference rate under a correctly specified model | ARC | TruthfulQA |
|---|---|---|
| Strict band, infit **or** outfit | 26.8% | 21.5% |
| Strict band, outfit only | 26.2% | 21.0% |
| Strict band, infit only | 3.3% | 2.4% |
| Broad band, infit or outfit | 6.4% | 5.1% |

A raw strict-band rate of 67% therefore cannot be read as "67% of items
misfit." Roughly a quarter of that is the false-positive rate of the procedure
itself. Infit is close to nominal; outfit is not.

**Binding consequence.** Every reported misfit rate is accompanied by the
reference rate obtained from data generated from the fitted model, and the
primary quantity is the **null-calibrated rate**: the proportion of items whose
observed statistic falls outside its own null 95% interval, estimated per item
by parametric bootstrap. Raw band rates are still reported, for comparability
with published work, but never as the headline. Under the null the calibrated
rate is 5% by construction, so any excess is interpretable as misfit.

**Stated limitation.** The generating parameters are estimated from the
observed data, so if the model is misspecified the reference distribution is
contaminated by the same misspecification. This is the standard limitation of
a parametric bootstrap goodness-of-fit check; it makes the test conservative,
and it is reported rather than omitted.

### 3.2 Person-estimation method

Item fit requires an ability estimate per model. mirt's default (EAP) **cannot
be computed** on the longest benchmarks: with 8,692 HellaSwag items the
person likelihood is a product of 8,692 probabilities, which underflows to
zero, so the normalising integral is zero and every statistic returns NaN.
Note that this failure is silent in the sense that the output retains its
expected column names, so a check for column presence does not catch it; the
analysis scripts therefore assert that the returned statistics are finite and
non-constant.

MAP, WLE, and ML were compared on all six matrices. All three stay finite
everywhere and agree to three decimal places on median mean-squares. WLE is
about thirteen times slower than MAP at HellaSwag's size, which is prohibitive
inside a bootstrap. **MAP is used throughout**, and the same method is used for
the observed data and the null, so any estimator-specific behaviour cancels
between them.

### 3.3 Item saturation is reported as a result

A large fraction of items in these benchmarks carry almost no measurement
information for the current model pool — they are answered correctly (or
incorrectly) by essentially every model. This is reported as a finding in its
own right, not merely as a caveat, because it bears directly on whether a
benchmark can still discriminate among current models:

| Benchmark | Items with near-zero discrimination |
|---|---|
| HellaSwag | 5,425 of 10,042 (54.0%) |
| ARC | 311 of 1,172 (26.5%) |
| Winogrande | 326 of 1,267 (25.7%) |
| TruthfulQA | 181 of 817 (22.2%) |
| GSM8K | 59 of 1,319 (4.5%) |

"Near-zero discrimination" means constant (removed before fitting) or answered
correctly by more than 98% or fewer than 2% of models.

**Policy.** Perfectly constant items must be removed because they are not
estimable. Near-extreme items are **retained** in the primary analysis, so
that reported rates describe the benchmark as it actually exists rather than a
filtered version of it. A sensitivity analysis with them removed is reported
alongside.

---

## 4. Estimation policies

### 4.1 Constant items are removed; extreme-score models are retained

**Constant items** (columns answered identically by every model) carry no
item-response variation and are not estimable. They are removed before fitting
and every removal is logged to a CSV.

**Extreme-score models** (rows scoring 0 or 100 percent) are a different
matter. Under marginal maximum likelihood the person distribution is integrated
out; individual abilities are not free parameters, and an extreme response
pattern still contributes information to item calibration. Removing the
strongest and weakest models would truncate the ability distribution and shift
the estimated item-difficulty distribution toward the middle.

**Policy:** detect extreme-score models, report them, and **retain** them. If
any are present, run a retained-versus-removed sensitivity analysis and report
the difference in flag rates and difficulty distributions rather than silently
choosing one. This matters most for small per-subject MMLU matrices, where a
capable model may legitimately score 100 percent on an easy 100-item subject.

### 4.2 MMLU is fit per subject

A single unidimensional Rasch fit across all 57 MMLU subjects assumes one
latent trait spans abstract algebra through world religions. That assumption is
not defensible, so the **primary** MMLU analysis is 57 per-subject fits.

The intended sensitivity analysis — fit the pooled matrix anyway and report
what the indefensible assumption produces — **cannot be run**. See §4.5.

### 4.5 There is an upper limit on estimable test length, and it fails silently

*Added 2026-08-06, discovered during execution.*

Marginal maximum likelihood integrates over the person distribution, and each
person's contribution to the likelihood is a product of one probability per
item. Past a few thousand items that product underflows to zero in double
precision. The likelihood becomes uncomputable, the M-step cannot determine a
direction, and estimation halts after a single iteration with every parameter
still at its starting value.

**The failure is silent.** mirt reports `converged = TRUE`, and the returned
object has the correct dimensions and plausible-looking item parameters. The
diagnostic is to start from two different variances: a model that genuinely
converged reaches the same solution from both, while one that never moved
returns whatever it was given.

Observed on this data:

| Matrix | Items | Outcome |
|---|---|---|
| MMLU subjects (largest: professional law) | ≤ 1,532 | estimates normally |
| ARC, GSM8K, Winogrande, TruthfulQA | 745–1,306 | estimates normally |
| HellaSwag block (test) | ≤ 4,000 | estimates normally |
| HellaSwag | 8,692 | **not estimable** |
| MMLU pooled | 14,035 | **not estimable** |

This is a property of the problem, not of one implementation: TAM fails on the
same matrices with a variance-estimation error (including under its own
suggested remedy), and mirt's MHRM estimator exhausts 24 GB of memory.

**Consequences.**

1. Every fitted model is checked for an iteration count above one, and the
   analysis stops rather than proceeding on starting values.
2. Matrices above 2,000 items are calibrated in random blocks of about 1,000
   items (§4.6).
3. The pooled MMLU sensitivity is reported as "not estimable" rather than as a
   number. This is a stronger argument for the per-subject design than a
   numerical comparison would have been: pooling is not merely less defensible
   substantively, it is not computable.
4. The result is worth reporting on its own account. Published work fitting
   unidimensional IRT models to whole benchmarks of this length is exposed to
   the same silent failure, and a convergence flag does not detect it.

### 4.6 Blocked calibration for over-long matrices

Matrices above the threshold are split into random blocks of about 1,000 items
and calibrated separately. Assignment is random rather than positional so no
block inherits a systematic difficulty ordering from the source file, and it is
seeded so the partition is reproducible.

The same 395 models answer every block, so blocks share a person population by
construction; only the latent scale is re-identified per block, and item fit
statistics are computed from standardised residuals within a calibration.

Validated two ways:

| Check | Result |
|---|---|
| ARC, whole-matrix vs blocked (where both are possible) | 92.9% identical strict flag decisions; aggregate rate 66.2% vs 67.2% |
| HellaSwag, two independent random block assignments | 94.5% identical decisions; aggregate rate 82.3% vs 83.8% |

Aggregate rates — the quantity Table 1 reports — are stable to about one
percentage point. Per-item agreement is 93–95%. Both validations are reported
alongside the HellaSwag result rather than assumed.

**Null calibration uses the same partition**, so observed and reference
statistics come from identical procedures.

### 4.3 MMLU aggregation is reported both ways

Subjects vary from 100 items (abstract algebra) to 1,534 items (professional
law). A single "MMLU misfit rate" is therefore ambiguous, and the two natural
choices can differ substantially:

- **Item-weighted (micro):** pool all items; every item counts equally. Large
  subjects dominate.
- **Subject-weighted (macro):** compute each subject's rate, then average over
  the 57 subjects. Every subject counts equally.

Both are reported, plus the whole-fit sensitivity. Any headline MMLU number
states which weighting it uses.

### 4.4 Model caches are keyed, not merely present

A saved fit is only valid for the exact data and specification that produced
it. Every cached fit carries a sidecar metadata record (row and column counts,
checksum of retained item names, checksum of the input matrix, package and R
versions, item type, standard-error setting, creating script). A cache is
reused only when every field matches current conditions; otherwise the model is
refit. File existence alone is never treated as evidence of validity.

---

## 5. Uncertainty and model dependence

### 5.1 Proportions carry interval estimates

Every misfit percentage reported in the main table is accompanied by a 95
percent interval from a **model-level bootstrap**: resample models with
replacement, refit, recompute item fit, recompute the percentage. B = 200
resamples.

### 5.2 The 395 models are not 395 independent examinees

Open LLM Leaderboard entries include base models, instruction-tuned variants,
chat variants, quantizations, merges, and size variants of shared underlying
architectures. Their response patterns are correlated, so the effective sample
size is smaller than the nominal count. This directly weakens any precision
claim derived from `sqrt(2/N)`, which assumes independent sampling.

Three analyses address this:

1. **Naive bootstrap** — resample models independently (assumes independence;
   reported as the optimistic bound).
2. **Cluster bootstrap** — resample model *families* with replacement,
   preserving within-family correlation.
3. **Deduplicated sensitivity** — retain one representative per family and
   refit; report the change in flag rates.

Family assignment is by parsing base-architecture tokens from model names, not
by hosting organization: quantization and merge accounts host variants of many
unrelated base models, and variants of a single base model are spread across
many accounts. The assignment rule for each model is recorded alongside it so
the mapping is auditable and correctable.

---

## 6. RQ2: three separate analyses, never conflated

Comparing our fit audit against Fantastic Bugs involves three different
comparison targets with three different epistemic statuses. They are computed
and reported separately, and none of them is described as "expert validation"
in general terms.

### Analysis A — Method agreement (no truth claim)

Our Rasch fit flags versus their statistical anomaly flags (tetrachoric,
scalability, item-total; majority vote with OR-vote sensitivity).

Metrics: Jaccard, Cohen's kappa, Spearman correlation between rankings, and
overlap at K.

**Interpretation limit:** this measures whether two statistical detectors agree.
Agreement does not establish that either is correct, and disagreement does not
establish that either is wrong. Since one method is residual-based and the other
correlation-based, partial disagreement is the expected outcome and is
substantively interesting in its own right.

### Analysis B — Overlap with the curated reviewed set (selection-biased)

Their 404 expert-reviewed items were **selected by their own pipeline** before
being sent for expert review. Consequently:

- We may ask: of the items their method surfaced and experts confirmed, how many
  does our audit also flag?
- We may **not** treat items outside the 404 as verified-clean negatives. They
  are unreviewed, not confirmed good.
- Precision and recall against the 404 as if it were a complete label set are
  therefore **not** computed, because the negative class is undefined.

Every reported quantity from this analysis carries the selection-bias statement.

### Analysis C — Independent ground truth (headline)

The `platinum_label` annotations available for GSM8K and MMLU-Math derive from
the Platinum benchmark relabeling effort, independent of the Fantastic Bugs
anomaly-selection pipeline. Both the positive and negative classes are defined
for these subsets.

Here precision, recall, specificity, and ranking-based measures (ROC and
precision-recall AUC) are legitimate, and are computed **for both methods on
equal terms**. This is the strongest available evidence in RQ2 and is analysed
first, before the agreement analyses.

### Item identity

All joins across our item-fit output, their metric output, and their curated
sets use a **persistent item identifier** minted at data-preparation time and
carried unchanged through every transformation. Positional joins are prohibited:
constant-item removal changes column positions, so position is not stable
between an original matrix and a fitted one.

---

## 7. Pre-registered small-N criteria

Fixed **before** the small-N simulation is run, so that the reported minimum
sample sizes are not chosen after seeing the curves.

**Design.** N ∈ {14, 20, 26, 50, 80, 100, 395} models per form; 20 anchor items;
20 unique items per form; ability shift 0.5 logits (so B_true = −0.5).

**Two tracks, reported separately.**

- **Track 1 (unconditional).** One response generation per replication, with no
  repair of any kind. Records the constant-item rate, the number of surviving
  anchors, whether each form is fittable, whether the link succeeds, and the
  stage at which failure occurs. This answers what actually happens at a given
  N. Response resampling is explicitly **not** used here: regenerating data
  until it becomes estimable would condition away the very non-estimability
  being measured.
- **Track 2 (practice-mimicking, conditional on link success).** Constant items
  are dropped per form as any analyst would do, the link is estimated on
  surviving anchors, and accuracy is measured. This answers how accurate the
  method is when it can be applied at all.

**Criterion 1 — equating is usable at sample size N if all hold:**

- link success rate ≥ 95 percent (Track 1), and
- |bias(B)| < 0.05 logits, and
- coverage of the nominal 95 percent interval for B falls in [90%, 98%], and
- ratio of mean analytic SE to empirical SD of B falls in [0.8, 1.2].

**Criterion 2 — item flags are stable at sample size N if both hold:**

- false-positive rate under the broad band < 10 percent, and
- false-positive rate under the strict band < 20 percent.

False positives are well defined here because the simulated data are generated
from a Rasch model: every flag raised is by construction an error.

The minimum usable N is the smallest tested N satisfying the relevant criterion
at which all larger tested N also satisfy it.

---

## 8. Dimensionality assessment

The fit audit assumes a dominant single trait per fitted matrix. Evidence
gathered per benchmark:

- **Yen's Q3** on standardized residuals. Because the latent trait is estimated
  from the same items, Q3 values have a nonzero (typically negative) expected
  baseline that varies with test length; a fixed absolute cutoff is therefore
  not comparable across benchmarks. Reported: the mean Q3, the centered
  statistic `Q3* = Q3 − mean(Q3)`, upper-tail quantiles, the maximum, and the
  worst item pairs. The raw `|Q3| > 0.2` count is reported only for
  comparability with published work, never as the sole decision rule.
- **Tetrachoric eigenstructure and parallel analysis** on multiple seeded item
  subsamples rather than one large matrix. With 395 models, a tetrachoric
  correlation matrix over more than a few hundred items is poorly conditioned
  and often not positive definite. Agreement across independent subsamples is
  itself reported: instability is evidence, not something to average away.
- **Residual principal components** from each fitted model.

**M2 is not used.** It is infeasible at the item counts here, and the
diagnostics above address the same question more directly at this scale. The
rationale is recorded rather than the statistic being attempted for its own
sake.

Verdicts are phrased as adequacy for a fit audit, not as proof of strict
unidimensionality.

---

## 9. Forward design commitments (Weeks 3–4)

Recorded now so that later analyses are held to criteria set before their
results are known.

### 9.1 Anchor invariance is a separate gate from item fit

The paper's claim concerns *validated* anchor items. Passing a fit audit shows
an item is consistent with the Rasch model **within one form**. It does not show
the item behaves equivalently **across forms or versions**, which is what
anchoring two scales actually requires.

Before any real-data equating claim, candidate anchors pass through:

```
candidate shared items
  -> Rasch fit audit                    (RQ1 machinery)
  -> content / answer-key validation    (RQ2 machinery where available)
  -> differential item functioning test (parameter invariance across forms)
  -> iterative anchor purification      (drop, re-link, repeat)
  -> leave-one-anchor-out sensitivity
  -> final linking anchor set
```

Planned DIF tests: item difficulty-difference tests with standard errors,
multi-group Rasch DIF, and logistic-regression DIF. Anchor purification is
iterative and its trajectory is reported, not just its endpoint.

### 9.2 Equating is compared against simple baselines

Characteristic-curve equating must be shown to *add* something. Every real
benchmark-pair application reports, alongside Stocking–Lord and Haebara:

- raw accuracy difference,
- z-score standardization,
- mean-mean and mean-sigma moment linking,
- paired item-difficulty differences on shared items.

The contribution of characteristic-curve equating is then an empirical claim
about where these methods diverge, rather than an assumption.

### 9.3 Robustness phase

2PL sensitivity analysis and metabench replication are robustness work, run
after the primary results, and are the first candidates to be cut under time
pressure.

---

## 10. Revision log

| Date | Change | Reason |
|---|---|---|
| 2026-08-06 | Document created at start of Week 2 | Pre-register criteria before real-data analysis begins |
| 2026-08-06 | Extreme-score model policy changed from "remove" to "detect, retain, sensitivity-check" | Marginal ML does not require removing extreme persons; removal would truncate the ability distribution and bias item calibration |
| 2026-08-06 | RQ2 split into three explicitly separated analyses | The curated 404 is selection-biased and cannot serve as a complete label set; conflating it with independent Platinum labels would overstate validation |
| 2026-08-06 | Equating precision target reframed | The 0.05 logit RMSE target is unattainable at 395 models by construction; precision is bounded below by the sampling limit, so the target is a design guideline, not a pass/fail criterion |
| 2026-12-24 | Sections 1 and 9 superseded by `research_plan_v2.md`; sections 2 to 8 stay in force | Prior work moved on and the main benchmark pair was confirmed feasible |
