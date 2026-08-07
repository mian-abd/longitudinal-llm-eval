# RQ1 Interpretation: item fit across six LLM benchmarks

> **RQ1.** What proportion of items in major LLM benchmarks fall outside
> productive Rasch fit ranges?
>
> The short answer is that the question as originally posed cannot be answered
> with a single number, because the conventional ranges do not transfer to this
> setting. What follows is the answer to the question that can be asked.

---

## 1. The headline table

| Benchmark | Items | Primary band | Raw band rate | Calibrated | **Combined** |
|---|---|---|---|---|---|
| GSM8K | 1,306 | broad | 34.7% | 61.1% | **29.0%** |
| Winogrande | 1,205 | strict | 47.3% | 83.6% | **44.1%** |
| TruthfulQA | 745 | strict | 67.0% | 64.4% | **52.2%** |
| ARC | 1,093 | strict | 66.2% | 76.0% | **58.4%** |
| MMLU (subject-weighted) | 14,035 | strict | 61.7% | 82.7% | **58.4%** |
| MMLU (item-weighted) | 14,035 | strict | 65.7% | 85.1% | **62.3%** |
| HellaSwag | 8,692 | strict | 82.5% | 75.5% | **66.6%** |

**Raw band rate** is the proportion outside the conventional mean-square band.
It is reported for comparability with published work and should not be read as
an amount of misfit: on data generated from the fitted model, where misfit is
zero by construction, this rate is already 21 to 27 percent.

**Calibrated** is the proportion outside the item's own null 95% interval,
estimated by parametric bootstrap. Five percent under the null by
construction. This is a test of statistical detectability, and with 395 models
it is powerful enough to detect departures too small to matter.

**Combined** requires both: a departure larger than sampling noise explains
*and* large enough to matter by the conventional standard. This is the
headline quantity. GSM8K is evaluated at the broad band because it is
free-response; the rest are multiple choice and use the strict band.

---

## 2. What the numbers mean, and what they do not

These are proportions of items **inconsistent with a unidimensional Rasch
model**, not proportions of bad questions. An item can be inconsistent because
of multidimensionality, local dependence, unusual discrimination, dependence
among the models answering it, an extreme score distribution, or a genuine
content defect. Only the last is a defective question, and nothing here
distinguishes it from the others. RQ2 is the step that can.

The rates are high across the board. Taken at face value, a unidimensional
Rasch model is a poor description of any of these benchmarks except GSM8K.
That is a substantive result for the project rather than an obstacle to it:
the purpose of Stage 1 is to identify the subset of items that *do* behave
consistently enough to serve as anchors, and these rates say that subset is a
minority. An equating design that treats every shared item as a usable anchor
is not safe.

---

## 3. Ranking by raw rate gives the wrong order

The raw and calibrated rates disagree in direction, not merely in magnitude:

- GSM8K has the **highest** raw strict rate (81.1%) and the **lowest**
  calibrated rate (61.1%).
- Winogrande has the **lowest** raw strict rate (47.3%) and the **highest**
  calibrated rate (83.6%).

The reason is the estimated ability spread. Under `itemtype = "Rasch"` mirt
fixes the slopes and estimates the latent variance, which ranges from 0.18 for
Winogrande to 5.12 for GSM8K. A wide ability distribution produces wide null
distributions for the fit statistics, so a raw departure that looks alarming
may be entirely ordinary for that design; a narrow ability distribution
produces tight nulls, so a small departure is genuinely anomalous.

Any comparison of benchmarks by raw fit-flag rate is therefore comparing the
benchmarks' ability spreads as much as their item quality.

---

## 4. The misfit is mostly over-predictability, not noise

Splitting the strict-band flags by direction:

| Benchmark | Above band (noisier than modelled) | Below band (more predictable than modelled) |
|---|---|---|
| HellaSwag | 24.8% | **59.5%** |
| GSM8K | 32.4% | **49.5%** |
| TruthfulQA | 25.9% | **41.1%** |
| ARC | 28.2% | **40.3%** |
| MMLU (micro) | 30.4% | 35.4% |
| Winogrande | **34.3%** | 15.7% |

For five of six benchmarks the dominant direction is *below* the band: items
are more predictable than the model expects. That is the signature of
redundancy and local dependence rather than of noisy or broken questions, and
it is consistent with the saturation result in §5. Winogrande is the
exception, with more items noisier than modelled than over-predictable.

Reporting a single pooled misfit percentage would hide this entirely, since
the two directions have opposite implications for anchor selection: an
over-predictable item is a poor anchor because it carries little information,
while a noisy item is a poor anchor because its difficulty is unstable.

---

## 5. These benchmarks are saturated

| Benchmark | Items with near-zero discrimination |
|---|---|
| HellaSwag | 5,425 of 10,042 (**54.0%**) |
| ARC | 311 of 1,172 (26.5%) |
| Winogrande | 326 of 1,267 (25.7%) |
| TruthfulQA | 181 of 817 (22.2%) |
| MMLU | 571 of 14,042 (4.1%) |
| GSM8K | 59 of 1,319 (**4.5%**) |

"Near-zero discrimination" means constant across all 395 models, or answered
correctly by more than 98% or fewer than 2% of them.

1,164 HellaSwag items are answered correctly by every one of the 395 models.
A further 2,681 HellaSwag items share a response pattern with at least one
other item, and not one of those duplicated items sits at a non-extreme
difficulty: the largest group is 545 items that exactly the same two models
answer incorrectly. This is not duplicated content, it is what saturation
looks like once only the weakest one or two models still fail an item.

GSM8K is the exception on every measure here.

---

## 6. MMLU: the flag rate mostly measures whether the subject can measure

Per-subject rates span the full range:

| Subject | Items | Raw strict | Calibrated | Combined |
|---|---|---|---|---|
| abstract_algebra | 100 | 0.0% | 65.0% | **0.0%** |
| college_mathematics | 100 | 0.0% | 58.0% | **0.0%** |
| high_school_mathematics | 270 | 1.5% | 65.2% | **1.5%** |
| … | | | | |
| high_school_us_history | 204 | 84.3% | 87.3% | **79.4%** |
| high_school_psychology | 545 | 86.2% | 87.0% | **79.6%** |

A subject reporting 0% misfit is not a well-behaved subject. Across the 57
subjects, the flag rate correlates with the estimated latent variance at
Spearman 0.943. Where models perform near chance — abstract algebra has an
estimated variance of 0.047 and a mean score of 0.33 against a 0.25 chance
baseline — there is almost no ability variation to detect, the Rasch model
collapses toward predicting the same probability for everyone, and residuals
fit almost perfectly. That is measurement failure presenting as perfect fit.

The combined metric handles both ends correctly. At abstract algebra the
calibrated rate is 65% (the razor-tight null makes tiny departures
detectable) while the combined rate is 0% (none of those departures is large
enough to matter). This is the intended behaviour and is the clearest
argument for requiring both criteria.

**Any headline MMLU number must state its weighting.** Item-weighted is 62.3%
and subject-weighted 58.4%, because subjects range from 100 to 1,534 items and
the large subjects are not representative of the small ones.

---

## 7. The pooled MMLU sensitivity analysis could not be run

The planned sensitivity — fit MMLU as one model and report what ignoring
subject structure produces — is not computable. At 14,035 items the marginal
likelihood underflows, estimation halts at its starting values, and mirt
reports convergence anyway. See `notes/research_plan.md` §4.5. The per-subject
design is therefore not merely the more defensible choice; it is the only one
that can be computed.

---

## 8. What this licenses for the paper

Supportable now:

- The proportion of items inconsistent with a unidimensional Rasch model,
  per benchmark, with an explicit null reference and both directions reported.
- That conventional mean-square bands are miscalibrated for this data, with
  the false-positive rate measured rather than asserted.
- That ranking benchmarks by raw fit-flag rate reverses the order.
- That these benchmarks are heavily saturated, GSM8K excepted.
- That a large fraction of shared items would be unsafe as equating anchors.

Not supportable yet:

- Any claim that a specific proportion of questions are defective. That needs
  external evidence (RQ2).
- Any claim about which items make good anchors *across versions*. Fitting
  within one form is not invariance across forms; that requires the DIF stage
  recorded in `notes/research_plan.md` §9.1.
