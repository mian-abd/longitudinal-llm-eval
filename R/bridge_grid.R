# Study B of plan v3, development data: which bridge is cheapest and safest?
#   Rscript R/bridge_grid.R mmlu|gsm     Output: results/bridge_grid_SET.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9)
SET <- commandArgs(TRUE)[1]; rms <- function(x) sqrt(mean(x^2))
if (SET == "mmlu") {
  D <- readRDS("data/derived/pair.rds"); M <- D$models; w <- which(M$main_set); X1 <- D$X1[w, ]; X2 <- D$X2[w, ]; date <- M$hub_date[w]; mod <- M$model[w]; fam <- M$family[w]
  a1 <- D$map$i1; a2 <- D$map$i2; U <- which(D$map$group == "U"); edge <- FALSE; low <- c(10.5, 25); qs <- c(50, 100, 300, 1000, ncol(X2))
} else {
  d <- fread("data/runs/pair2/direct.csv"); u <- fread("results/pair2_accuracy_direct.csv")[used == TRUE][order(model)]; X <- as.matrix(dcast(d[model %in% u$model], model ~ id, value.var = "correct")[, -1]); stopifnot(!anyNA(X))
  p <- sub(":.*", "", colnames(X)); c1 <- grep("original1", colnames(X)); cc <- grep("copy", colnames(X)); X1 <- X[, c1]; X2 <- X[, cc]; date <- u$listed; mod <- u$model; fam <- u$family
  a1 <- 1:100; a2 <- t(sapply(p[c1], function(z) which(p[cc] == z))); U <- integer(0); edge <- TRUE; low <- c(0, 0); qs <- c(50, 100, 300, 500)
}
G <- CJ(k = c(2L, 3L, 5L, 10L, 15L), q = qs, pick = c("random", "spread", "families"))
o <- which(split_date(date, mod)); set.seed(20261226)
S <- c(rep(list(list("date", o, setdiff(seq_along(mod), o), 25)), 8), lapply(1:100, function(i) { z <- split_families(fam); list("family", which(z), which(!z), 3) }))
R <- rbindlist(future_lapply(S, function(s) {
  P <- prepare(X1, X2, s[[2]], s[[3]], fam, a1, a2, U, edge, low); out <- list(); so <- P$s1[P$old]
  for (r in seq_len(s[[4]])) {
    for (g in seq_len(nrow(G))) { b <- bridges(P, pick_models(G$k[g], G$pick[g], so, P$fam), if (G$q[g] == P$J2) seq_len(P$J2) else sample(P$J2, G$q[g]))
      out[[length(out) + 1]] <- data.table(G[g], method = names(b), do.call(rbind, lapply(b, score, P = P))) }
    for (n in c(25, 50, 100, 200, Inf)) if (length(P$U)) { b <- anchor_bridges(P, n); out[[length(out) + 1]] <- data.table(k = 0L, q = n, pick = "", method = names(b), do.call(rbind, lapply(b, score, P = P))) }
    b <- anchor_bridges(P)[1]; out[[length(out) + 1]] <- data.table(k = 0L, q = NA, pick = "", method = names(b), do.call(rbind, lapply(b, score, P = P)))
  }
  rbindlist(out)[, split := s[[1]]]
}, future.seed = 20261226L))
Z <- R[, .(group_rmse = rms(group), group_p90 = quantile(abs(group), .9), model_rmse = rms(model), order_all = mean(order_all), order_near = mean(order_near, na.rm = TRUE), draws = .N), by = .(split, method, pick, k, q)][, answers := k * q]
Z <- Z[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)]; fwrite(Z, sprintf("results/bridge_grid_%s.csv", SET))
sh <- function(v, f) print(dcast(Z[eval(f)], method ~ split + k, value.var = v), nrows = 60)
cat("\n", SET, "group error, 300 questions, spread\n"); sh("group_rmse", quote(q == 300 & pick == "spread")); cat("one model\n"); sh("model_rmse", quote(q == 300 & pick == "spread")); cat("near pairs\n"); sh("order_near", quote(q == 300 & pick == "spread"))
cat("anchors\n"); print(Z[k == 0]); cat("how models are picked, logits: slope pulled\n"); print(dcast(Z[method == "logits: slope, pulled to 1" & q == 300], split + pick ~ k, value.var = "group_rmse"))
