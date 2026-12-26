# Does recipe E10 work on data it was not chosen on? Rules R1 to R3 of notes/analysis_rules_v3.md.
#   Rscript R/confirm_bridges.R dev|template|modern      Output: results/confirm_SET.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9)
# A second argument gives an exploratory check on the unseen models: not_broken (MMLU-Pro above 15%, so not at chance),
# no_template_before (first test without a template), base_release (models tested on the June 2024 questions).
SET <- commandArgs(TRUE)[1]; CHECK <- commandArgs(TRUE)[2]; rms <- function(x) sqrt(mean(x^2))
if (SET == "modern") {
  D <- readRDS("data/derived/modern.rds"); X1 <- D$X1; X2 <- D$X2; date <- D$models$listed; mod <- D$models$model; fam <- D$models$family
  a1 <- a2 <- seq_len(ncol(X1)); U <- which(D$questions$group == "U"); edge <- TRUE; low <- c(15, 25)
} else {
  D <- readRDS(if (SET == "dev") "data/derived/pair.rds" else "data/derived/template.rds"); M <- D$models; w <- if (SET == "dev") which(M$main_set) else seq_len(nrow(M))
  if (!is.na(CHECK)) w <- switch(CHECK, not_broken = which(M$mmlu_pro > 15), no_template_before = which(!M$v1_chat_template), base_release = which(M$release == "241199e1"), stop("unknown check"))
  X1 <- D$X1[w, ]; X2 <- D$X2[w, ]; date <- M$hub_date[w]; mod <- M$model[w]; fam <- M$family[w]; a1 <- D$map$i1; a2 <- D$map$i2; U <- which(D$map$group == "U"); edge <- FALSE; low <- c(10.5, 25)
}
o <- which(split_date(date, mod)); set.seed(20261228)
S <- c(rep(list(list("date", o, setdiff(seq_along(mod), o), 25)), 8), lapply(1:100, function(i) { z <- split_families(fam); list("family", which(z), which(!z), 3) }))
R <- rbindlist(future_lapply(seq_along(S), function(z) { s <- S[[z]]
  P <- prepare(X1, X2, s[[2]], s[[3]], fam, a1, a2, U, edge, low); so <- P$s1[P$old]; out <- list()
  add <- function(k, b) data.table(k = k, method = names(b), do.call(rbind, lapply(b, score, P = P)))
  for (r in seq_len(s[[4]])) { for (k in c(5L, 10L, 15L)) if (length(so) >= k) out[[length(out) + 1]] <- add(k, bridges(P, pick_models(k, "families", so, P$fam), sample(P$J2, 300)))
    if (r == 1) out[[length(out) + 1]] <- add(0L, anchor_bridges(P)) }
  rbindlist(out)[, `:=`(split = s[[1]], division = if (s[[1]] == "date") 0L else z)] }, future.seed = 20261228L))
Z <- R[, .(group_rmse = rms(group), group_mean = mean(group), model_rmse = rms(model), order_all = mean(order_all), order_near = mean(order_near, na.rm = TRUE), draws = .N), by = .(split, method, k)]
fwrite(Z[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)], sprintf("results/confirm_%s.csv", if (is.na(CHECK)) SET else paste(SET, CHECK, sep = "_")))
cat(SET, nrow(X1), "models,", uniqueN(fam), "families; new minus old group on the date split:", round(mean(100 * rowMeans(X1)[-o]) - mean(100 * rowMeans(X1)[o]), 1), "points\n")
print(Z[k %in% c(0, 10)][order(split, group_rmse)], digits = 2, nrows = 60); cat("E10 with 5, 10 and 15 models\n"); print(Z[method == "points: equipercentile"][order(split, k)], digits = 2)
e <- Z[method == "points: equipercentile" & k == 10][order(split)]; u <- Z[method == "anchors: unchanged only"][order(split)]; said <- c(date = 1.3, family = 1.7)[e$split]
cat("R1 (group error at most 2.5 on both):", if (all(e$group_rmse <= 2.5)) "PASS" else "FAIL", "\nR2 (orders close pairs better than unchanged questions on both):", if (all(e$order_near > u$order_near)) "PASS" else "FAIL",
    "\nR3 (stated error right):", if (all(e$group_rmse >= .5 * said & e$group_rmse <= 1.5 * said)) "YES" else "NO", " observed / stated", round(e$group_rmse / said, 2), "\n")
