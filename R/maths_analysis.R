# Study G: when do kept questions link two versions? Maths problems kept as they were, changed, asked differently, or used for another skill.
# Rules: notes/analysis_rules_v5.md, part 2.   Rscript R/maths_analysis.R simulate|test   Output: results/design_maths.csv; results/maths_links.csv, maths_shift.csv, maths_accuracy.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 4e9)
MODE <- commandArgs(TRUE)[1]; stopifnot(MODE %in% c("simulate", "test")); rms <- function(x) sqrt(mean(x^2)); LIMIT <- 2.5
CASES <- c("unchanged", "simple change", "hard change", "asked for the answer only", "general questions, linked by general questions", "general questions, linked by maths")
# Version 1 = kept K1 + removed R; version 2 = kept K2 + added N. Target, in points: the new models' average on version 1 (whole = TRUE), or on R only.
link_one <- function(K1, R, K2, N, o, M, reps, whole = TRUE) { k <- seq_len(ncol(K1)); r <- if (whole) seq_len(ncol(K1) + ncol(R)) else ncol(K1) + seq_len(ncol(R)); old <- which(o); new <- which(!o)
  P <- prepare(cbind(K1, R), cbind(K2, N), old, new, M$family, k, k, integer(0), TRUE, c(0, 0)); bR <- P$A$b[r]; P$s1 <- 100 * rowMeans(cbind(K1, R)[, r]); P$real <- P$s1[new]
  P$curve <- function(t) 100 * rowMeans(plogis(outer(t, bR, "-"))); P$D0 <- outer(P$real, P$s1[old], "-")
  a <- data.table(method = "kept questions", t(score(P, P$curve(P$N$theta + P$Ball))))
  rbind(a, rbindlist(lapply(seq_len(reps), function(z) data.table(method = "rerun 10", t(score(P, bridges(P, pick_models(min(10L, length(old)), "families", P$s1[old], P$fam), seq_len(ncol(P$X2)))[["points: equipercentile"]])))))) }
# D: matrices models x problems: a original, b original again, s simple, h hard, c answer only; T: general questions, first form; U1, U2: general questions asked twice.
links <- function(D, M, n_div = 100L, date_reps = 40L, reps = 3L, seed = 20261227L, cases = CASES) {
  J <- ncol(D$a); S <- c(rep(list(split_date(M$listed, M$model)), date_reps), { set.seed(seed); lapply(seq_len(n_div), function(i) split_families(M$family)) })
  Z <- rbindlist(future_lapply(seq_along(S), function(i) { p <- sample(rep(c(1, 1, 2, 3), length.out = J));   # half kept, a quarter removed, a quarter added
    k <- p == 1; r <- p == 2; n <- p == 3; t <- sample(rep(1:2, length.out = ncol(D$T))); u <- sample(ncol(D$U1), min(sum(k), ncol(D$U1))); R <- D$a[, r]
    f <- list(function() link_one(D$a[, k], R, D$b[, k], D$b[, n], S[[i]], M, reps), function() link_one(D$a[, k], R, D$s[, k], D$b[, n], S[[i]], M, reps), function() link_one(D$a[, k], R, D$h[, k], D$b[, n], S[[i]], M, reps),
              function() link_one(D$a[, k], R, D$c[, k], D$c[, n], S[[i]], M, reps), function() link_one(D$U1[, u], D$T[, t == 1], D$U2[, u], D$T[, t == 2], S[[i]], M, 0L, FALSE), function() link_one(D$a[, k], D$T[, t == 1], D$b[, k], D$T[, t == 2], S[[i]], M, 0L, FALSE))
    w <- which(CASES %in% cases); rbindlist(lapply(w, function(j) f[[j]]()[, case := CASES[j]]))[, split := if (i <= date_reps) "date" else "family"] }, future.seed = seed))
  Z[, .(typical_error = rms(group), mean_error = mean(group), one_model = rms(model)), by = .(case, split, method)]
}
# Change in difficulty against the first original, logits; whole families and problems redrawn.
shifts <- function(D, fam, B = 1000L) { J <- ncol(D$a); u <- unique(fam); one <- function(w, q) { b <- rasch(cbind(D$a[, q], D$b[, q], D$s[, q], D$h[, q], D$c[, q]), w, edge = TRUE)$b; b <- matrix(b, ncol = 5); colMeans(b[, 2:5] - b[, 1], na.rm = TRUE) }
  R <- do.call(rbind, future_lapply(seq_len(B), function(i) one(tabulate(sample(length(u), replace = TRUE), length(u))[match(fam, u)], sample(J, replace = TRUE)), future.seed = 20261227L)); stopifnot(!anyNA(R))
  data.table(case = CASES[1:4], change = one(rep(1, length(fam)), seq_len(J)), low = apply(R, 2, quantile, .025), high = apply(R, 2, quantile, .975)) }
verdict <- function(L, S) { e <- function(c, m = "kept questions") L[case == c & method == m][order(split), typical_error]; s <- function(c) S[case == c, low > .1 | high < -.1]; big <- function(c, ref) all(e(c) > LIMIT) && all(e(c) > e(ref))
  c(G1 = all(e(CASES[1]) <= LIMIT), G2 = big(CASES[3], CASES[1]) && s(CASES[3]), G3 = big(CASES[4], CASES[1]) && s(CASES[4]), G4 = big(CASES[6], CASES[5]), G5 = all(c(e(CASES[3], "rerun 10"), e(CASES[4], "rerun 10")) <= LIMIT)) }
if (MODE == "simulate") {
  sim <- function(seed, ch, r) { set.seed(seed); n <- 39; M <- data.table(model = sprintf("m%02d", 1:n), family = rep(1:13, 3), listed = seq_len(n)); d <- function(t, b) matrix(as.integer(runif(n * length(b)) < plogis(outer(t, b, "-"))), n)
    g <- rnorm(n, .9 + .8 * (seq_len(n) / n - .5), .9); a <- .9 * (r * g + sqrt(1 - r^2) * rnorm(n, 0, 1.2)) ; b <- rnorm(278, 0, 1.6); z <- function(m) b + m + if (m) rnorm(278, 0, .8) else 0; bu <- rnorm(200, 0, 1.3)
    list(M = M, D = list(a = d(a, b), b = d(a, b), s = d(a, z(ch[1])), h = d(a, z(ch[2])), c = d(a, z(ch[3])), T = d(g, rnorm(400, 0, 1.3)), U1 = d(g, bu), U2 = d(g, bu))) }
  W <- list(); for (w in list(list("nothing wrong", c(0, 0, 0), 1), list("all three conditions broken", c(.2, .8, 1), .7))) { V <- lapply(1:40, function(i) { x <- sim(i, w[[2]], w[[3]]); L <- links(x$D, x$M, 24L, 8L, 1L, i); list(L, verdict(L, shifts(x$D, x$M$family, 40L))) })
    cat("\n", w[[1]], ": share of 40 simulated studies in which each rule is met\n"); print(rowMeans(sapply(V, `[[`, 2))); W[[w[[1]]]] <- rbindlist(lapply(V, `[[`, 1))[, .(typical = round(rms(typical_error), 2), highest = round(max(typical_error), 2)), by = .(case, split, method)][, simulated := w[[1]]]; print(W[[w[[1]]]], digits = 2) }
  fwrite(rbindlist(W), "results/design_maths.csv"); quit()
}
d <- fread("data/runs/math.csv", colClasses = list(character = c("id", "letter"))); d[, c("q", "form") := tstrsplit(id, ":", fixed = TRUE)]; G <- readRDS("data/derived/modern.rds"); M <- fread("results/pair2_models.csv"); stopifnot(!anyDuplicated(d[, .(model, id)]))
n_all <- d[, uniqueN(id)]; stopifnot(d[, uniqueN(form)] == 5); d <- d[!finish %in% c("content_filter", "error")]                                                     # refused or failed: missing, not wrong
ac <- d[, .(replies = .N, no_answer = mean(letter == ""), cut_off = mean(finish == "length"), dollars = sum(cost)), by = model]; ac <- merge(ac, dcast(d, model ~ form, value.var = "correct", fun.aggregate = mean), by = "model")
ac[, used := replies >= .95 * n_all & original >= .15 & model %in% G$models$model]; fwrite(ac[, lapply(.SD, function(v) if (is.double(v)) round(v, 4) else v)], "results/maths_accuracy.csv")
M <- M[model %in% ac[used == TRUE, model]][order(model)]; d <- d[model %in% M$model]; full <- sort(d[, .N, by = q][N == 5 * nrow(M), q]); cat(nrow(M), "models,", uniqueN(M$family), "families,", length(full), "problems answered by all\n"); stopifnot(nrow(M) >= 30, length(full) >= 200)
g <- function(f) { m <- as.matrix(dcast(d[form == f & q %in% full], model ~ q, value.var = "correct"), rownames = "model")[M$model, full]; stopifnot(!anyNA(m)); unname(m) }
i <- match(M$model, G$models$model); isU <- G$questions$group == "U"; stopifnot(!anyNA(i))
D <- list(a = g("original"), b = g("again"), s = g("simple"), h = g("hard"), c = g("answer_only"), T = G$X1[i, !isU], U1 = G$X1[i, isU], U2 = G$X2[i, isU])
S <- shifts(D, M$family); L <- links(D, M); print(S, digits = 2); print(L, digits = 2); cat("average scores:", round(100 * sapply(D, mean), 1), "\n"); print(ifelse(verdict(L, S), "AS PREDICTED", "NOT AS PREDICTED"))
z <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)]; fwrite(z(S), "results/maths_shift.csv"); fwrite(z(L), "results/maths_links.csv")
