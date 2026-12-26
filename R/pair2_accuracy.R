# Second pair: accuracy on originals and rewritten copies, both ways of asking. The frozen rules
# allow accuracy only for the step-by-step mode. Intervals: 95%, resampling model families and
# problems together, 1,000 resamples. Models with fewer than 700 answers are left out.
# Usage: Rscript R/pair2_accuracy.R   Output: results/pair2_accuracy_modes.csv
suppressPackageStartupMessages(library(data.table))
M <- fread("results/pair2_models.csv"); out <- list()
used <- fread("results/pair2_accuracy_direct.csv")[used == TRUE, model]
for (mode in c("direct", "steps")) {
  d <- fread(sprintf("data/runs/pair2/%s.csv", mode)); d <- d[model %in% d[, .N, by = model][N == 700, model]]
  d[, c("problem", "form") := tstrsplit(id, ":", fixed = TRUE)]; d[, form := sub("copy.*", "copies", form)]
  g <- function(f) as.matrix(dcast(d[form == f], model ~ problem, value.var = "correct", fun.aggregate = mean), rownames = "model")
  X <- list(original = g("original1"), again = g("original2"), copies = g("copies")); fam <- M$family[match(rownames(X$original), M$model)]
  for (set in c("all complete models", "models used in the main analysis")) {
    k <- rownames(X$original); if (set != "all complete models") k <- k[k %in% used]
    if (length(k) < 3) next
    i0 <- match(k, rownames(X$original)); f <- fam[i0]; u <- unique(f)
    s <- function(m, p) { a <- 100 * sapply(X, function(x) mean(x[m, p])); c(a, drop = a[["original"]] - a[["copies"]], control = a[["original"]] - a[["again"]]) }
    set.seed(20261225); B <- replicate(1000, s(i0[unlist(lapply(sample(length(u), replace = TRUE), function(j) which(f == u[j])))], sample(100, replace = TRUE)))
    e <- s(i0, 1:100); out[[length(out) + 1]] <- data.table(mode, set, models = length(k), families = length(u), measure = names(e), points = round(e, 2),
      low = round(apply(B, 1, quantile, .025), 2), high = round(apply(B, 1, quantile, .975), 2))
    dr <- 100 * rowMeans(X$original[i0, ] - X$copies[i0, ]); cat(mode, "|", set, "| models with a drop:", sum(dr > 0), "of", length(k), "| largest:", round(max(dr), 1), names(which.max(dr)), "\n")
  }
}
R <- rbindlist(out); fwrite(R, "results/pair2_accuracy_modes.csv"); print(R)
