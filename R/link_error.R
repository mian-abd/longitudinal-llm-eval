# Q2 and Q3: how wrong is each link, and which fix works? Rules: notes/analysis_rules.md.
#   Rscript R/link_error.R simulate      made-up answers with a known truth, prints only
#   Rscript R/link_error.R SET PART      SET: main, all, cut40, same_precision, few_ties,
#                                        no_mistral, not_corrected, mmlu_derived
#                                        PART: date (point + intervals), floor (M6 intervals),
#                                        family, random
# Output: results/link_error_SET_PART.csv
source("R/link_methods.R")
suppressPackageStartupMessages({ library(future); library(future.apply) })
plan(multicore, workers = as.integer(Sys.getenv("WORKERS", "10"))); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); M <- D$models
if (file.exists("data/derived/rescored.rds")) { z <- readRDS("data/derived/rescored.rds"); D$Y <- z$Y; colnames(D$Y) <- D$map$pro_id[z$k] }
g1 <- rep(.25, 14042); g2 <- 1 / D$pro$n_options
a <- commandArgs(TRUE)
if (a[1] == "simulate") {
  D$Y <- NULL; set.seed(2); th <- qlogis(pmin(pmax((M$mmlu - 24) / 76, .02), .98))
  dr <- function(b, g) { P <- plogis(outer(th, b, "-")); G <- rep(g, each = nrow(M)); matrix(as.integer(runif(length(P)) < G + (1 - G) * P), nrow(P)) }
  b1 <- rnorm(14042, 0, 1.1); b2 <- rnorm(12032, .8, 1.1); r <- which(M$main_set); o <- r[split_date(M$hub_date[r], M$model[r])]; n <- setdiff(r, o)
  g <- D$map$group; for (case in c("O +0.5, U and P +0", "guessing only")) {
    b2[D$map$i2] <- b1[D$map$i1] + if (case == "guessing only") 0 else .5 * (g == "O")
    z <- if (case == "guessing only") list(g1, g2) else list(0 * g1, 0 * g2)
    D$X1 <- dr(b1, z[[1]]); D$X2 <- dr(b2, z[[2]])
    cat("\n", case, "\n"); print(link_all(D, o, n, g1 = if (case == "guessing only") g1, g2 = if (case == "guessing only") g2, draws = 50), digits = 2)
  }
  quit()
}
SET <- a[1]; PART <- a[2]
rows <- switch(SET, main = , not_corrected = , mmlu_derived = which(M$main_set), all = seq_len(nrow(M)), cut40 = which(M$mmlu >= 40),
  same_precision = which(M$main_set & M$dtype1 == M$dtype2), few_ties = which(M$main_set & M$ties <= 10),
  no_mistral = which(M$main_set & M$family != "mistral-7b"))
im <- fread("results/mmlu_pro_item_map.csv")
if (SET == "not_corrected") D$map <- D$map[!pro_id %in% im[answer_fixed == TRUE, pro_id]]
if (SET == "mmlu_derived") { k <- match(im$pro_id, D$pro$question_id); D$X2 <- D$X2[, k]; g2 <- g2[k]; D$map[, i2 := match(i2, k)] }
f <- M$family[rows]; u <- unique(f)
old <- rows[split_date(M$hub_date[rows], M$model[rows])]; new <- setdiff(rows, old)
dg <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 4) else v)]
out <- sprintf("results/link_error_%s_%s.csv", SET, PART)
resample <- function() { w <- rep(0, nrow(M)); w[rows] <- tabulate(sample(length(u), replace = TRUE), length(u))[match(f, u)]; w }
interval <- function(R) R[, .(low = quantile(error, .025, na.rm = TRUE), high = quantile(error, .975, na.rm = TRUE),
  points_low = quantile(points, .025, na.rm = TRUE), points_high = quantile(points, .975, na.rm = TRUE), resamples = sum(!is.na(error))), by = method]

if (PART == "date") {
  set.seed(20261225); e <- link_all(D, old, new)
  R <- rbindlist(future_lapply(1:1000, function(i) tryCatch(link_all(D, old, new, resample(), draws = 20L, reps = 0L), error = function(e) NULL),
                               future.seed = 20261225L), fill = TRUE)
  # C3: is the screen closer to the truth than random removal, resample by resample?
  R[, id := cumsum(method == "M0 raw score")]
  W <- dcast(R, id ~ method, value.var = "error")
  cmp <- rbindlist(lapply(list(c("M2 drop outliers", "M4 random, as many as M2"), c("M3 fit audit, broad", "M4 random, as many as M3 broad"),
    c("M3 fit audit, strict", "M4 random, as many as M3 strict")), function(p) { d <- abs(W[[p[1]]]) - abs(W[[p[2]]])
    data.table(screen = p[1], error_size_minus_random = abs(e[method == p[1], error]) - abs(e[method == p[2], error]), low = quantile(d, .025, na.rm = TRUE), high = quantile(d, .975, na.rm = TRUE)) }))
  e <- merge(e, interval(R), by = "method", all.x = TRUE, sort = FALSE)
  fwrite(dg(e), out); fwrite(dg(cmp), sub("_date", "_date_screens", out)); cat(SET, "old", length(old), "new", length(new), "\n")
  print(e[, .(method, anchors, error, low, high, rmse, points, rmse_points, flips)], digits = 2, nrows = 50); print(cmp, digits = 2)
} else if (PART == "floor") {
  N <- as.integer(if (is.na(a[3])) 1000 else a[3])
  one <- function(w) link_all(D, old, new, w, g1, g2, draws = 1L, reps = 0L)[method == "M6 guessing floor"]
  e <- one(rep(1, nrow(M)))
  R <- rbindlist(future_lapply(seq_len(N), function(i) tryCatch(one(resample()), error = function(e) NULL), future.seed = 20261225L), fill = TRUE)
  stopifnot(sum(!is.na(R$error)) > .98 * N)
  e <- merge(e, interval(R), by = "method"); e[, worst_change := max(R$change)]; fwrite(dg(e), out); print(e, digits = 3)
} else {
  R <- rbindlist(future_lapply(1:100, function(i) { s <- if (PART == "family") split_families(f) else seq_along(rows) %in% sample(length(rows), length(rows) %/% 2)
    link_all(D, rows[s], rows[!s], g1 = g1, g2 = g2, draws = 50L)[, split := i] }, future.seed = 20261225L), fill = TRUE)
  s <- R[, .(mean_error = mean(error, na.rm = TRUE), rmse = sqrt(mean(rmse^2, na.rm = TRUE)), low = quantile(error, .025, na.rm = TRUE), high = quantile(error, .975, na.rm = TRUE),
             mean_points = mean(points, na.rm = TRUE), rmse_points = sqrt(mean(rmse_points^2, na.rm = TRUE)), flips = mean(flips), worst_change = if (all(is.na(change))) NA_real_ else max(change, na.rm = TRUE), splits = sum(!is.na(error))), by = method]
  fwrite(dg(s), out); cat(SET, PART, "\n"); print(s, digits = 2, nrows = 50)
}
