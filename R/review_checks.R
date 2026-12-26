# Checks asked for by the second critical review (2026-12-26). All exploratory.
#   Rscript R/review_checks.R screens    other ways to drop anchors, with nothing, little and most changed -> results/review_screens.csv
#   Rscript R/review_checks.R recipe     how firm is the result on the unseen models?                      -> results/review_recipe.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 7); options(future.globals.maxSize = 8e9); rms <- function(x) sqrt(mean(x^2))
rd <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)]; WHAT <- commandArgs(TRUE)[1]; P <- readRDS("data/derived/pair.rds")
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
} else {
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
