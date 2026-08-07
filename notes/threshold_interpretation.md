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

Across every Stocking-Lord cell at a 0.5-logit shift, in both the original grid and the extension, the largest absolute bias in B was 0.0201 logits. Bias is not what limits precision here.

## Result 2: where the 0.05 target is reached

The target is reached at different anchor counts depending on how many models are available. Stated precisely, and only for the tested design:

```
   N_models smallest_qualifying_anchor_count qualifying_anchor_counts
      <int>                            <int>                   <char>
1:      800                               40                       40
2:     1000                               10               10, 20, 40
3:     1600                                5            5, 10, 20, 40
```

At 800 models, only the 40-anchor cell crossed the target. At 1000 models, 10, 20, and 40 anchors crossed it. At 1600 models, every tested anchor count crossed it, including 5. No cell at 600 models or fewer crossed it at any anchor count.

The required anchor count therefore depends on the model count. It is not correct to state a single anchor threshold without naming N.

## Result 3: the shape of the limit

Both ability distributions are drawn independently with unit variance, so the difference of their sample means has standard deviation sqrt(2 / N). Dividing each cell's RMSE by that quantity removes the sample-size effect and isolates what the anchor count contributes.

```
   n_anchor mean_rmse_ratio min_rmse_ratio max_rmse_ratio
      <int>           <num>          <num>          <num>
1:        5        1.205160      1.0693680       1.292910
2:       10        1.096426      0.9995382       1.155853
3:       20        1.028687      0.9879297       1.066710
4:       40        1.002290      0.9663771       1.035164
```

The observed RMSE is well described as a multiplicative penalty applied to the sampling limit. Five anchors carry roughly a 20 percent penalty. Ten anchors carry roughly 8 percent. Twenty and forty anchors are statistically indistinguishable from the limit itself: the Monte Carlo standard error on these ratios is about 0.05, and their deviations from 1 are smaller than that.

This also explains an apparent oddity in the original full-grid note, which reported that the anchor effect was 'not strictly monotonic'. At 20 and 40 anchors the estimator has already reached the sampling floor, so the remaining variation between those cells is Monte Carlo noise rather than a real ordering.

## Design guidance

1. Model count dominates equating precision. RMSE(B) tracks sqrt(2/N) closely once the anchor set is adequate, and no anchor count rescues a small model pool.
2. Roughly 20 anchors are sufficient to reach the sampling floor in this design. Beyond 20, additional anchors bought no measurable precision. Below 10, a real multiplicative penalty appears.
3. Reaching RMSE(B) below 0.05 required roughly 800 to 1000 models at adequate anchor counts. The original 0.05 target was unattainable at 395 models by construction, not because of an implementation problem.

## Important caveat on sqrt(2/N)

The sqrt(2/N) expression assumes the two groups are independent random samples. Real model pools are not: leaderboard entries include base models, instruction-tuned variants, quantizations, and merges of the same underlying architectures, whose responses are correlated. The effective sample size of a pool of N real models is therefore smaller than N, and sqrt(2/N) should be read as an optimistic lower bound on attainable error rather than a prediction. The model-dependence analysis on real data quantifies this gap directly.

## Rasch note

A was exactly 1 in every cell because the Rasch model fixes all item slopes at 1. RMSE(A) = 0 is a structural property of the model, not evidence that a freely estimated scale coefficient was recovered.

