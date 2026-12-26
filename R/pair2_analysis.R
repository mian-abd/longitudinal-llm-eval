# Second pair, GSM8K -> GSM-Symbolic. Rules: notes/analysis_rules_pair2.md.
#   Rscript R/pair2_analysis.R simulate     made-up answers with a known truth
#   Rscript R/pair2_analysis.R direct|steps real answers from python/pair2_run.py
# Output: results/pair2_shift_MODE.csv, pair2_link_MODE.csv, pair2_accuracy_MODE.csv
source("R/linking_functions.R"); suppressPackageStartupMessages({ library(future); library(future.apply) })
plan(multicore, workers = 8)
source("R/link_methods.R")                       # split_families, split_date

# O1, O2: models x problems (original, asked twice). C: models x problems x copies.
# Questions everyone or no one got right keep a finite difficulty (edge = TRUE), so easy
# problems do not silently drop out of one form only.
flat <- function(C) matrix(C, nrow(C), prod(dim(C)[-1]))              # copies of one problem are J apart
per_problem <- function(b, J) rowMeans(matrix(b, J), na.rm = TRUE)
shift_all <- function(O1, O2, C, w) {
  J <- ncol(O1); f <- rasch(cbind(O1, O2, flat(C)), w, edge = TRUE)$b
  c(shift = mean(per_problem(f[-(1:(2 * J))], J) - f[1:J]), control = mean(f[J + 1:J] - f[1:J]))
}
links <- function(O1, F2, old, new, w, reps = 50, ks = c(3, 5, 10)) {   # F2: the new form, problems x copies flattened
  J <- ncol(O1); wo <- w[old]; wn <- w[new]; m <- function(x, ww) sum(ww * x) / sum(ww)
  A <- rasch(O1[old, ], wo, edge = TRUE); N <- rasch(F2[new, ], wn, edge = TRUE); bn <- per_problem(N$b, J)
  gap <- m(ability(O1[new, ], A$b), wn); lk <- function(k) link(A$b[k], bn[k], "SL")[["B"]]
  k2 <- screen_shift(bn - A$b); if (anyNA(k2) || sum(k2) < 10) k2 <- rep(TRUE, J)   # no spread to screen on
  to <- ability(F2[old, ], N$b); s1 <- rowMeans(O1); s2 <- rowMeans(F2)
  e <- c("M1 all problems" = lk(rep(TRUE, J)), "M2 drop outliers" = lk(k2), "M4 random, as many as M2" = mean(replicate(20, lk(sample(J, sum(k2)))))) - gap
  use <- which(wo > 0); z <- sapply(ks, function(k) if (length(use) < k) c(NA, NA) else rowMeans(replicate(reps, { i <- sample(use, k, prob = wo[use])
    l <- lm.fit(cbind(1, s2[old][i]), s1[old][i])$coefficients; l[is.na(l)] <- 0
    c((mean(A$theta[i] - to[i]) - gap)^2, (l[1] + l[2] * m(s2[new], wn) - m(s1[new], wn))^2) })))
  c(e, setNames(sqrt(z[1, ]), sprintf("M8 rerun %d models (typical size)", ks)), setNames(100 * sqrt(z[2, ]), sprintf("M7 line, %d models (typical size, points)", ks)), gap = gap)
}
analyse <- function(O1, O2, C, fam, date, name, N = 1000, splits = 100, quiet = FALSE) {
  n <- nrow(O1); J <- ncol(O1); K <- dim(C)[3]; w1 <- rep(1, n); u <- unique(fam); old <- which(split_date(date, name)); new <- setdiff(seq_len(n), old)
  both <- function(old, new, w, p = seq_len(J)) { a <- links(O1[, p], flat(C[, p, , drop = FALSE]), old, new, w); b <- links(O1[, p], O2[, p], old, new, w)
    c(a, null = b[["M1 all problems"]], "M1 minus no-change link" = a[["M1 all problems"]] - b[["M1 all problems"]]) }
  set.seed(20261225); S <- shift_all(O1, O2, C, w1); E <- both(old, new, w1)
  B <- future_lapply(seq_len(N), function(i) { w <- tabulate(sample(length(u), replace = TRUE), length(u))[match(fam, u)]; p <- sample(J, replace = TRUE)
    tryCatch(c(shift_all(O1[, p], O2[, p], C[, p, ], w), both(old, new, w, p)), error = function(e) rep(NA, 2 + length(E))) }, future.seed = 20261225L)
  B <- do.call(rbind, B); q <- function(p) apply(B, 2, quantile, p, na.rm = TRUE)
  Fm <- if (splits > 0) do.call(rbind, future_lapply(seq_len(splits), function(i) { s <- split_families(fam); both(which(s), which(!s), w1) }, future.seed = 1L))
  data.table(quantity = c(names(S), names(E)), estimate = c(S, E), low = q(.025), high = q(.975),
             family_rmse = c(NA, NA, if (splits > 0) sqrt(colMeans(Fm^2)) else rep(NA, length(E))), resamples = sum(!is.na(B[, 1])))
}

a <- commandArgs(TRUE)[1]
if (a == "simulate") {
  one <- function(i, level, shift, n = 44) {
    J <- 100; th <- rnorm(n, rep(c(0, .5), each = n / 2), 1); b <- rnorm(J, level, 1.2); d <- rnorm(J, shift, .6)
    dr <- function(b) matrix(as.integer(runif(n * length(b)) < plogis(outer(th, b, "-"))), n)
    O1 <- dr(b); O2 <- O1; r <- runif(length(O2)) < .03; O2[r] <- dr(b)[r]      # a repeat changes few answers
    C <- array(dr(rep(b + d, 5)), c(n, J, 5)); w <- rep(1, n); o <- 1:(n / 2)
    e <- links(O1, flat(C), o, -o, w, reps = 5); z <- links(O1, O2, o, -o, w, reps = 5)
    c(shift_all(O1, O2, C, w), M1 = e[[1]], null = z[[1]], corrected = e[[1]] - z[[1]], M8 = e[["M8 rerun 10 models (typical size)"]])
  }
  for (l in c(-2.8, -.8, .8, 1.8)) for (s in c(0, .5)) {
    R <- do.call(rbind, future_lapply(1:200, one, level = l, shift = s, future.seed = 1L))
    cat(sprintf("average accuracy %2.0f%%, true shift %.1f: ", 100 * mean(plogis(rnorm(1e5) - rnorm(1e5, l, 1.2))), s), sprintf("%s %.2f (sd %.2f) ", colnames(R), colMeans(R, na.rm = TRUE), apply(R, 2, sd, na.rm = TRUE)), "\n")
  }
  quit()
}
d <- fread(sprintf("data/runs/pair2/%s.csv", a)); M <- fread("results/pair2_models.csv")
d[, c("problem", "form") := tstrsplit(id, ":", fixed = TRUE)]
ac <- d[, .(replies = .N, no_number = mean(is.na(number)), original = mean(correct[form == "original1"]), again = mean(correct[form == "original2"]), copies = mean(correct[form %like% "copy"])), by = model]
ac <- merge(M[, .(model, family, listed)], ac, by = "model")[, used := replies == 700 & no_number <= .2 & original >= .1 & original <= .9]
fwrite(ac[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], sprintf("results/pair2_accuracy_%s.csv", a)); print(ac, nrows = 60, digits = 2)
u <- ac[used == TRUE]; cat(nrow(u), "models used\n"); stopifnot(nrow(u) >= 30)
d <- d[model %in% u$model]; pr <- sort(unique(d$problem)); d[form %like% "copy", k := frank(form, ties.method = "dense"), by = problem]
g <- function(x) { m <- as.matrix(dcast(x, model ~ problem, value.var = "correct")[, -1]); stopifnot(!anyNA(m), colnames(m) == pr); m }
C <- array(NA_integer_, c(nrow(u), 100, 5)); for (j in 1:5) C[, , j] <- g(d[k == j])
z <- analyse(g(d[form == "original1"]), g(d[form == "original2"]), C, u$family, u$listed, u$model)
fwrite(z[1:2, .(quantity, estimate = round(estimate, 4), low = round(low, 4), high = round(high, 4))], sprintf("results/pair2_shift_%s.csv", a))
fwrite(z[-(1:2)][, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], sprintf("results/pair2_link_%s.csv", a)); print(z, digits = 2)
