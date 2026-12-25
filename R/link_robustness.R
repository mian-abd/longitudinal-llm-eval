# Phase 6 checks on the main link (exploratory: not in notes/analysis_rules.md).
#   Rscript R/link_robustness.R families   one model per family, 200 draws, date split
#   Rscript R/link_robustness.R slopes     questions may differ in how sharply they separate models (2PL)
#   Rscript R/link_robustness.R simulate   the slopes method on made-up answers with a known truth
#   Rscript R/link_robustness.R rerun      95% intervals for rerunning k models (M8), date split:
#                                          each resample redraws the families and the k models
# Output: results/link_robust_families.csv, link_robust_slopes.csv, link_robust_rerun.csv
source("R/link_methods.R"); suppressPackageStartupMessages({ library(future); library(future.apply) })
plan(multicore, workers = as.integer(Sys.getenv("WORKERS", "10"))); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); M <- D$models; mp <- D$map; r <- which(M$main_set)
if (file.exists("data/derived/rescored.rds")) { z <- readRDS("data/derived/rescored.rds"); D$Y <- z$Y; colnames(D$Y) <- mp$pro_id[z$k] }
half <- function(i) { o <- i[split_date(M$hub_date[i], M$model[i])]; list(o, setdiff(i, o)) }

# 2PL by joint maximum likelihood: P = plogis(a * th - d). A weak prior on log a (mean 0, SD sd)
# keeps slopes finite with about 67 models. Abilities settle to within 0.002; with SD 1 only to
# 0.03, so that is not used. Ability is centred; the mean log slope sets the unit.
two_pl <- function(X, sd = .5, tol = 1e-4, maxit = 500) {
  s <- colSums(X); keep <- which(s > 0 & s < nrow(X)); X <- X[, keep]
  th <- rasch(X)$theta; la <- numeric(ncol(X)); d <- -qlogis(colMeans(X)); n <- nrow(X)
  for (it in seq_len(maxit)) {
    for (z in 1:3) {
      a <- exp(la); E <- outer(th, a) - rep(d, each = n); P <- plogis(E); V <- P * (1 - P); R <- X - P
      g1 <- drop(crossprod(R, th)) * a - la / sd^2; g2 <- -colSums(R)
      h11 <- drop(crossprod(V, th^2)) * a^2 + 1 / sd^2; h22 <- colSums(V); h12 <- -drop(crossprod(V, th)) * a
      q <- h11 * h22 - h12^2; cl <- function(x) pmax(pmin(x, .5), -.5)
      la <- la + cl((h22 * g1 - h12 * g2) / q); d <- d + cl((h11 * g2 - h12 * g1) / q)
    }
    a <- exp(la); P <- plogis(outer(th, a) - rep(d, each = n))
    t1 <- th + cl(drop((X - P) %*% a) / drop((P * (1 - P)) %*% a^2))
    m <- mean(t1); u <- exp(mean(la)); t1 <- (t1 - m) * u; d <- d - a * m; la <- la - log(u)
    ch <- max(abs(t1 - th)); th <- t1; if (ch < tol) break
  }
  out <- matrix(NA_real_, length(s), 2); out[keep, ] <- cbind(exp(la), d / exp(la))
  list(theta = th, a = out[, 1], b = out[, 2], change = ch, passes = it)
}
ability2 <- function(X, a, b) {
  k <- which(!is.na(b)); X <- X[, k]; a <- a[k]; d <- a * b[k]; th <- numeric(nrow(X))
  for (i in 1:200) { P <- plogis(outer(th, a) - rep(d, each = nrow(X))); e <- drop((X - P) %*% a) / drop((P * (1 - P)) %*% a^2)
    th <- pmin(pmax(th + pmax(pmin(e, .5), -.5), -8), 8); if (max(abs(e)) < 1e-7) break }
  th
}
# Stocking-Lord with both a stretch and a shift, the usual choice for a 2PL.
link2 <- function(ao, bo, an, bn) {
  k <- !is.na(bo) & !is.na(bn); f <- function(a, b) rowMeans(plogis(outer(.gh$nodes, a) - rep(a * b, each = length(.gh$nodes))))
  T0 <- f(ao[k], bo[k]); obj <- function(x) 1e4 * sum(.gh$weights * (T0 - f(an[k] / exp(x[1]), exp(x[1]) * bn[k] + x[2]))^2)
  z <- optim(c(0, median(bo[k]) - median(bn[k])), obj, control = list(reltol = 1e-12, maxit = 2000))$par; c(exp(z[1]), z[2], sum(k))
}
slopes <- function(X1, X2, map, old, new, sd = .5) {
  O <- two_pl(X1[old, ], sd); N <- two_pl(X2[new, ], sd); key <- ability2(X1[new, ], O$a, O$b)
  one <- function(name, k) { L <- link2(O$a[map$i1[k]], O$b[map$i1[k]], N$a[map$i2[k]], N$b[map$i2[k]])
    data.table(method = name, anchors = L[3], stretch = L[1], error = mean(L[1] * N$theta + L[2]) - mean(key), true_gap = mean(key), change = max(O$change, N$change)) }
  rbind(one("M1 all kept questions", rep(TRUE, nrow(map))), one("M5 unchanged questions only", map$group == "U"), one("Exploratory: 10-option questions only", map$group == "O"))
}

a <- commandArgs(TRUE)[1]
if (a == "simulate") {
  set.seed(5); th <- rnorm(134, rep(c(0, .5), each = 67), .8); J <- nrow(mp)
  s <- exp(rnorm(J, 0, .4)); b <- rnorm(J, 0, 1.1); dr <- function(b) { P <- plogis(outer(th, s) - rep(s * b, each = 134)); matrix(as.integer(runif(length(P)) < P), 134) }
  m <- data.table(i1 = seq_len(J), i2 = seq_len(J), group = mp$group)
  for (sh in c(0, 1)) { cat("10-option questions made harder by", sh, "\n"); print(slopes(dr(b), dr(b + sh * (mp$group == "O")), m, 1:67, 68:134), digits = 3) }
} else if (a == "slopes") {
  h <- half(r); z <- rbindlist(future_lapply(c(.25, .5), function(s) slopes(D$X1, D$X2, mp, h[[1]], h[[2]], s)[, prior_sd := s], future.seed = TRUE))
  fwrite(z[, lapply(.SD, function(x) if (is.double(x)) signif(x, 4) else x)], "results/link_robust_slopes.csv"); print(z, digits = 3)
} else if (a == "rerun") {
  h <- half(r); old <- h[[1]]; new <- h[[2]]; f <- M$family[r]; u <- unique(f)
  one <- function(w) {
    wo <- w[old]; wn <- w[new]; A <- rasch(D$X1[old, ], wo); N <- rasch(D$X2[new, ], wn); use <- which(wo > 0)
    gap <- weighted.mean(ability(D$X1[new, ], A$b), wn); to <- ability(D$X2[old, ], N$b)
    c(vapply(c(3, 5, 10), function(k) { i <- use[sample.int(length(use), min(k, length(use)), prob = wo[use])]; mean(A$theta[i] - to[i]) - gap }, 0), weighted.mean(A$theta - to, wo) - gap)
  }
  w1 <- rep(1, nrow(M)); p <- one(w1)[4]
  R <- do.call(rbind, future_lapply(1:1000, function(i) { w <- 0 * w1; w[r] <- tabulate(sample(length(u), replace = TRUE), length(u))[match(f, u)]
    tryCatch(one(w), error = function(e) rep(NA, 4)) }, future.seed = 20261225L))
  z <- data.table(method = c(sprintf("M8 rerun %d models", c(3, 5, 10)), "All 67 older models rerun"), centre = p,
    low = apply(R, 2, quantile, .025, na.rm = TRUE), high = apply(R, 2, quantile, .975, na.rm = TRUE), resamples = colSums(!is.na(R)))
  fwrite(z[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/link_robust_rerun.csv"); print(z, digits = 3)
} else {
  R <- rbindlist(future_lapply(1:200, function(i) { p <- vapply(split(r, M$family[r]), function(x) x[sample.int(length(x), 1)], 0L); h <- half(p)
    link_all(D, h[[1]], h[[2]], draws = 5L, reps = 50L, ks = c(3L, 5L)) }, future.seed = 20261225L), fill = TRUE)
  z <- R[, .(models = uniqueN(M$family[r]), mean_error = mean(error), rmse = sqrt(mean(rmse^2)), low = quantile(error, .025), high = quantile(error, .975), mean_points = mean(points), mean_true_gap = mean(true_gap)), by = method]
  fwrite(z[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/link_robust_families.csv"); print(z, digits = 2, nrows = 50)
}
