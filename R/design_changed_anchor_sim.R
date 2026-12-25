# Gate G6: rebuild python/explore_changed_anchor_sim.py with mirt.
#
# Same world (guessing floor 1/4 on the old form, 1/10 on the changed form,
# newer models 0.5 logits stronger), same estimators, independent code and
# random draws. A design-stage prediction, not evidence about real models.
# Output: results/design_changed_anchor_sim.csv
#   Rscript R/design_changed_anchor_sim.R

suppressPackageStartupMessages({
  library(mirt); library(data.table); library(future); library(future.apply)
})
REPS <- 60L; GAP <- 0.5; ITEMS <- 400L
plan(multisession, workers = 4L)

fit_b <- function(X) {
  m <- mirt(X, 1, "Rasch", verbose = FALSE, technical = list(NCYCLES = 2000))
  stopifnot(extract.mirt(m, "converged"), extract.mirt(m, "iterations") > 1)
  -coef(m, simplify = TRUE)$items[, "d"]
}
theta_ml <- function(X, b) apply(X, 1, function(x)
  uniroot(function(t) sum(x) - sum(plogis(t - b)), c(-15, 15))$root)

one <- function(n, c_new) {
  b <- rnorm(ITEMS); old <- rnorm(n); new <- rnorm(n, GAP)
  draw <- function(t, c) {
    X <- matrix(rbinom(n * ITEMS, 1, c + (1 - c) * plogis(outer(t, b, "-"))), n)
    colnames(X) <- paste0("i", seq_len(ITEMS)); X
  }
  Xo <- draw(old, .25); Xn <- draw(new, c_new); Xk <- draw(new, .25); Xr <- draw(old, c_new)
  ok <- Reduce(`&`, lapply(list(Xo, Xn, Xk), function(X) colSums(X) %between% c(1, n - 1)))
  bo <- fit_b(Xo[, ok]); bn <- fit_b(Xn[, ok]); bk <- fit_b(Xk[, ok])
  key <- mean(bo - bk); d <- bo - bn
  keep <- rep(TRUE, length(d))
  for (i in 1:10) {
    k2 <- abs(d - median(d[keep])) < 1.645 * mad(d[keep])
    if (identical(k2, keep)) break
    keep <- k2
  }
  i <- sample(n, 10)
  rr <- mean(theta_ml(Xo[i, ok], bo) - theta_ml(Xr[i, ok], bn))
  data.table(all_anchors = mean(d) - key, screened_anchors = mean(d[keep]) - key,
             rerun_10_models = rr - key)
}
cells <- CJ(n = c(20L, 190L), c_new = c(.25, .10), rep = seq_len(REPS))
r <- future_lapply(seq_len(nrow(cells)), function(i) one(cells$n[i], cells$c_new[i]),
                   future.seed = 20261225L)
long <- melt(cbind(cells, rbindlist(r)), id.vars = c("n", "c_new", "rep"), variable.name = "method")
s <- long[, .(bias = mean(value), mc_se = sd(value) / sqrt(.N), rmse = sqrt(mean(value^2)), reps = .N),
          by = .(models_per_group = n, anchors = fifelse(c_new == .25, "unchanged", "4_to_10_options"), method)]
py <- fread("results/explore_changed_anchor_sim.csv")
s <- merge(s, py[, .(models_per_group, anchors, method, python_bias = bias, python_se = mc_se)],
           by = c("models_per_group", "anchors", "method"))
s[, z_difference := (bias - python_bias) / sqrt(mc_se^2 + python_se^2)]
fwrite(s[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)], "results/design_changed_anchor_sim.csv")
print(s, digits = 2)
cat(if (all(abs(s$z_difference) < 3)) "PASS: R agrees with the Python sketch\n" else "FAIL: R and Python differ\n")
