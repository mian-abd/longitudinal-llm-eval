# Uncertainty and model dependence in the RQ1 rates

> Every misfit percentage in Table 1 is a proportion over items, computed from
> 395 models treated as independent respondents. This note asks how wrong that
> treatment is, and attaches intervals that do not depend on it.

Produced by `R/rq1_uncertainty.R` (B = 200 resamples per scheme).

---

## 1. The concern

The Open LLM Leaderboard pool is not a sample of 395 unrelated systems. It
contains base models together with their instruction-tuned, chat-tuned,
quantised, LoRA-adapted and merged descendants. Models sharing most of their
weights make correlated errors, so the effective sample size is smaller than
395, every interval computed under independence is too narrow, and the
`sqrt(2/N)` precision limit from the simulation work is optimistic.

This concern is legitimate and needed measuring rather than assuming.

---

## 2. How the dependence was measured

### Not by publishing account

The obvious grouping is the account that published each model, and it fails in
both directions. Accounts that publish quantisations or merges host
derivatives of many unrelated base models; a single base architecture is
fine-tuned by dozens of unrelated accounts. No account holds more than 13 of
the 395 models. Grouping by account would both pool unrelated models and split
near-identical ones.

The clearest illustration sits in the data: `TheBloke/airoboros-13B-HF` and
`jondurbin/airoboros-13b` correlate at 0.998 while belonging to different
accounts. Account-based grouping would have treated them as independent.

### Not by raw response correlation either

Correlating raw response vectors gives a mean pairwise correlation of 0.494,
which through the usual design-effect formula implies an effective sample size
of **two models out of 395**. That number is an artifact, not a finding: any
two models correlate strongly on raw responses because both get the easy items
right and the hard items wrong. The shared item-difficulty pattern dominates
everything else.

### By item-centred correlation

Subtracting each item's mean removes the common difficulty structure and
leaves the model-specific component: whether two models succeed and fail on
the *same* items relative to what every model does.

| Quantity | Value |
|---|---|
| Mean item-centred pairwise correlation | −0.0021 |
| Median | −0.0144 |
| 99th percentile | 0.463 |
| Maximum | 1.000 |
| Pairs above 0.85, of 77,815 | **40** |

Note that the textbook design effect `1 + (N − 1) ρ` must **not** be applied to
these residuals. Centring forces them to sum to zero across models, driving the
average correlation to approximately −1/(N − 1) as arithmetic rather than
substance; feeding that average into the formula returns an effective sample
size larger than the real one. The dependence here is not uniform, it is
clustered, and the appropriate summary is the number of distinct clusters.

### Clustering

Average-linkage clustering on 1 − correlation, cut so that models correlating
above 0.85 group together:

| Quantity | Value |
|---|---|
| Clusters | **381** for 395 models |
| Largest cluster | 8 models |
| Models in a cluster of size > 1 | **20** |
| Cluster size distribution | 375 singletons, four pairs, one group of 4, one of 8 |

The clusters are recognisable. The tightest pair,
`TaylorAI/Flash-Llama-7B` and `bongchoi/test-llama2-7b`, correlate at 1.000 and
are evidently the same weights republished. The group of eight is a family of
SOLAR-10.7B merges (CarbonVillain, StopCarbon, FusionNet, MetaModel_moe) that
are known to be merges of one another.

**Effective sample size is therefore about 381, not 395** — a reduction of
roughly 3.5 percent, not the collapse the raw correlation implied.

---

## 3. Intervals

| Benchmark | Strict rate | Naive 95% CI | Cluster 95% CI | Widening | Deduplicated |
|---|---|---|---|---|---|
| GSM8K | 81.1% | 79.6 – 85.1 | 79.0 – 84.6 | 1.01 | 80.3% |
| ARC | 66.2% | 63.2 – 72.9 | 63.1 – 73.3 | 1.06 | 65.0% |
| TruthfulQA | 67.0% | 62.5 – 71.8 | 63.0 – 73.7 | 1.15 | 64.2% |
| Winogrande | 47.3% | 44.0 – 54.3 | 44.1 – 56.1 | 1.16 | 46.4% |

*Naive* resamples models independently. *Cluster* resamples whole clusters,
preserving within-cluster correlation. *Widening* is the ratio of interval
widths, and is the cost of having assumed independence. *Deduplicated* keeps
one model per cluster and refits once.

---

## 4. What this shows

**Model dependence is real but small in this pool.** Cluster bootstrap
intervals are 1 to 16 percent wider than naive ones, with a median around 10
percent. Deduplicating to one model per cluster moves the point estimates by
0.8 to 2.8 percentage points, always downward, which is smaller than the width
of either interval.

The concern was worth taking seriously and the answer is reassuring: the
Leaderboard pool used here is much more diverse than "395 variants of a few
base models" would suggest. Only 20 of 395 models have a near-twin.

**The intervals are wide enough to matter for ranking.** ARC at 63.1–73.3 and
TruthfulQA at 63.0–73.7 overlap almost completely, so those two benchmarks
cannot be ordered by strict-band misfit. GSM8K's interval is disjoint from all
others, and Winogrande's is disjoint from GSM8K's. Statements of the form
"benchmark A has more misfit than benchmark B" are supportable only for the
separated pairs.

**The `sqrt(2/N)` caveat is smaller than feared but should stay.** The
simulation work noted that `sqrt(2/N)` assumes independent samples and is
therefore an optimistic bound for real pools. With an effective sample size of
381 rather than 395, the correction to that bound is about 2 percent on the
logit scale. The caveat is honest and should remain in the paper, but it is
not the dominant source of imprecision. Model *count* is.

---

## 5. Scope and limitations

**Four of six benchmarks.** Intervals are computed for ARC, GSM8K, Winogrande,
and TruthfulQA. HellaSwag would require bootstrapping nine blocks and MMLU 57
subjects, each 200 times, which is roughly ten hours of additional compute.
The widening factor is consistent across the four covered benchmarks
(1.01–1.16) and the dependence structure is a property of the model pool
rather than of any benchmark, so the same order of correction should apply
there; that expectation is stated rather than measured, and the two are not
reported with intervals until it is.

**The clustering threshold is a choice.** Cutting at correlation 0.85 gives
381 clusters. A stricter threshold would merge more models and widen intervals
further. The threshold is recorded and the full pairwise structure is saved to
`results/rq1_model_dependence.csv` so the analysis can be repeated at another
cut.

**Name-parsed families are reported but not used for inference.** The name
parser assigns 16 families but leaves 40.8 percent of models unassigned,
because many merged and fine-tuned models do not name their base architecture
at all — `Turdus`, `alooowso`, `Marcoroni-7b-DPO-Merge`. Response-similarity
clustering needs no naming convention and is complete by construction, so it
is the basis for the intervals; the name mapping is retained in
`results/model_families.csv` for interpretability and auditing.
