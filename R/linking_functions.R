# Rasch calibration, linking and link-error functions for the MMLU to MMLU-Pro
# study. Definitions follow notes/analysis_rules.md. Tested by
# R/test_linking_functions.R.

suppressPackageStartupMessages(library(data.table))

# --- Rasch, joint maximum likelihood, mean ability zero --------------------------
# X: models x questions, 0/1. w: model weights (whole-family resampling).
# A question's difficulty depends only on its total and a model's ability only on
# its score, so the work is done once per distinct total.
# edge = TRUE gives questions everyone or no one got right a finite value.
rasch <- function(X, w = rep(1, nrow(X)), edge = FALSE, tol = 1e-8) {
  use <- w > 0; n <- sum(w)
  s <- drop(crossprod(X, w))
  ok <- s > 0 & s < n
  se <- if (edge) ifelse(ok, s, s * (n - 1) / n + 0.5) else s
  in_fit <- ok
  u <- sort(unique(s[in_fit])); m <- tabulate(match(s[in_fit], u), length(u))
  r <- rowSums(X[, in_fit, drop = FALSE])
  J <- sum(in_fit)
  r <- pmin(pmax(r, 0.5), J - 0.5)
  th <- qlogis(r / J); th <- th - sum(w * th) / n
  b <- -qlogis(u / n)
  for (it in 1:500) {
    P <- plogis(outer(th, b, "-"))
    b1 <- b - pmax(pmin((u - drop(crossprod(P, w))) / drop(crossprod(P * (1 - P), w)), 1), -1)
    P <- plogis(outer(th, b1, "-"))
    t1 <- th + pmax(pmin((r - drop(P %*% m)) / drop((P * (1 - P)) %*% m), 1), -1)
    c0 <- sum(w * t1) / n
    t1 <- t1 - c0; b1 <- b1 - c0
    d <- max(abs(b1 - b), abs((t1 - th)[use]))
    th <- t1; b <- b1
    if (d < tol) break
  }
  stopifnot(d < tol)
  out <- rep(NA_real_, ncol(X)); out[in_fit] <- b[match(s[in_fit], u)]
  if (edge && any(!ok)) {
    f <- function(t) uniroot(function(z) sum(w * plogis(th - z)) - t, c(-30, 30), tol = 1e-9)$root
    v <- unique(se[!ok]); out[!ok] <- vapply(v, f, 0)[match(se[!ok], v)]
  }
  list(theta = th, b = out, w = w)
}

# Same with a known guessing floor per question (M6). No shortcut through totals. Given the
# abilities, each question's difficulty is the best point on a fine grid, refined by a
# parabola; that cannot overshoot, unlike Newton steps on poorly determined questions.
# Abilities are then updated, with Anderson acceleration. Questions whose best difficulty
# is at the edge of the grid (+-lim) cannot be estimated and are returned as NA.
rasch_guess <- function(X, g, w = rep(1, nrow(X)), lim = 6, tol = 1e-4, maxit = 100) {
  n <- sum(w); use <- w > 0; X <- X[use, , drop = FALSE]; ww <- w[use]
  s <- drop(crossprod(X, ww)); p <- s / n
  keep <- which(p > 0 & p < 1); X <- X[, keep]; g <- g[keep]; storage.mode(X) <- "double"
  grid <- seq(-lim, lim, .05); K <- length(grid); lev <- split(seq_along(g), g); W <- X * ww
  best <- function(th) {
    b <- numeric(length(g)); L <- plogis(outer(th, grid, "-"))
    for (z in names(lev)) {
      k <- lev[[z]]; P <- g[k[1]] + (1 - g[k[1]]) * L; l1 <- log(P); l0 <- log(1 - P)
      LL <- crossprod(W[, k, drop = FALSE], l1 - l0) + rep(drop(crossprod(l0, ww)), each = length(k))
      a <- max.col(LL, ties.method = "first"); inn <- a > 1 & a < K; r <- seq_along(k)
      y0 <- LL[cbind(r, pmax(a - 1, 1))]; y1 <- LL[cbind(r, a)]; y2 <- LL[cbind(r, pmin(a + 1, K))]
      b[k] <- grid[a] + ifelse(inn, .05 * .5 * (y0 - y2) / (y0 - 2 * y1 + y2), 0)
    }
    b
  }
  th <- qlogis(pmin(pmax((rowMeans(X) - mean(g)) / (1 - mean(g)), .02), .98)); th <- th - sum(ww * th) / n
  G <- matrix(g, nrow(X), length(g), byrow = TRUE); H <- 1 - G
  step <- function(th) {
    b <- best(th); t1 <- th
    for (z in 1:3) {
      L <- plogis(outer(t1, b, "-")); P <- G + H * L; R <- H * L * (1 - L); Q <- P * (1 - P)
      e <- pmax(pmin(rowSums((X - P) * R / Q) / rowSums(R * R / Q), 1), -1)
      t1 <- pmax(pmin(t1 + e, 8), -8); if (max(abs(e)) < tol / 10) break
    }
    t1 - sum(ww * t1) / n
  }
  Fs <- Ts <- NULL
  for (it in seq_len(maxit)) {
    t1 <- step(th); f <- t1 - th; d <- max(abs(f))
    if (d < tol) break
    Ts <- cbind(Ts, t1); Fs <- cbind(Fs, f); m <- ncol(Fs)
    if (m > 6) { Ts <- Ts[, -1]; Fs <- Fs[, -1]; m <- 6 }
    th <- t1
    if (m > 1) {
      dF <- Fs[, -1, drop = FALSE] - Fs[, -m, drop = FALSE]; dT <- Ts[, -1, drop = FALSE] - Ts[, -m, drop = FALSE]
      z <- qr.coef(qr(dF, tol = 1e-10), f); z[is.na(z)] <- 0
      t2 <- t1 - drop(dT %*% z); if (max(abs(t2 - t1)) < 1) th <- t2
    }
  }
  b <- best(t1); out <- rep(NA_real_, length(s)); out[keep] <- ifelse(abs(b) >= lim - 1e-6, NA, b)
  full <- rep(NA_real_, length(w)); full[use] <- t1
  list(theta = full, b = out, w = w, converged = d < tol, change = d, passes = it)
}

# Ability on a fixed set of difficulties, from a raw score.
ability <- function(X, b) {
  k <- which(!is.na(b)); r <- pmin(pmax(rowSums(X[, k, drop = FALSE]), .5), length(k) - .5)
  t <- table(b[k]); bu <- as.numeric(names(t)); m <- as.numeric(t)
  th <- rep(0, length(r))
  for (i in 1:100) {
    P <- plogis(outer(th, bu, "-"))
    d <- pmax(pmin((r - drop(P %*% m)) / drop((P * (1 - P)) %*% m), 1), -1)
    th <- th + d; if (max(abs(d)) < 1e-9) break
  }
  th
}

# --- Linking new-form difficulties (b_new) onto the old scale (b_old) --------------
.gh <- statmod::gauss.quad.prob(30, dist = "normal")
tcc <- function(b, scale = 1) {               # sum of curves at the nodes, by distinct value
  u <- unique(b); m <- tabulate(match(b, u), length(u))
  function(A, B, t = .gh$nodes) drop(plogis(outer(t, A * u + B, "-") / A * scale) %*% m)
}
# In a Rasch model every slope is 1, so A = 1 and only B is estimated, as in equateIRT.
# free = TRUE also estimates A (a check).
link <- function(b_old, b_new, method = c("SL", "MM", "HB"), free = FALSE) {
  method <- match.arg(method)
  k <- !is.na(b_old) & !is.na(b_new); b_old <- b_old[k]; b_new <- b_new[k]
  stopifnot(length(b_old) > 1)
  mm <- mean(b_old) - mean(b_new)
  if (method == "MM") return(c(A = 1, B = mm, n = sum(k)))
  if (method == "SL") {
    f <- tcc(b_new); o <- tcc(b_old)(1, 0)
    obj <- function(x) sum(.gh$weights * (o - f(exp(x[1]), x[2]))^2) / length(b_old)^2 * 1e4
  } else {
    pr <- unique(data.table(o = b_old, n = b_new)[, N := .N, by = .(o, n)])
    Po <- plogis(outer(.gh$nodes, pr$o, "-"))
    obj <- function(x) sum(.gh$weights * ((Po - plogis(outer(.gh$nodes, exp(x[1]) * pr$n + x[2], "-") /
                                                         exp(x[1])))^2 %*% pr$N)) / length(b_old) * 1e4
  }
  if (!free) {
    r <- optimize(function(B) obj(c(0, B)), mm + c(-3, 3), tol = 1e-8)
    return(c(A = 1, B = r$minimum, n = sum(k)))
  }
  r <- optim(c(0, mm), obj, method = "BFGS", control = list(reltol = 1e-14, maxit = 500))
  c(A = unname(exp(r$par[1])), B = unname(r$par[2]), n = sum(k))
}

# --- Item fit ------------------------------------------------------------------
fit_stats <- function(X, cal) {
  k <- which(!is.na(cal$b)); w <- cal$w
  P <- plogis(outer(cal$theta, cal$b[k], "-")); V <- P * (1 - P); R2 <- (X[, k] - P)^2
  inf <- outf <- rep(NA_real_, ncol(X))
  inf[k] <- drop(crossprod(R2, w)) / drop(crossprod(V, w))
  outf[k] <- drop(crossprod(R2 / V, w)) / sum(w)
  list(infit = inf, outfit = outf)
}

screen_shift <- function(d, cut = 1.645) {    # M2: repeat until nothing changes
  keep <- !is.na(d)
  for (i in 1:50) {
    k2 <- !is.na(d) & abs(d - median(d[keep])) < cut * mad(d[keep])
    if (identical(k2, keep)) break
    keep <- k2
  }
  keep
}
