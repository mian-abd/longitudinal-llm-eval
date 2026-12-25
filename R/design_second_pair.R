# Design check for Phase 5 (GSM8K -> GSM-Symbolic): with only 100 shared problems, how precisely
# can the link error be measured? Made-up answers, no real data.
# Each problem is asked in its GSM8K form and as k renamed copies. A changed problem gets harder
# by `shift` on average, varying between problems (SD sd). Half the models are "old", half "new".
# Output: results/design_second_pair.csv
source("R/linking_functions.R"); set.seed(20261225)
one <- function(models, k, shift, sd) {
  J <- 100; th <- rnorm(models, rep(c(0, .5), each = models / 2), 1); b <- rnorm(J, -.8, 1.2); d <- rnorm(J, shift, sd)
  dr <- function(b) matrix(as.integer(runif(models * length(b)) < plogis(outer(th, b, "-"))), models)
  X1 <- dr(b); X2 <- dr(rep(b + d, each = k)); o <- seq_len(models / 2); n <- setdiff(seq_len(models), o)
  A <- rasch(X1[o, ]); N <- rasch(X2[n, ]); truth <- mean(th[n]) - mean(th[o])
  bn <- rowMeans(matrix(N$b, J, k, byrow = TRUE), na.rm = TRUE); bn[is.nan(bn)] <- NA
  link(A$b, bn, "MM")[["B"]] - truth
}
g <- CJ(models = c(20, 40, 60), copies = c(1, 5, 10), shift = c(0, .3), sd = .6)
g[, c("mean_error", "sd_error") := { e <- replicate(400, one(models, copies, shift, sd)); .(mean(e), stats::sd(e)) }, by = .(models, copies, shift)]
g[, answers := models * 100 * (1 + copies)]
fwrite(g[, lapply(.SD, round, 3)], "results/design_second_pair.csv"); print(g, digits = 2)
