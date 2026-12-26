# Exploratory: rerun links compared fairly, in both pairs. k old models are rerun on the new version.
#   shift: one constant in logits. slope: mean and spread in logits (mean-sigma), slope held to 0.5-2.
#   line: straight line between total scores. Also anchors: all kept, unchanged only (pair 1).
# Scored in points of the old version: group mean, one model, and order of old/new pairs.
# Output: results/explore_fair_reruns.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 8e9)
rms <- function(x) sqrt(mean(x^2))
# X1, X2: old and new version; b2i: questions of X2 to average per anchor (matrix, one row per anchor)
one <- function(X1, X2, old, new, a1, a2, U, reps, ks, edge) {
  A <- rasch(X1[old, ], edge = edge); N <- rasch(X2[new, ], edge = edge); s1 <- 100 * rowMeans(X1); s2 <- 100 * rowMeans(X2)
  add <- sum(is.na(A$b) & colSums(X1[old, ]) > 0); tb <- table(A$b); curve <- function(t) 100 * (drop(plogis(outer(t, as.numeric(names(tb)), "-")) %*% as.numeric(tb)) + add) / ncol(X1)
  real <- s1[new]; to <- ability(X2[old, ], N$b); D0 <- outer(real, s1[old], "-"); near <- abs(D0) < 2 & D0 != 0; far <- D0 != 0
  sc <- function(m, k, p) { e <- outer(p, s1[old], "-"); data.table(method = m, k, group = mean(p) - mean(real), model = rms(p - real), order_all = mean(sign(e[far]) == sign(D0[far])), order_near = mean(sign(e[near]) == sign(D0[near]))) }
  bo <- A$b[a1]; bn <- rowMeans(matrix(N$b[a2], length(a1))); ok <- !is.na(bo) & !is.na(bn)
  out <- list(sc("anchors: all kept", 0, curve(N$theta + link(bo[ok], bn[ok], "SL")[["B"]])))
  if (length(U)) { u <- ok & seq_along(a1) %in% U; out <- c(out, list(sc("anchors: unchanged only", 0, curve(N$theta + link(bo[u], bn[u], "SL")[["B"]])))) }
  for (k in ks) for (r in seq_len(reps)) { i <- sample(length(old), k); x <- to[i]; y <- A$theta[i]
    b <- pmin(pmax(sd(y) / sd(x), .5), 2); l <- lm.fit(cbind(1, s2[old][i]), s1[old][i])$coefficients; if (anyNA(l)) l <- c(mean(s1[old][i]), 0)
    out <- c(out, list(sc("rerun: shift", k, curve(N$theta + mean(y - x))), sc("rerun: slope", k, curve(mean(y) + b * (N$theta - mean(x)))), sc("rerun: line", k, l[1] + l[2] * s2[new]))) }
  rbindlist(out)
}
run <- function(name, X1, X2, date, mod, fam, a1, a2, U, edge) {
  n <- length(mod); o <- which(split_date(date, mod)); set.seed(20261226)
  S <- c(list(list("date", o, setdiff(1:n, o))), lapply(1:40, function(i) { z <- split_families(fam); list("family", which(z), which(!z)) }))
  R <- rbindlist(future_lapply(S, function(s) one(X1, X2, s[[2]], s[[3]], a1, a2, U, if (s[[1]] == "date") 200 else 10, c(3, 5, 10), edge)[, split := s[[1]]], future.seed = 1L))
  R[, .(pair = name, group_rmse = rms(group), group_mean = mean(group), model_rmse = rms(model), order_all = mean(order_all), order_near = mean(order_near)), by = .(split, method, k)]
}
D <- readRDS("data/derived/pair.rds"); M <- D$models; w <- which(M$main_set)
Z1 <- run("MMLU to MMLU-Pro", D$X1[w, ], D$X2[w, ], M$hub_date[w], M$model[w], M$family[w], D$map$i1, D$map$i2, which(D$map$group == "U"), FALSE)
d <- fread("data/runs/pair2/direct.csv"); u <- fread("results/pair2_accuracy_direct.csv")[used == TRUE][order(model)]; d <- d[model %in% u$model]
X <- as.matrix(dcast(d, model ~ id, value.var = "correct")[, -1]); stopifnot(!anyNA(X)); p <- sub(":.*", "", colnames(X)); c1 <- grep("original1", colnames(X)); cc <- grep("copy", colnames(X)); pr <- p[c1]
a2 <- t(sapply(pr, function(q) which(p[cc] == q)))
Z2 <- run("GSM8K to GSM-Symbolic, direct", X[, c1], X[, cc], u$listed, u$model, u$family, 1:100, a2, NULL, TRUE)
Z <- rbind(Z1, Z2)[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)]; setcolorder(Z, "pair"); fwrite(Z, "results/explore_fair_reruns.csv"); print(Z[k %in% c(0, 10)], nrows = 60)
