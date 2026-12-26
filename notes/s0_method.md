# Predict, then correct: exact description

*For a second program. It says what to compute, not how our R code does it ([`R/predict_correct.R`](../R/predict_correct.R)). Fixed 2026-12-26 on made-up answers and two building sets, before the other four sets were run.*

**Input.** Old models' answers to the old version. New models' answers to the new version. A sample *a* of pairs (new model *g*, target question *j*) with answers *y* between 0 and 1. Each question may have a subject.
**Wanted.** Each new model's score: its average over all *J* target questions of the old version. And the average of these scores over the *G* new models.

## 1. Fits
Rasch model for each table separately: P(right) = logistic(ability − difficulty), joint maximum likelihood, mean ability 0. A question that every one of its *n* models got right (or wrong) is left out of the fit of the abilities; afterwards it gets the
difficulty at which the expected total is *n* − 0.5 (or 0.5). More exactly, its total *s* is replaced by *s(n − 1)/n* + 0.5. A model's total is kept at least 0.5 away from none and all. Missing answers are skipped.

This gives new models' abilities θ_g and difficulties *d_j* (new version), and difficulties *b_j* (old version).

## 2. Abilities by subject
For each subject *k* among the target questions, take the new version's questions of that subject (skip if fewer than 5; then the ability stays θ_g and the subject is left out of the spread below).
Repeat 6 times, from δ = 0, *v* = 0:
- *p* = logistic(θ_g + δ_g − d_j) for the questions answered; *I_g* = Σ p(1 − p); *S_g* = Σ(y − p);
- *z_g* = δ_g + S_g/I_g (step at most 1); *v* = max(0, mean over g of [ (z_g − z̄)² · G/(G − 1) − 1/I_g ]);
- δ_g = z_g · v/(v + 1/I_g).

Then θ_gk = θ_g + δ_g. **Spread** = √( mean over subjects of *v* · K/(K − 1) ), with *K* subjects; 0 if there is only one subject in the new version or *K* = 1.
**Noise** of model g: the larger of 1/Σp(1 − p) over all its new-version answers (at θ_g), and Σ_k w_k² · v_k/(v_k I_gk + 1), where *w_k* is subject *k*'s share of the target questions.

**Prediction** for a pair: e_gj = θ_g,k(j) − b_j.

## 3. Average (method H)
Find the shift *α* with Σ(y − logistic(e + α)) = 0 over the asked pairs. Estimate = average over all *G × J* pairs of logistic(e + α).
Interval: leftovers r = y − logistic(e + α); s² = Σ(r − r̄)²/(Q − 2); SE² = s²/Q · (1 − Q/(GJ)); estimate ± t(0.975, Q − 2) · SE.

## 4. Every model's own score (method I)
y_gj is right with chance logistic(e_gj + α + c·x_g + u_g), where
- *x_g* is the model's average ability over the target questions, standardised (mean 0, sample sd 1);
- *α* has a flat prior; *c* is normal(0, 0.1²); *u_g* is normal(0, τ² + noise_g);
- *τ* runs over the grid 0.01, .05, .1, .15, .2, .25, .3, .37, .45, .55, .67, .82, 1, 1.25, 1.6, 2.1 with weight exp(−τ²/(2h²)) × (distance to the next grid point; the last one repeats the one before), where *h* = max(0.15, spread), or 0.2 if the spread is 0.

For each τ: maximise over (α, c, u); multiply the weight by the Laplace approximation of the marginal likelihood.
A model's score at a given τ = [ sum of its asked answers + Σ over questions not asked of logistic(e + α + c·x + u) ] / J. Its variance = (slope of that sum per logit / J)² · var(α + c·x_g + u_g) + Σ over questions not asked of p(1 − p) / J², with the variance taken from the
inverse of the second-derivative matrix. Average both over τ, and add the variance of the score between values of τ. Interval: ± 1.96 SE.

## 5. Sampling
Back bridge: *Q* pairs, at most half of all; each new model gets ⌊Q/G⌋ or one more, on different target questions drawn at random.

## 6. Added after the first full run

*Sections 1 to 5 are the method that was judged. The parts below are exploratory, except the fallback.*

**Why K/(K − 1) in section 2.** The subject deviations are measured around the model's own ability, which is estimated from the same answers. That makes them look smaller by about (K − 1)/K.

**Fallback.** If all sampled answers are right, or all wrong, the shift of section 3 has no solution. The total is then moved half an answer away from the end, as in the fits of section 1. In section 4 the flat prior of α becomes normal(0, 5²).

**Spread sample.** Sort the old questions by difficulty *b*. A model with *k* questions gets those at places ⌊(u + i)·J/k⌋ + 1 for i = 0 to k − 1, with one random start *u* between 0 and 1. Every question keeps the same chance of being asked.

**I2.** Run section 4 with sd 0.1 and with sd 0.4 for the slope *c*, and weight the two by their marginal likelihoods. Do it again with *h* multiplied by 2.5. The estimate comes from the first run; its variance is the variance of the second run plus the squared difference of the two estimates.

**I3.** As I2, but each model's deviation comes from a mixture: with chance 0.98 as before, with chance 0.02 from normal(0, 2²). The model's score is averaged over a grid of deviations from −6 to 6 in steps of 0.1, weighted by the likelihood of its own answers and the mixture. A model
whose chance of being odd passes 0.5 no longer influences τ for the others (two rounds). The interval is formed as in I2.
