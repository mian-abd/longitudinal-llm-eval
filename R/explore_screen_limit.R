# Exploratory, for planning: what share of changed anchors can a screen survive?
# Anchors: unchanged (U) and 10-option (O) questions mixed so that a known share is changed.
# Errors are taken relative to the link through U alone, so only the harm done by O shows.
# Output: results/explore_screen_limit.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); M <- D$models; rows <- which(M$main_set); f <- M$family[rows]; g <- D$map$group
mode_of <- function(x) { d <- density(x, n = 1024); d$x[which.max(d$y)] }
one <- function(old, new, reps) {
  bo <- rasch(D$X1[old, ])$b[D$map$i1]; bn <- rasch(D$X2[new, ])$b[D$map$i2]; ok <- !is.na(bo) & !is.na(bn)
  U <- which(ok & g == "U"); O <- which(ok & g == "O"); ref <- link(bo[U], bn[U], "SL")[["B"]]
  rbindlist(lapply(c(0, .05, .1, .2, .3, .4, .5, .6, .8), function(p) rbindlist(lapply(seq_len(reps), function(i) {
    n <- 300; k <- c(sample(U, round(n * (1 - p))), sample(O, round(n * p))); s <- bn[k] - bo[k]; z <- screen_shift(s)
    data.table(share = p, method = c("all anchors", "drop outliers", "median shift", "most common shift"), kept = c(n, sum(z), n, n),
      left = c(p, mean(g[k[z]] == "O"), p, p), error = c(link(bo[k], bn[k], "SL")[["B"]], link(bo[k][z], bn[k][z], "SL")[["B"]], -median(s), -mode_of(s)) - ref)
  }))))
}
o <- rows[split_date(M$hub_date[rows], M$model[rows])]; set.seed(20261226)
S <- c(list(list("date", o, setdiff(rows, o))), lapply(1:40, function(i) { z <- split_families(f); list("family", rows[z], rows[!z]) }))
R <- rbindlist(future_lapply(S, function(s) one(s[[2]], s[[3]], if (s[[1]] == "date") 100 else 5)[, split := s[[1]]], future.seed = 1L))
Z <- R[, .(mean_error = round(mean(error), 3), rmse = round(sqrt(mean(error^2)), 3), kept = round(mean(kept)), changed_left = round(mean(left), 2)), by = .(split, method, share)]
fwrite(Z, "results/explore_screen_limit.csv"); print(dcast(Z, split + method ~ share, value.var = "mean_error")); print(dcast(Z, split + method ~ share, value.var = "rmse")); print(Z[method == "drop outliers" & split == "date"])
