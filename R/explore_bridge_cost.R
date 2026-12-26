# Exploratory, for planning: how small can the bridge between MMLU and MMLU-Pro be?
#   k old models rerun on a random q MMLU-Pro questions, or only u unchanged questions as anchors.
# Error 1: mean MMLU score of the new group (points). Error 2: typical error for one new model.
# Output: results/explore_bridge_cost.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); M <- D$models; rows <- which(M$main_set); f <- M$family[rows]; J1 <- ncol(D$X1); J2 <- ncol(D$X2)
s1 <- 100 * rowMeans(D$X1); s2 <- 100 * rowMeans(D$X2); U <- which(D$map$group == "U")
rms <- function(x) sqrt(mean(x^2))
one <- function(old, new, reps) {
  A <- rasch(D$X1[old, ]); N <- rasch(D$X2[new, ]); b <- A$b[!is.na(A$b)]; add <- sum(is.na(A$b) & colSums(D$X1[old, ]) > 0)
  tb <- table(b); curve <- function(t) 100 * (drop(plogis(outer(t, as.numeric(names(tb)), "-")) %*% as.numeric(tb)) + add) / J1
  real <- s1[new]; e <- function(p) c(mean(p) - mean(real), rms(p - real))
  bo <- A$b[D$map$i1]; bn <- N$b[D$map$i2]; out <- list(); q_new <- N$theta
  R <- expand.grid(k = c(2, 3, 5, 10, 20), q = c(100, 300, 1000, J2), pick = c("random", "spread"), stringsAsFactors = FALSE)
  o <- order(s1[old])
  for (r in seq_len(nrow(R))) for (i in seq_len(reps)) {
    k <- R$k[r]; j <- sample(J2, R$q[r])
    a <- if (R$pick[r] == "random") sample(length(old), k) else o[vapply(split(seq_along(o), cut(seq_along(o), k, labels = FALSE)), function(z) z[sample(length(z), 1)], 0L)]
    t <- 100 * rowMeans(D$X2[old[a], j, drop = FALSE]); l <- lm.fit(cbind(1, t), s1[old][a])$coefficients; if (anyNA(l)) l <- c(mean(s1[old][a]), 0)
    v <- 100 * rowMeans(D$X2[new, j, drop = FALSE]); jj <- j[!is.na(N$b[j])]
    X <- D$X2[old[a], jj, drop = FALSE]; to <- ability(X, N$b[jj]); B <- mean(A$theta[a] - to)
    out[[length(out) + 1]] <- data.table(R[r, ], method = c("line", "shift"), rbind(e(l[1] + l[2] * v), e(curve(q_new + B))))
  }
  ok <- U[!is.na(bo[U]) & !is.na(bn[U])]
  for (u in c(10, 25, 50, 100, 200, length(ok))) for (i in seq_len(if (u == length(ok)) 1 else reps)) {
    z <- sample(ok, u); out[[length(out) + 1]] <- data.table(k = 0, q = u, pick = "random", method = "unchanged anchors", t(e(curve(q_new + link(bo[z], bn[z], "SL")[["B"]]))))
  }
  x <- rbindlist(out); setnames(x, c("V1", "V2"), c("group", "model")); x
}
o <- rows[split_date(M$hub_date[rows], M$model[rows])]; set.seed(20261226)
S <- c(list(list("date", o, setdiff(rows, o))), lapply(1:40, function(i) { z <- split_families(f); list("family", rows[z], rows[!z]) }))
R <- rbindlist(future_lapply(S, function(s) one(s[[2]], s[[3]], if (s[[1]] == "date") 100 else 5)[, split := s[[1]]], future.seed = 1L))
Z <- R[, .(group_rmse = round(rms(group), 2), group_p90 = round(quantile(abs(group), .9), 2), model_rmse = round(rms(model), 2), runs = .N), by = .(split, method, pick, k, q)]
fwrite(Z, "results/explore_bridge_cost.csv")
print(dcast(Z[method %in% c("line", "shift") & k > 0], split + method + pick + k ~ q, value.var = "group_rmse"), nrows = 60)
print(Z[k == 0]); print(Z[k > 0 & q == J2 & k %in% c(3, 10)])
