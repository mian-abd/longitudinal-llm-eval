# Study A1 and A3 of plan v3, development data: which screens survive how many changed anchors, and does
# the share a screen drops give a warning? Errors are relative to the link through all unchanged questions.
# Output: results/anchor_grid.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); M <- D$models; rows <- which(M$main_set); f <- M$family[rows]; g <- D$map$group; rms <- function(x) sqrt(mean(x^2))
mode_of <- function(x) { d <- density(x, n = 1024); d$x[which.max(d$y)] }
half_most_alike <- function(s) { s <- sort(s); h <- length(s) %/% 2; i <- which.min(s[seq_len(length(s) - h)] - 0 + (s[seq_len(length(s) - h) + h] - 2 * s[seq_len(length(s) - h)])); mean(s[i:(i + h)]) }   # shortest half
two_groups <- function(s) {                                  # two normal groups; the group that moved least is taken as unchanged
  m <- quantile(s, c(.2, .8)); v <- rep(var(s) / 2, 2); p <- c(.5, .5)
  for (i in 1:200) { l <- cbind(p[1] * dnorm(s, m[1], sqrt(v[1])), p[2] * dnorm(s, m[2], sqrt(v[2]))) + 1e-300; r <- l / rowSums(l); m1 <- colSums(r * s) / colSums(r)
    v <- pmax(colSums(r * cbind((s - m1[1])^2, (s - m1[2])^2)) / colSums(r), .02); p <- colMeans(r); if (max(abs(m1 - m)) < 1e-5) break; m <- m1 }
  min(m1)
}
one <- function(old, new, reps) {
  bo <- rasch(D$X1[old, ])$b[D$map$i1]; bn <- rasch(D$X2[new, ])$b[D$map$i2]; ok <- !is.na(bo) & !is.na(bn); U <- which(ok & g == "U"); ref <- link(bo[U], bn[U], "SL")[["B"]]
  C <- CJ(n = c(50, 100, 300), share = c(0, .05, .1, .15, .2, .3, .4, .5, .6, .8, 1), type = c("O", "P")); out <- list()
  for (z in seq_len(nrow(C))) for (r in seq_len(reps)) {
    n <- C$n[z]; c1 <- round(n * C$share[z]); k <- c(sample(U, n - c1), sample(which(ok & g == C$type[z]), c1)); s <- bn[k] - bo[k]; q <- screen_shift(s); if (anyNA(q) || sum(q) < 5) q <- rep(TRUE, n)   # ties can leave nothing
    out[[length(out) + 1]] <- data.table(C[z], method = c("all anchors", "drop outliers", "median move", "trimmed 20%", "shortest half", "most common move", "two groups"),
      error = c(link(bo[k], bn[k], "SL")[["B"]], link(bo[k][q], bn[k][q], "SL")[["B"]], -median(s), -mean(s, trim = .2), -half_most_alike(s), -mode_of(s), -two_groups(s)) - ref, dropped = mean(!q), spread = mad(s)) }
  rbindlist(out)
}
o <- rows[split_date(M$hub_date[rows], M$model[rows])]; set.seed(20261226)
S <- c(rep(list(list("date", o, setdiff(rows, o))), 9), lapply(1:99, function(i) { z <- split_families(f); list("family", rows[z], rows[!z]) }))
R <- rbindlist(future_lapply(S, function(s) one(s[[2]], s[[3]], if (s[[1]] == "date") 25 else 4)[, split := s[[1]]], future.seed = 1L))
Z <- R[, .(mean_error = mean(error), rmse = rms(error), dropped = mean(dropped), dropped_p90 = quantile(dropped, .9), spread = mean(spread)), by = .(split, type, n, share, method)][, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)]
fwrite(Z, "results/anchor_grid.csv"); for (t in c("O", "P")) { cat("type", t, "300 anchors\n"); print(dcast(Z[type == t & n == 300], split + method ~ share, value.var = "rmse"), nrows = 40) }
cat("fewer anchors, type O, family\n"); print(dcast(Z[type == "O" & split == "family" & share %in% c(0, .1, .2, .5) & method %in% c("all anchors", "drop outliers", "trimmed 20%")], method + n ~ share, value.var = "rmse"))
cat("warning sign: share dropped by the outlier screen\n"); print(dcast(Z[method == "drop outliers" & n == 300], split + type ~ share, value.var = "dropped"))
