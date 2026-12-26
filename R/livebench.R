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
J <- JJ <- J[!is.na(part)]; ok <- J[, .N, by = question_id][N == nrow(M), question_id]; cat("questions answered by all 38 models:\n"); cov <- unique(J[, .(question_id, task, part)])[, .(questions = .N, used = sum(question_id %in% ok)), by = .(part, task)]; print(cov); fwrite(cov, "results/livebench_coverage.csv")
J <- J[question_id %in% ok]; g <- function(p) { m <- as.matrix(dcast(J[part == p], model ~ question_id, value.var = "score"), rownames = "model"); m <- m[M$model, ]; stopifnot(!anyNA(m), m >= 0, m <= 1); unname(m) }
K <- g("kept"); R <- g("removed"); A <- g("added"); s <- data.table(M, kept = 100 * rowMeans(K), removed = 100 * rowMeans(R), added = 100 * rowMeans(A)); fwrite(s[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)], "results/livebench_scores.csv")
Z <- run(K, R, A); fwrite(Z[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], "results/livebench_links.csv"); print(Z, digits = 2); cat("mean scores: kept", mean(K), "removed", mean(R), "added", mean(A), "\n")
w <- function(m) Z[method == m][order(split)]; k <- w("kept questions"); a <- w("added questions read as removed"); e <- w("rerun 10, points: equipercentile")
ok2 <- function(x) if (all(x)) "PASS" else "FAIL"
cat("F1 kept questions within 4 points on both splits:", ok2(k$group_rmse <= 4), "\nF2 closer than reading the added part as the removed part, on both:", ok2(k$group_rmse < a$group_rmse), "\nF3 recipe within 4 points on both:", ok2(e$group_rmse <= 4), "\n")
# Exploratory, after the frozen result: why was it off?
if ("why" %in% commandArgs(TRUE)) {
  t <- unique(J[part == "kept", .(question_id, task)]); t <- t[match(sort(unique(J[part == "kept", question_id])), question_id), task]; code <- t %in% c("LCB_generation", "coding_completion"); rt <- unique(J[part == "removed", .(question_id, task)])[order(question_id), task]
  one <- function(what, K, R, A) run(K, R, A)[method %in% c("kept questions", "rerun 10, points: equipercentile"), .(check = what, split, method, group_rmse, group_mean, model_rmse)]
  M0 <- M; h <- which(!code); set.seed(5); half <- sample(rep(1:2, length.out = ncol(K))); part <- function(k) K[, k, drop = FALSE]
  W <- rbind(one("as frozen", K, R, A), one("kept language questions only", part(!code), R, A), one("kept coding questions only", part(code), R, A), one("target: removed connections only", K, R[, rt == "connections"], A), one("target: half of the kept questions, linked through the other half", part(half == 1), part(half == 2), A),
             one("target: kept coding, linked through kept language", part(!code), part(code), A), { i <- !grepl("^o1", M0$model); M <<- M0[i]; z <- one("without the two o1 models", K[i, ], R[i, ], A[i, ]); M <<- M0; z })
  fwrite(W[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)], "results/livebench_why.csv"); options(width = 200); print(W[method == "kept questions"], digits = 2)
  c0 <- function(a, b) round(cor(qlogis(pmin(rowMeans(a), .97)), qlogis(pmin(rowMeans(b), .97))), 2); cat("correlations of model scores: kept coding - kept language", c0(part(code), part(!code)), "; kept - removed", c0(K, R), "; removed connections - added connections", c0(R[, rt == "connections"], A), "; two halves of kept", c0(part(half == 1), part(half == 2)), "\n")
  # More divisions of families, and the 37 models that also answered the paraphrase questions.
  seeds <- rbindlist(lapply(1:3, function(z) run(K, R, A, 200L, 2L, z)[split == "family" & method %in% c("kept questions", "rerun 10, points: equipercentile"), .(check = paste("other divisions", z), split, method, group_rmse, group_mean, model_rmse)]))
  M <<- M0[model != "command-r-03-2024"]; J2 <- JJ[model %in% M$model]; ok <- J2[, .N, by = question_id][N == nrow(M), question_id]; J2 <- J2[question_id %in% ok]
  g2 <- function(p) { m <- as.matrix(dcast(J2[part == p], model ~ question_id, value.var = "score"), rownames = "model"); unname(m[M$model, ]) }; A2 <- g2("added")
  p37 <- run(g2("kept"), g2("removed"), A2)[method %in% c("kept questions", "rerun 10, points: equipercentile"), .(check = paste("37 models,", ncol(A2), "added questions"), split, method, group_rmse, group_mean, model_rmse)]; M <<- M0
  W <- rbind(W, seeds, p37); fwrite(W[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)], "results/livebench_why.csv"); print(W[grepl("other|37", check)], digits = 2)
}
