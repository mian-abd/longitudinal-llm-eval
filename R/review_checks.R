# Checks asked for by the second critical review (2026-12-26). All exploratory.
#   Rscript R/review_checks.R screens    other ways to drop anchors, with nothing, little and most changed -> results/review_screens.csv
#   Rscript R/review_checks.R recipe     how firm is the result on the unseen models?                      -> results/review_recipe.csv
#   Rscript R/review_checks.R modern     study D: is the shift robust, and are unchanged questions favoured? -> results/review_modern*.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 7); options(future.globals.maxSize = 8e9); rms <- function(x) sqrt(mean(x^2))
rd <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)]; WHAT <- commandArgs(TRUE)[1]; if (WHAT != "modern") P <- readRDS("data/derived/pair.rds")
if (WHAT == "screens") {
  w <- which(P$models$main_set); M <- P$models[w]; f <- M$family; map <- fread("results/redux_map.csv")
  X1 <- P$X1[w, map$row_idx + 1L]; keep <- which(map$use != ""); X2 <- X1[, keep]; re <- which(map$use[keep] == "rekeyed")
  for (i in seq_along(w)) { a <- fread(sprintf("data/runs/mmlu/%s__%s.csv.gz", gsub("/", "__", M$model[i]), M$run1[i]), select = "pred")$pred[map$row_idx[keep[re]] + 1L]; X2[i, re] <- as.integer(a == map$redux_key[keep[re]]) }
  same <- X1[, map$use == "same"]; J <- seq_len(ncol(same))
  sets <- list("nothing changed" = list(same, same, J, J), "MMLU to Redux, 2% changed" = list(X1, X2, keep, seq_along(keep)), "MMLU to MMLU-Pro, 94% changed" = list(P$X1[w, ], P$X2[w, ], P$map$i1, P$map$i2)); rm(P)
  iter <- function(d, cut, passes = 50) { k <- !is.na(d); for (i in seq_len(passes)) { k2 <- !is.na(d) & abs(d - median(d[k])) < cut * mad(d[k]); if (identical(k, k2)) break; k <- k2 }; k }
  # Mantel-Haenszel: old models on the old form against new models on the new form, matched on their score on the kept questions.
  mantel <- function(a, b) { t <- c(rowSums(a), rowSums(b)); s <- cut(rank(t, ties.method = "first"), 5, labels = FALSE); so <- s[seq_len(nrow(a))]; sn <- s[-seq_len(nrow(a))]; u <- v <- 0
    for (h in 1:5) { i <- so == h; j <- sn == h; if (any(i) && any(j)) { n <- sum(i) + sum(j); r1 <- colSums(a[i, , drop = FALSE]); r2 <- colSums(b[j, , drop = FALSE]); u <- u + r1 * (sum(j) - r2) / n; v <- v + r2 * (sum(i) - r1) / n } }
    abs(log((u + .25) / (v + .25))) < .64 }                      # the usual limit for a negligible difference
  one <- function(s, o) { A <- rasch(s[[1]][o, ]); N <- rasch(s[[2]][!o, ]); g <- mean(ability(s[[1]][!o, ], A$b)); bo <- A$b[s[[3]]]; bn <- N$b[s[[4]]]; d <- bn - bo; ok <- !is.na(d); mh <- ok & mantel(s[[1]][o, s[[3]]], s[[2]][!o, s[[4]]])
    K <- list("all kept" = ok, "1.645 robust SD, repeated (our rule)" = iter(d, 1.645), "1.645 robust SD, once" = iter(d, 1.645, 1), "2.7 robust SD, repeated" = iter(d, 2.7), "Mantel-Haenszel" = mh)
    data.table(method = names(K), error = vapply(K, function(k) link(bo[k], bn[k], "SL")[["B"]] - g, 0), left = vapply(K, function(k) sum(k) / sum(ok), 0)) }
  set.seed(20261231); S <- c(list(split_date(M$hub_date, M$model)), lapply(1:100, function(i) split_families(f)))
  R <- rbindlist(lapply(names(sets), function(z) rbindlist(future_lapply(seq_along(S), function(i) one(sets[[z]], S[[i]])[, id := i]))[, data := z]))
  Z <- R[, .(date_error = error[id == 1], family_rmse = rms(error[id > 1]), family_mean = mean(error[id > 1]), share_kept = mean(left[id > 1])), by = .(data, method)]; fwrite(rd(Z), "results/review_screens.csv"); print(rd(Z))
} else if (WHAT == "recipe") {
  D <- readRDS("data/derived/template.rds"); M <- D$models; X1 <- D$X1; X2 <- D$X2; dev <- P$X1[P$models$main_set, ]; dm <- P$models[main_set == TRUE]
  # Nearest development model: correlation of right and wrong answers on MMLU.
  z <- function(X) { X <- X - rowMeans(X); X / sqrt(rowSums(X^2)) }; near <- apply(tcrossprod(z(X1), z(dev)), 1, max); cat("nearest development model, correlation:\n"); print(quantile(near, c(0, .25, .5, .75, .9, 1)), digits = 2); cat(sum(M$family %in% dm$family), "of", nrow(M), "belong to a development family;", sum(near > .9), "above 0.9\n")
  run <- function(w, reps = 6L) { fam <- M$family[w]; o <- which(split_date(M$hub_date[w], M$model[w])); set.seed(20261230)
    S <- c(rep(list(list("date", o, setdiff(seq_along(w), o), 60)), 7), lapply(1:200, function(i) { q <- split_families(fam); list("family", which(q), which(!q), reps) }))
    R <- rbindlist(future_lapply(seq_along(S), function(i) { s <- S[[i]]; Q <- prepare(X1[w, ], X2[w, ], s[[2]], s[[3]], fam, D$map$i1, D$map$i2, which(D$map$group == "U"), FALSE, c(10.5, 25)); so <- Q$s1[Q$old]
      e <- rbindlist(lapply(seq_len(s[[4]]), function(r) { b <- bridges(Q, pick_models(10, "families", so, Q$fam), sample(Q$J2, 300))[c("points: equipercentile", "points: shift")]; data.table(method = names(b), do.call(rbind, lapply(b, score, P = Q))) }))
      rbind(e, data.table(method = "unchanged questions", t(score(Q, anchor_bridges(Q)[["anchors: unchanged only"]]))))[, `:=`(split = s[[1]], id = i)] }, future.seed = 20261230L))
    a <- dcast(R[, .(group = rms(group), model = rms(model), near = mean(order_near, na.rm = TRUE)), by = .(split, method)], split ~ method, value.var = c("group", "model", "near")); a[, models := length(w)]; a }
  all <- seq_len(nrow(M)); fams <- M[, .N, by = family][N >= 5, family]
  V <- c(list("all unseen models" = all, "none above 0.9 with a development model" = which(near <= .9), "none above 0.8" = which(near <= .8), "without the two collapsed runs" = which(!(M$mmlu > 55 & M$mmlu_pro < 12))), setNames(lapply(fams, function(g) which(M$family != g)), paste("without family", fams)))
  R <- rbindlist(lapply(names(V), function(v) run(V[[v]])[, check := v])); setcolorder(R, c("check", "models")); fwrite(rd(R), "results/review_recipe.csv"); options(width = 220); print(rd(R)[order(split)], nrows = 60)
}
if (WHAT == "modern") {
  D <- readRDS("data/derived/modern.rds"); X1 <- D$X1; X2 <- D$X2; M <- D$models; f <- M$family; isU <- D$questions$group == "U"; J <- ncol(X1); n <- nrow(X1); old <- split_date(M$listed, M$model); fs <- unique(f)
  shift <- function(X1, X2, z = isU, w = rep(1, nrow(X1))) { J <- ncol(X1); b <- rasch(cbind(X1, X2), w, edge = TRUE)$b; s <- b[J + seq_len(J)] - b[seq_len(J)]; mean(s[!z]) - mean(s[z]) }
  # a. The frozen script lost resamples in which the outlier screen failed. The two results that matter, from all resamples.
  B <- do.call(rbind, future_lapply(1:1000, function(i) { w <- tabulate(sample(length(fs), replace = TRUE), length(fs))[match(f, fs)]; q <- c(sample(which(!isU), replace = TRUE), sample(which(isU), replace = TRUE))
    c(shift(X1[, q], X2[, q], isU[q], w), tryCatch({ A <- rasch(X1[old, q], w[old], edge = TRUE); N <- rasch(X2[!old, q], w[!old], edge = TRUE); link(A$b, N$b, "SL")[["B"]] - sum(w[!old] * ability(X1[!old, q], A$b)) / sum(w[!old]) }, error = function(e) NA)) }, future.seed = 5L))
  row <- function(what, v, lo = NA, hi = NA, m = n, q = J) data.table(what, estimate = v, low = lo, high = hi, models = m, questions = q); ci <- function(x) quantile(x, c(.025, .975), na.rm = TRUE)
  A <- rasch(X1[old, ], edge = TRUE); N <- rasch(X2[!old, ], edge = TRUE); e <- link(A$b, N$b, "SL")[["B"]] - mean(ability(X1[!old, ], A$b))
  no <- fread("results/modern_accuracy.csv")[match(M$model, model), no_letter]; r <- fread("data/runs/modern.csv")[model %in% M$model]; miss <- r[, mean(is.na(letter) | letter == ""), by = .(q = sub(":.*", "", id))]; q <- miss$V1[match(as.character(D$questions$pro_id), miss$q)] <= .02
  L <- vapply(fs, function(x) shift(X1[f != x, ], X2[f != x, ]), 0)
  # b. The same fit on simulated answers with a true shift of 1: does the size of the group of models bias it?
  th <- rasch(cbind(X1, X2), edge = TRUE)$theta
  sim <- function(i) mean(unlist(future_lapply(1:18, function(z) { b <- rnorm(J, -.6, 2.1); d <- ifelse(isU, 0, 1 + rnorm(J, 0, 1.5)); g <- function(b) matrix(as.integer(runif(length(i) * J) < plogis(outer(th[i], b, "-"))), length(i)); shift(g(b), g(b + d)) }, future.seed = 7L)))
  hi <- which(100 * rowMeans(X1[, !isU]) >= 81); lo <- which(100 * rowMeans(X1[, !isU]) < 70)
  Z <- rbind(row("shift, every resample", shift(X1, X2), ci(B[, 1])[1], ci(B[, 1])[2]), row("link error, all kept, every resample", e, ci(B[, 2])[1], ci(B[, 2])[2]), row("shift, any one family left out: lowest and highest", NA, min(L), max(L)),
             row("shift, models with under 3% replies without a letter", shift(X1[no < .03, ], X2[no < .03, ]), m = sum(no < .03)), row("shift, questions with at most 2% replies without a letter", shift(X1[, q], X2[, q], isU[q]), q = sum(q)),
             row("shift, 4-option score under 70%", shift(X1[lo, ], X2[lo, ]), m = length(lo)), row("shift, 4-option score 81% or more", shift(X1[hi, ], X2[hi, ]), m = length(hi)),
             row("simulated, true shift 1, all models", sim(seq_len(n))), row("simulated, true shift 1, 81% or more", sim(hi), m = length(hi)), row("simulated, true shift 1, under 70%", sim(lo), m = length(lo)))
  fwrite(rd(Z), "results/review_modern.csv"); print(Z, digits = 3)
  # c. The unchanged questions are a third of the old test they predict. Here the target is the score on the other two thirds only.
  S <- c(list(old), lapply(1:100, function(i) { set.seed(900 + i); split_families(f) }))
  R <- rbindlist(future_lapply(seq_along(S), function(z) { o <- which(S[[z]]); P <- prepare(X1, X2, o, which(!S[[z]]), f, seq_len(J), seq_len(J), which(isU), TRUE, c(15, 25)); bO <- P$A$b[!isU]
    P$s1 <- 100 * rowMeans(X1[, !isU]); P$real <- P$s1[P$new]; P$D0 <- outer(P$real, P$s1[o], "-"); P$curve <- function(t) 100 * rowMeans(plogis(outer(t, bO, "-")))
    rbindlist(c(lapply(if (z == 1) 1:100 else 1:3, function(i) { b <- bridges(P, pick_models(10, "families", P$s1[o], P$fam), sample(J, 300)); data.table(method = names(b), do.call(rbind, lapply(b, score, P = P))) }),
      list({ b <- anchor_bridges(P); data.table(method = names(b), do.call(rbind, lapply(b, score, P = P))) })))[, split := if (z == 1) "date" else "family"] }, future.seed = 8L))
  R <- R[, .(group_rmse = rms(group), model_rmse = rms(model), order_near = mean(order_near, na.rm = TRUE)), by = .(split, method)][order(split, group_rmse)]; fwrite(rd(R), "results/review_modern_target.csv"); print(R, digits = 2)
  # d. Is the shift as large as in the other sets? Three estimates of O minus U, the same way in each set (asked for by the third review).
  # paired: log odds of losing against gaining a question between forms; points: drop in points; logits of scores: averaged over models.
  size <- function(A, B, z, fam, keep) { g <- function(w, q) { a <- function(X, k) colSums(w * t(X[, q][, k])) ; o <- !z[q]
      pr <- function(k) { x <- A[, q][, k]; y <- B[, q][, k]; log(sum(w * rowSums(x == 1 & y == 0)) / sum(w * rowSums(x == 0 & y == 1))) }
      lg <- function(k) { x <- rowMeans(A[, q][, k]); y <- rowMeans(B[, q][, k]); sum(w * (qlogis(pmin(pmax(x, .01), .99)) - qlogis(pmin(pmax(y, .01), .99)))) / sum(w) }; dp <- function(k) 100 * sum(w * (rowMeans(A[, q][, k]) - rowMeans(B[, q][, k]))) / sum(w)
      c("paired log odds" = pr(o) - pr(!o), "logits of scores" = lg(o) - lg(!o), "points" = dp(o) - dp(!o)) }
    fs <- unique(fam); R <- do.call(rbind, future_lapply(1:500, function(i) { w <- tabulate(sample(length(fs), replace = TRUE), length(fs))[match(fam, fs)]; g(w, c(sample(which(!z), replace = TRUE), sample(which(z), replace = TRUE))) }, future.seed = 9L))
    e <- g(rep(1, nrow(A)), seq_along(z)); data.table(set = keep, estimate = names(e), value = e, low = apply(R, 2, quantile, .025), high = apply(R, 2, quantile, .975)) }
  other <- function(f, main) { D <- readRDS(f); w <- if (main) which(D$models$main_set) else seq_len(nrow(D$models)); m <- which(D$map$group %in% c("O", "U")); list(D$X1[w, D$map$i1[m]], D$X2[w, D$map$i2[m]], D$map$group[m] == "U", D$models$family[w]) }
  a <- other("data/derived/pair.rds", TRUE); b <- other("data/derived/template.rds", FALSE)
  Y <- rbind(size(a[[1]], a[[2]], a[[3]], a[[4]], "development, 134 models"), size(b[[1]], b[[2]], b[[3]], b[[4]], "142 chat models"), size(X1, X2, isU, f, "42 hosted models")); fwrite(rd(Y), "results/review_modern_size.csv"); print(Y, digits = 2)
  # e. Unchanged questions against the recipe: how often is each closer, and does the difference survive resampling questions and models?
  err <- function(o, X1, X2, z, f) { P <- prepare(X1, X2, which(o), which(!o), f, seq_len(J), seq_len(J), which(z), TRUE, c(15, 25)); u <- score(P, anchor_bridges(P)[["anchors: unchanged only"]])[["group"]]
    r <- vapply(1:20, function(i) score(P, bridges(P, pick_models(10, "families", P$s1[P$old], P$fam), sample(J, 300))[["points: equipercentile"]])[["group"]], 0); c(unchanged = u, recipe = rms(r)) }
  V <- do.call(rbind, future_lapply(S[-1], function(o) err(o, X1, X2, isU, f), future.seed = 10L)); cat("family divisions where unchanged questions were closer:", sum(abs(V[, 1]) < V[, 2]), "of", nrow(V), "\n")
  G <- do.call(rbind, future_lapply(1:300, function(i) { q <- c(sample(which(!isU), replace = TRUE), sample(which(isU), replace = TRUE)); i1 <- c(sample(which(old), replace = TRUE), sample(which(!old), replace = TRUE)); tryCatch(err(old[i1], X1[i1, q], X2[i1, q], isU[q], f[i1]), error = function(e) c(NA, NA)) }, future.seed = 11L))
  cat("date split, models and questions resampled:", sum(!is.na(G[, 1])), "used\n"); print(round(apply(G, 2, function(x) c(rms = rms(x[!is.na(x)]), quantile(x, c(.025, .975), na.rm = TRUE))), 2)); cat("unchanged closer in", round(100 * mean(abs(G[, 1]) < G[, 2], na.rm = TRUE)), "%\n")
  fwrite(rd(data.table(split = rep(c("family divisions", "date, resampled"), c(nrow(V), nrow(G))), rbind(V, G))), "results/review_modern_duel.csv")
}
