# Tests of R/predict_correct.R.   Rscript R/test_predict_correct.R
source("R/predict_correct.R"); set.seed(1); ok <- function(n, x) { cat(if (isTRUE(x)) "ok  " else "FAIL", n, "\n"); if (!isTRUE(x)) quit(status = 1) }
draw <- function(L) matrix(as.integer(runif(length(L)) < plogis(L)), nrow(L))
# Made-up revision: two subjects, new version 1.2 harder, each new model with its own deviation on the old version.
make <- function(G = 30, J = 400, tau = .3, sub = .3) { th <- rnorm(G, 0, .8); s <- rep(1:2, length.out = J); d <- cbind(rnorm(G, 0, sub), rnorm(G, 0, sub)); u <- rnorm(G, 0, tau); bo <- rnorm(J, 0, 1.2); bn <- rnorm(J, 1.2, 1.2); tn <- rnorm(G, .3, .8)
  list(X1old = draw(outer(th, bo, "-")), X2new = draw(outer(tn, bn, "-") + d[, s]), X1new = draw(outer(tn + u, bo, "-") + d[, s]), s = s) }
D <- make(); A <- rasch(D$X1old, edge = TRUE); N <- rasch(D$X2new, edge = TRUE); P <- predictor(A, N, D$X2new, 1:400, D$s, D$s)

z <- rnorm(P$G, .4, .3); full <- vapply(1:P$G, function(g) sum(plogis(P$th[g, P$s] + z[g] - P$b)), 0); ok("fast score curve equals the full sum", max(abs(full - P$sum(z))) < .05)
Xg <- D$X1old; f0 <- rasch(Xg, edge = TRUE); Xg2 <- Xg; Xg2[1, 1] <- NA; f1 <- rasch_gaps(Xg2); ok("table with one gap gives nearly the same fit", max(abs(f0$b - f1$b)[-1]) < .02 && max(abs(f0$theta - f1$theta)) < .02)
a <- plan_back(P$G, P$J, 1000); ok("planner: budget kept, no pair twice, even over models", nrow(a) == 1000 && !anyDuplicated(a[, .(g, j)]) && diff(range(table(a$g))) <= 1)
a[, y := D$X1new[cbind(g, j)]]; H <- correct_average(P, a); I <- correct_models(P, a)

# Leak test: what was not asked must not matter. Spoil every other answer of the new models on the old version and repeat.
Z <- D$X1new; Z[] <- NA; Z[cbind(a$g, a$j)] <- a$y; b <- copy(a)[, y := Z[cbind(g, j)]]; ok("correctors use asked answers only", identical(correct_average(P, b), H) && identical(correct_models(P, b), I) && !anyNA(I$est))
ok("the average of single scores agrees with the average", abs(I$average - H$est) < .01)
whole <- CJ(j = seq_len(P$J), g = seq_len(P$G))[, .(g, j)]; whole[, y := D$X1new[cbind(g, j)]]; I2 <- correct_models(P, whole); cat("     largest difference:", max(abs(I2$est - rowMeans(D$X1new))), "\n"); ok("all answers asked: the exact scores come back (up to the curve lookup)", max(abs(I2$est - rowMeans(D$X1new))) < 5e-5)
one <- a[g != 3]; I3 <- correct_models(P, one); ok("a model without answers is still scored, with a wider interval", is.finite(I3$est[3]) && I3$se[3] > I$se[3])

b <- plan_back(P$G, P$J, 60); b[, y := 1]; I5 <- correct_models(P, b); ok("every asked answer right: still a finite result", all(is.finite(I5$est)) && all(I5$est <= 1))

B <- blind(A, P$G, 1:400); L <- list(theta = rep(0, P$G)); z1 <- rnorm(P$G); ok("without the new version: abilities really are hidden", max(abs(B$sum(z1) - rowSums(plogis(outer(z1, A$b, "-"))))) < .05)
big <- plan_even(P$G, A$b, 200 * P$G); big[, y := D$X1new[cbind(g, j)]]; ok("and with half of all answers its scores are close", sqrt(mean((correct_models(B, big, 0, 1)$est - rowMeans(D$X1new))^2)) < .03)
ok("even plan: no pair twice", !anyDuplicated(big[, .(g, j)]))

# Second route to the same numbers: posterior by brute force on a tiny case, slope off.
D2 <- make(4, 30, .5, 0); A2 <- rasch(D2$X1old, edge = TRUE); N2 <- rasch(D2$X2new, edge = TRUE); P2 <- predictor(A2, N2, D2$X2new, 1:30, rep(1, 30), rep(1, 30)); a2 <- plan_back(4, 30, 56); a2[, y := D2$X1new[cbind(g, j)]]
I4 <- correct_models(P2, a2, slope_sd = 0); e <- eta(P2, a2$g, a2$j); al <- seq(-3, 3, .05); us <- seq(-3.5, 3.5, .05); num <- den <- 0; taus <- TAU; w <- exp(-taus^2 / (2 * .2^2)) * c(diff(taus), diff(taus)[length(taus) - 1])
for (t in seq_along(taus)) for (x in al) { L <- vapply(1:4, function(g) { k <- a2$g == g; l <- vapply(us, function(u) sum(a2$y[k] * (e[k] + x + u) - log1p(exp(e[k] + x + u))), 0); v <- exp(l) * dnorm(us, 0, sqrt(taus[t]^2 + P2$noise[g])) * .05; un <- setdiff(1:30, a2$j[k]); s <- vapply(us, function(u) sum(plogis(P2$th[g, 1] - P2$b[un] + x + u)), 0); c(sum(v), sum(v * s)) }, c(0, 0)); pr <- prod(L[1, ]) * w[t]; den <- den + pr; num <- num + pr * (L[2, ] / L[1, ]) }
m <- (num / den + as.numeric(tapply(a2$y, a2$g, sum))) / 30; cat("     brute force:", round(m, 3), "\n     fast method:", round(I4$est, 3), "\n"); ok("fast approximation within 1 point of the exact answer on a tiny case", max(abs(m - I4$est)) < .01)

# Coverage when the model is right.
R <- parallel::mclapply(1:1600, function(i) { set.seed(i); D <- make(20, 300, abs(rnorm(1, 0, .3)), .3); A <- rasch(D$X1old, edge = TRUE); N <- rasch(D$X2new, edge = TRUE); P <- predictor(A, N, D$X2new, 1:300, D$s, D$s); a <- plan_back(20, 300, 600); a[, y := D$X1new[cbind(g, j)]]; t <- rowMeans(D$X1new); H <- correct_average(P, a); I <- correct_models(P, a); c(H$low <= mean(t) & mean(t) <= H$high, mean(I$low <= t & t <= I$high), abs(I$average - mean(t)) < 1.96 * I$average_se) }, mc.cores = 8)
v <- colMeans(do.call(rbind, R)); cat("     coverage on made-up answers: average", round(v[1], 3), " single models", round(v[2], 3), " average from the model", round(v[3], 3), "\n"); ok("intervals hold 92% to 98%", all(v > .92 & v < .985))
D <- make(); ff <- system.time(for (i in 1:20) correct_models(P, a))[[3]] / 20; cat("     seconds per call:", round(ff, 3), "\n")
