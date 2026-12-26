# Study F: a real revision outside MMLU. LiveBench replaced some questions in November 2024 and kept the rest unchanged.
# Rules: notes/analysis_rules_v4.md.   Rscript R/livebench.R simulate|test      Output: results/livebench_links.csv, livebench_scores.csv, livebench_coverage.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 4e9); rms <- function(x) sqrt(mean(x^2))
M <- fread("results/livebench_models.csv"); MODE <- commandArgs(TRUE)[1]; stopifnot(MODE %in% c("simulate", "test"))
# K: kept questions, R: removed, A: added (models x questions, scores 0 to 1). The target is the score on the removed questions.
run <- function(K, R, A, n_div = 100L, reps = 5L, seed = 20261233L) {
  jk <- seq_len(ncol(K)); jr <- ncol(K) + seq_len(ncol(R)); X1 <- cbind(K, R); X2 <- cbind(K, A); f <- M$family; set.seed(seed)
  S <- c(list(split_date(M$released, M$model)), lapply(seq_len(n_div), function(i) split_families(f)))
  Z <- rbindlist(future_lapply(seq_along(S), function(i) { o <- which(S[[i]]); n <- which(!S[[i]]); P <- prepare(X1, X2, o, n, f, jk, jk, integer(0), TRUE, c(0, 0))
    bR <- P$A$b[jr]; P$s1 <- 100 * rowMeans(R); P$real <- P$s1[n]; P$D0 <- outer(P$real, P$s1[o], "-"); P$curve <- function(t) 100 * rowMeans(plogis(outer(t, bR, "-")))
    e <- list("kept questions" = P$curve(P$N$theta + P$Ball), "added questions read as removed" = 100 * rowMeans(A)[n], "same mean as the old group" = rep(mean(P$s1[o]), length(n)))
    a <- data.table(method = names(e), do.call(rbind, lapply(e, score, P = P)))
    for (r in seq_len(if (i == 1) 100L else reps)) { b <- bridges(P, pick_models(min(10L, length(o)), "families", P$s1[o], P$fam), seq_len(ncol(X2)))[c("points: equipercentile", "points: shift", "logits: shift")]
      a <- rbind(a, data.table(method = paste("rerun 10,", names(b)), do.call(rbind, lapply(b, score, P = P)))) }
    a[, `:=`(split = if (i == 1) "date" else "family", division = i)] }, future.seed = seed))
  Z[, .(group_rmse = rms(group), group_mean = mean(group), model_rmse = rms(model), order_near = mean(order_near, na.rm = TRUE)), by = .(split, method)][order(split, group_rmse)]
}
if (MODE == "simulate") {                                       # what error would there be if everything were in order?
  sim <- function(s, r) { set.seed(s); n <- nrow(M); g <- rnorm(n, .8 * (rank(M$released) / n - .5), .9); u <- function() r * g + sqrt(1 - r^2) * rnorm(n, 0, .9); d <- function(t, k) matrix(as.integer(runif(n * k) < plogis(outer(t, rnorm(k, 0, 1.5), "-"))), n); lang <- u(); run(cbind(d(u(), 128), d(lang, 90)), d(lang, 76), d(lang, 100), 20L, 2L, s) }
  for (r in c(1, .8)) { z <- rbindlist(lapply(1:12, sim, r = r)); cat("correlation between the two skills:", r^2, "\n"); print(z[, .(typical = rms(group_rmse), worst = max(group_rmse)), by = .(split, method)][order(split, typical)], digits = 2) }; quit()
}
system2(".venv/bin/python", c("-c", shQuote("import pandas as pd; pd.read_parquet('data/livebench/judgments.parquet').to_csv('data/livebench/judgments.csv', index=False)"))); J <- fread("data/livebench/judgments.csv")
Q <- unique(fread("data/livebench/questions.csv")[, .(question_id, released = substr(as.character(livebench_release_date), 1, 10))], by = "question_id")
J <- J[Q, on = "question_id", nomatch = NULL][model %in% M$model][order(tstamp)][, .SD[.N], by = .(model, question_id)]      # newest answer
J[, part := fcase(task %in% c("LCB_generation", "coding_completion", "plot_unscrambling", "typos"), "kept", task %in% c("connections", "story_generation") & released < "2024-11-01", "removed", task %in% c("connections", "paraphrase") & released > "2024-11-01", "added")]
J <- J[!is.na(part)]; ok <- J[, .N, by = question_id][N == nrow(M), question_id]; cat("questions answered by all 38 models:\n"); cov <- unique(J[, .(question_id, task, part)])[, .(questions = .N, used = sum(question_id %in% ok)), by = .(part, task)]; print(cov); fwrite(cov, "results/livebench_coverage.csv")
J <- J[question_id %in% ok]; g <- function(p) { m <- as.matrix(dcast(J[part == p], model ~ question_id, value.var = "score"), rownames = "model"); m <- m[M$model, ]; stopifnot(!anyNA(m), m >= 0, m <= 1); unname(m) }
K <- g("kept"); R <- g("removed"); A <- g("added"); s <- data.table(M, kept = 100 * rowMeans(K), removed = 100 * rowMeans(R), added = 100 * rowMeans(A)); fwrite(s[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)], "results/livebench_scores.csv")
Z <- run(K, R, A); fwrite(Z[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], "results/livebench_links.csv"); print(Z, digits = 2); cat("mean scores: kept", mean(K), "removed", mean(R), "added", mean(A), "\n")
w <- function(m) Z[method == m][order(split)]; k <- w("kept questions"); a <- w("added questions read as removed"); e <- w("rerun 10, points: equipercentile")
ok2 <- function(x) if (all(x)) "PASS" else "FAIL"
cat("F1 kept questions within 4 points on both splits:", ok2(k$group_rmse <= 4), "\nF2 closer than reading the added part as the removed part, on both:", ok2(k$group_rmse < a$group_rmse), "\nF3 recipe within 4 points on both:", ok2(e$group_rmse <= 4), "\n")
