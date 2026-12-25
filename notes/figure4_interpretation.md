# Figure 4 Interpretation

> **Superseded 2026-12-25.** The run behind this note reused random numbers
> between the two groups, which understated error at low anchor counts
> (`log.md`, X-004). Corrected numbers are in
> `results/simulation_grid_full_summary.csv` and the figure has been redrawn. At
> 0.5 logits and 395 models the corrected RMSE is 0.108, 0.095, 0.083 and 0.076
> for 5, 10, 20 and 40 anchors. It is still true that no cell reached 0.05. The
> text below is kept as a record.

## Experiment completion

- Requested replications: 7,200
- Successful replications: 7200
- Failed replications: 0
- Replications requiring response resampling: 121 (1.681%)
- Maximum response-generation attempts: 6

## Main result

The best tested Stocking-Lord cell for mu_shift = 0.5 used 20 anchors and 395 models.
Its mean recovered B was -0.505, compared with the true B of -0.5.
Its bias was -0.005 logits and its RMSE was 0.0703 logits.

No tested anchor/model combination achieved the prespecified RMSE(B) threshold below 0.05 logits.

RMSE decreased strongly as the number of models increased. The effect of increasing anchor count was smaller and was not strictly monotonic across every adjacent anchor condition.

Because the two groups were independently sampled from unit-variance ability distributions, the approximate sampling uncertainty of their mean difference is sqrt(2/N). At N = 395 this is approximately 0.071, which closely matches the best observed RMSE.

The tested grid therefore supports the conclusion that 395 models are insufficient for RMSE(B) below 0.05 under this nonequivalent-groups simulation design. A targeted extension above 800 models is required.

## Stocking-Lord cells for mu_shift = 0.5

```
    n_anchor N_models mean_B_hat       bias_B     rmse_B resampling_rate
       <int>    <int>      <num>        <num>      <num>           <num>
 1:        5       50 -0.5040775 -0.004077536 0.25858198           0.015
 2:       10       50 -0.4944177  0.005582276 0.19990763           0.025
 3:       20       50 -0.5201278 -0.020127807 0.20001859           0.045
 4:       40       50 -0.5117963 -0.011796306 0.20519415           0.020
 5:        5      100 -0.5070344 -0.007034358 0.15123148           0.005
 6:       10      100 -0.4934527  0.006547325 0.15966398           0.000
 7:       20      100 -0.4956537  0.004346330 0.14957762           0.000
 8:       40      100 -0.5055907 -0.005590744 0.14304502           0.010
 9:        5      395 -0.4986878  0.001312198 0.08426792           0.000
10:       10      395 -0.4986585  0.001341548 0.07946042           0.000
11:       20      395 -0.5050374 -0.005037438 0.07029792           0.000
12:       40      395 -0.4980788  0.001921210 0.07255148           0.000
```

## Estimability diagnostic

The highest response-resampling rate occurred for n_anchor = 40, N_models = 50, and mu_shift = 1.
That cell required resampling in 14% of replications.

## Important Rasch interpretation

A_hat was exactly 1 throughout the grid because the Rasch model fixes all item slopes at 1. Therefore RMSE(A) = 0 is a structural property of this simulation and should not be described as evidence that a freely estimated scale coefficient was recovered without error.

