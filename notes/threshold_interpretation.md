# Threshold Extension Interpretation

The full grid in `R/sim_grid.R` topped out at 395 models and no cell reached the prespecified RMSE(B) target of 0.05 logits. The threshold extension re-ran the same design at 600, 800, 1000, and 1600 models to locate where that target is actually attainable.

## Design

- Anchor counts: 5, 10, 20, 40
- Model counts: 600, 800, 1000, 1600
- Ability shift: 0.5 logits only (the target cell from the full grid)
- Replications per cell: 200
- Total replications: 3,200; failures: 0
- Replications requiring response resampling: 0 (constant items do not arise at these sample sizes)

## Result 1: the estimator stays unbiased

Across every Stocking-Lord cell at a 0.5-logit shift, in both the original grid and the extension, the largest absolute bias in B was 0.0307 logits. Bias is not what limits precision here.

## Result 2: where the 0.05 target is reached

The target is reached at different anchor counts depending on how many models are available. Stated precisely, and only for the tested design:

```
   N_models smallest_qualifying_anchor_count qualifying_anchor_counts
      <int>                            <int>                   <char>
1:     1600                               10               10, 20, 40
```

Only 1600 models with 10 or more anchors crossed the target. No cell at 1000 models or fewer crossed it at any anchor count, although 1000 models with 40 anchors came within simulation error of it.

The required anchor count therefore depends on the model count. It is not correct to state a single anchor threshold without naming N.

## Result 3: the shape of the limit

Both ability distributions are drawn independently with unit variance, so the difference of their sample means has standard deviation sqrt(2 / N). Dividing each cell's RMSE by that quantity removes the sample-size effect and isolates what the anchor count contributes.

```
   n_anchor mean_rmse_ratio min_rmse_ratio max_rmse_ratio
      <int>           <num>          <num>          <num>
1:        5        1.451408      1.3516882       1.517265
2:       10        1.290486      1.2056222       1.337744
3:       20        1.173654      1.1351678       1.231744
4:       40        1.074873      0.9342262       1.182258
```

The observed RMSE is well described as a multiplicative penalty applied to the sampling limit. Averaged over model counts, five anchors carry roughly a 45 percent penalty, ten 29, twenty 17 and forty 7. The penalty shrinks steadily with more anchors and does not stop at twenty.

These figures replace those of August 2026, which were 20, 8, 3 and 0 percent. That run reused random numbers between the two groups and made links look more accurate than they are (log.md, X-004).

## Design guidance

1. Model count dominates equating precision. RMSE(B) tracks sqrt(2/N) closely once the anchor set is adequate, and no anchor count rescues a small model pool.
2. More anchors keep helping. Against this population target the gain flattens because sampling of models dominates. Against the gap between the specific models compared, which is the usual question, there is no such floor: see results/anchor_count_targets.csv.
3. Reaching RMSE(B) below 0.05 required more than 1000 models. The original 0.05 target was unattainable at 395 models by construction, not because of an implementation problem.

## Important caveat on sqrt(2/N)

The sqrt(2/N) expression assumes the two groups are independent random samples. Real model pools are not: leaderboard entries include base models, instruction-tuned variants, quantizations, and merges of the same underlying architectures, whose responses are correlated. The effective sample size of a pool of N real models is therefore smaller than N, and sqrt(2/N) should be read as an optimistic lower bound on attainable error rather than a prediction. The model-dependence analysis on real data quantifies this gap directly.

## Rasch note

A was exactly 1 in every cell because the Rasch model fixes all item slopes at 1. RMSE(A) = 0 is a structural property of the model, not evidence that a freely estimated scale coefficient was recovered.

