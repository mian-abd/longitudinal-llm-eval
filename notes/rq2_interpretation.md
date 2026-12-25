# RQ2 Interpretation: Rasch fit against correlation-based anomaly detection

> **RQ2.** How much do infit/outfit-flagged items overlap with items flagged
> by Fantastic Bugs, and how do both compare against independent labels?

Three analyses with different epistemic status, reported separately and never
merged. Produced by `R/rq2_compare.R`.

> **Added 2026-12-25: error ranges (GSM8K, `R/rq2_uncertainty.R`).** 95% intervals from
> resampling questions. They ignore uncertainty from having only 90 models.
>
> | | Estimate | 95% interval |
> |---|---|---|
> | AUROC, theirs (tetrachoric) minus ours (outfit) | 0.064 | 0.028 to 0.101 |
> | Precision, ours (noisy side) minus theirs (vote) | 0.039 | −0.008 to 0.087 |
> | F1, theirs (vote) minus ours (noisy side) | 0.011 | −0.050 to 0.075 |
> | Our AUROC when the scoring direction is chosen on other questions | 0.763 | 0.689 to 0.833 |
>
> What changes: **their ranking is better**, beyond chance. **Our higher precision is not
> established**, and F1 is a tie. Choosing the direction on the same labels inflated our AUROC
> by under 0.01. Where the text below says ours is more precise, read it with this table.

---

## 1. The finding that reframed this analysis

The severity score matters more than anything else here, and the obvious
choice is wrong.

Ranking items by distance from the model's expectation, `|infit − 1|`, treats
noisy and over-predictable items as equally suspect. They are not. A
mislabelled or ambiguous question produces **erratic** responses, so it
underfits. An over-predictable item is redundant, not defective. Folding the
two directions together discards most of the signal:

| Severity score | AUROC against independent labels (GSM8K) |
|---|---|
| `\|infit − 1\|` (two-sided) | 0.650 |
| `\|outfit − 1\|` (two-sided) | 0.637 |
| infit, directional | 0.761 |
| **outfit, directional** | **0.771** |

This is the same direction split that dominates the RQ1 table, where five of
six benchmarks have more over-predictable items than noisy ones. For anchor
selection both directions disqualify an item. For **defect detection only the
noisy direction carries information**, and reporting a single two-sided misfit
number would have understated the method by roughly 0.12 AUROC.

All results below use the directional score.

---

## 2. Analysis C — independent ground truth (the headline)

GSM8K's `platinum_label` comes from the Platinum relabelling effort and is
independent of the Fantastic Bugs selection pipeline, so both classes are
defined and both methods can be scored on equal terms. 88 of 997 items are
labelled problematic (8.8%).

### Ranking performance, which needs no threshold

| Method | AUROC |
|---|---|
| Theirs, tetrachoric correlation | **0.834** |
| Theirs, count of metrics flagging | 0.775 |
| **Ours, outfit (directional)** | **0.771** |
| Ours, infit (directional) | 0.761 |

A single Rasch fit statistic performs about as well as their combined vote
count, and somewhat below their best single metric. Both are well above chance.

This comparison is threshold-free and therefore unaffected by the band
miscalibration that distorts the flag rates below.

### Threshold performance, before and after null calibration

The conventional bands are unusable here, and null calibration fixes them.

| Method | Flagged of 997 | Precision | Recall | F1 |
|---|---|---|---|---|
| Ours, raw strict band | 793 | 0.097 | 0.875 | 0.175 |
| Ours, raw broad band | 322 | 0.143 | 0.523 | 0.224 |
| Ours, null-calibrated, either direction | 314 | 0.146 | 0.523 | 0.229 |
| **Ours, null-calibrated, noisy direction** | **156** | **0.263** | 0.466 | **0.336** |
| Theirs, majority vote | 304 | 0.224 | 0.773 | **0.347** |
| Theirs, OR vote | 356 | 0.197 | 0.795 | 0.315 |

*(Base rate: flagging everything gives precision 0.088.)*

The raw strict band flags **79.5% of all items**, so its recall of 0.875 is
close to meaningless — a detector that flags four items in five catches most
of anything — and its precision of 0.097 is barely above the base rate.

Two corrections together fix this. Referring each item to its own null
distribution rather than a fixed band cuts the flag set from 793 to 314, and
restricting to the noisy direction cuts it to 156. Precision rises from 0.097
to **0.263**, which is *higher* than their majority vote at 0.224, and F1 rises
from 0.175 to 0.336, essentially level with their 0.347.

So the two methods are close competitors once ours is calibrated: **ours has
higher precision in this sample (not established, see the table at the top), theirs has
better recall, and their F1 is about the same.**
Their tetrachoric ranking still leads on AUROC at 0.834 against 0.771.

Neither correction is cosmetic. Without null calibration the fit audit is not
usable as a detector at these sample sizes at all; with it, a single Rasch
statistic is competitive with three purpose-built correlation metrics.

Calibrated rates for the four datasets:

| Dataset | Raw strict | Calibrated | Calibrated, noisy only |
|---|---|---|---|
| GSM8K | 79.5% | 31.5% | 15.6% |
| MMLU-math | 30.3% | 36.9% | 15.9% |
| MedQA | 74.9% | 59.4% | 46.7% |
| OpenBookQA | 89.8% | 53.8% | 21.2% |

Their thresholds are better behaved for a different reason: their vote
thresholds a Gaussian-ranked score at −0.5, which flags 30.9 percent by
construction. Their rate is a design choice rather than a measurement, which
is why it is 30.5 to 30.8 percent on every dataset regardless of content.

### MMLU-math is not usable for this

Only 3 of 271 items are labelled problematic. AUROC values (ours 0.913, theirs
0.842) are reported but rest on three positives and should not be interpreted.

---

## 3. Analysis A — method agreement (no truth claim)

### The two methods largely agree on ranking

| Dataset | Spearman | Overlap@10 | @25 | @50 | @100 |
|---|---|---|---|---|---|
| GSM8K | 0.777 | 0.50 | 0.36 | 0.40 | 0.61 |
| MMLU-math | 0.922 | 0.70 | 0.76 | 0.84 | 0.90 |
| MedQA | 0.749 | 0.00 | 0.08 | 0.36 | 0.61 |
| OpenBookQA | 0.743 | 0.40 | 0.64 | 0.76 | 0.70 |

Rank correlations of 0.74 to 0.92 mean these are **not** independent
detectors. A residual-based statistic and a correlation-based one are largely
picking up the same underlying property of an item.

Note that the two-sided severity score gave Spearman correlations near zero
(−0.34 to +0.04), which would have supported the opposite conclusion. The
"complementary, not redundant" framing anticipated in the project plan is not
what the data show once the score is specified correctly.

### Thresholded agreement looks poor, and that measure is misleading here

| Dataset | Ours flagged | Theirs flagged | Jaccard | Cohen's κ |
|---|---|---|---|---|
| GSM8K | 79.5% | 30.5% | 0.297 | 0.030 |
| MMLU-math | 30.3% | 30.6% | 0.279 | 0.190 |
| MedQA | 74.9% | 30.8% | 0.385 | 0.212 |
| OpenBookQA | 89.8% | 30.6% | 0.295 | −0.002 |

Kappa near zero alongside Spearman near 0.8 is not a contradiction. Kappa
compares thresholded decisions, and the two methods flag very different
proportions: ours 75 to 90 percent, theirs a fixed 30.6 percent. Two
classifiers that rank items almost identically will still show poor kappa if
their cut-points sit in different places.

The one dataset where the rates happen to match, MMLU-math at 30.3 against
30.6 percent, is also where kappa is highest.

**Rank correlation is the appropriate agreement measure here; kappa on
thresholded flags is not, and reporting it alone would be misleading.**

---

## 4. Analysis B — the curated reviewed set (selection-biased)

Their 404 expert-reviewed items were selected by their own pipeline before
review. Items outside the set are unreviewed, not confirmed sound, so the
negative class is undefined and **precision is not computed**.

| Dataset | Curated items | Our recall (strict) | Their recall | Our overall flag rate |
|---|---|---|---|---|
| GSM8K | 16 | 0.938 | 0.938 | 0.795 |
| MMLU-math | 9 | 0.444 | 0.556 | 0.303 |
| MedQA | 49 | 1.000 | 1.000 | 0.749 |
| OpenBookQA | 50 | 0.980 | 1.000 | 0.898 |

Every recall must be read against the method's own base rate in the last
column. Recall of 1.000 on MedQA against a 74.9 percent flag rate is much
weaker evidence than it appears. The margins are real but small: 0.938 against
0.795 on GSM8K, 0.980 against 0.898 on OpenBookQA.

MMLU-math shows 9 items flagged as curated for 8 curated questions, because
the curated set identifies items by text and MMLU-math contains duplicate
texts. This is a further reason the analysis cannot support precision.

---

## 5. What this licenses, and what it costs the project

**Supportable.**

- Once null-calibrated and restricted to the noisy direction, a single Rasch
  fit statistic reaches precision 0.263 against independent expert labels, against
  0.224 for a three-metric purpose-built detector (difference within chance), with F1
  essentially level (0.336 against 0.347). On ranking the detector remains ahead (AUROC
  0.834 against 0.771).
- Both corrections are necessary, not cosmetic. The raw band gives precision
  0.097, barely above the 0.088 base rate; the method is unusable as a
  detector without them.
- Misfit direction is essential: only the noisy direction carries information
  about defects, and a two-sided score costs about 0.12 AUROC and more than
  half the precision.
- The two approaches rank items similarly (Spearman 0.74 to 0.92), so they
  measure substantially the same property rather than complementary ones.
- Conventional mean-square bands do not locate a usable cut-point at these
  sample sizes even when the underlying statistic ranks well, which
  generalises the RQ1 finding to N = 40 to 91.

**Not supportable.**

- Any claim of superiority over Fantastic Bugs. Precision favours the fit
  audit, recall and AUROC favour their detector, and F1 is a tie on one
  dataset with 88 positives. That is a competitive result, not a win.
- Any claim from raw band rates, which overstate the flag set roughly
  fivefold at these sample sizes.
- Any use of MMLU-math for precision or recall, with three positives.
- Any general claim about defect detection from one benchmark. GSM8K is the
  only dataset here with adequate independent labels.

**Consequence for the paper.** The originally anticipated framing —
complementary detectors measuring different things — is not what the data
show; they agree substantially. The defensible claim is stronger than the
fallback and narrower than a win: a general-purpose measurement diagnostic,
properly calibrated, performs comparably to a detector built specifically for
this task. That corroborates the fit statistic as an anchor-selection tool,
which is its role here, without asserting it is the better bug detector.
