# Every linking method of notes/analysis_rules.md section 5, on one old/new division.
source("R/linking_functions.R")

ability_guess <- function(X, b, g) {
  k <- which(!is.na(b)); X <- X[, k, drop = FALSE]; b <- b[k]; g <- g[k]
  G <- matrix(g, nrow(X), length(k), byrow = TRUE); th <- rep(0, nrow(X))
  for (i in 1:200) {
    L <- plogis(outer(th, b, "-")); P <- G + (1 - G) * L; dP <- (1 - G) * L * (1 - L)
    d <- pmax(pmin(rowSums((X - P) * dP / (P * (1 - P))) / rowSums(dP^2 / (P * (1 - P))), .5), -.5)
    th <- pmax(pmin(th + d, 8), -8); if (max(abs(d)) < 1e-6) break
  }
  th
}

# D: list(X1, X2, map); old, new: row numbers; w: model weights; g1, g2: guessing floors.
# draws: random draws for M4; reps: draws for M7 and M8 (0 = skip). Returns one row per method.
link_all <- function(D, old, new, w = rep(1, nrow(D$X1)), g1 = NULL, g2 = NULL,
                     draws = 200L, reps = 200L, ks = c(3L, 5L, 10L)) {
  mp <- D$map; i1 <- mp$i1; i2 <- mp$i2; wo <- w[old]; wn <- w[new]
  wm <- function(x, ww) { k <- ww > 0; sum(ww[k] * x[k]) / sum(ww) }   # models left out of a resample may be NA
  A <- rasch(D$X1[old, ], wo); N <- rasch(D$X2[new, ], wn)
  key <- ability(D$X1[new, ], A$b); gap <- wm(key, wn)
  # MMLU score curve of the old group. Questions all or none of them got right stay constant.
  all_right <- sum(is.na(A$b) & colSums(D$X1[old, ][wo > 0, , drop = FALSE]) > 0)
  tb <- table(A$b); bu <- as.numeric(names(tb)); bm <- as.numeric(tb); J <- ncol(D$X1)
  curve <- function(th) 100 * (drop(plogis(outer(th, bu, "-")) %*% bm) + all_right) / J
  # A predicted score outside the curve is read at ability -6 or +6.
  z <- seq(-6, 6, .002); inverse <- approxfun(curve(z), z, rule = 2)
  s1 <- 100 * rowMeans(D$X1); s2 <- 100 * rowMeans(D$X2)
  real <- wm(s1[new], wn)
  old_near <- outer(key, A$theta, "-")
  flips <- function(th) {                      # near-tied old/new pairs put in the wrong order
    k <- abs(old_near) < .2 & outer(wn, wo) > 0
    e <- outer(th, A$theta, "-"); mean(sign(e[k]) != sign(old_near[k]))
  }
  row <- function(method, B, n = NA, th = N$theta + B)
    data.table(method, anchors = n, error = wm(th, wn) - gap, points = wm(curve(th), wn) - real, flips = flips(th))
  bo <- A$b[i1]; bn <- N$b[i2]; ok <- !is.na(bo) & !is.na(bn)
  lk <- function(k, m = "SL", free = FALSE) link(bo[k], bn[k], m, free)[["B"]]
  rand <- function(size) mean(replicate(draws, lk(sample(which(ok), size))))
  t0 <- inverse(s2[new])
  out <- list(row("M0 raw score", 0, th = t0), row("M1 all kept questions", lk(ok), sum(ok)),
              row("M1 check: Haebara", lk(ok, "HB"), sum(ok)), row("M1 check: mean-mean", lk(ok, "MM"), sum(ok)))
  z <- link(bo, bn, "SL", TRUE); th <- z[["A"]] * N$theta + z[["B"]]
  out <- c(out, list(row("M1 check: free scale", 0, sum(ok), th = th)))
  k2 <- ok; k2[ok] <- screen_shift((bn - bo)[ok])
  out <- c(out, list(row("M2 drop outliers", lk(k2), sum(k2)), row("M4 random, as many as M2", rand(sum(k2)), sum(k2))))
  fo <- fit_stats(D$X1[old, ][, i1], list(theta = A$theta, b = bo, w = wo))
  fn <- fit_stats(D$X2[new, ][, i2], list(theta = N$theta, b = bn, w = wn))
  for (z in list(list("M3 fit audit, broad", .5, 1.5, "M4 random, as many as M3 broad"),
                 list("M3 fit audit, strict", .8, 1.2, "M4 random, as many as M3 strict"))) {
    inside <- function(x) !is.na(x) & x > z[[2]] & x < z[[3]]
    k3 <- ok & inside(fo$infit) & inside(fo$outfit) & inside(fn$infit) & inside(fn$outfit)
    out <- c(out, list(row(z[[1]], if (sum(k3) > 1) lk(k3) else NA, sum(k3)),
                       row(z[[4]], if (sum(k3) > 1) rand(sum(k3)) else NA, sum(k3))))
  }
  u <- ok & mp$group == "U"
  out <- c(out, list(row("M5 unchanged questions only", lk(u), sum(u)),
                     row("Exploratory: 10-option questions only", lk(ok & mp$group == "O"), sum(ok & mp$group == "O"))))
  # M9, exploratory: anchors rescored among their original four options, from stored option
  # scores. Abilities still come from the real MMLU-Pro answers.
  if (!is.null(D$Y)) {
    j <- match(colnames(D$Y), mp$pro_id); y <- D$Y[new, !is.na(j)]; j <- j[!is.na(j)]
    s <- drop(crossprod(y, wn)); s[s == 0 | s == sum(wn)] <- NA; v <- unique(s[!is.na(s)])
    bv <- vapply(v, function(t) uniroot(function(z) sum(wn * plogis(N$theta - z)) - t, c(-30, 30), tol = 1e-9)$root, 0)
    br <- bv[match(s, v)]; k9 <- !is.na(br) & !is.na(bo[j])
    out <- c(out, list(row("M9 exploratory: original options only", link(bo[j], br)[["B"]], sum(k9))))
  }
  if (!is.null(g1)) {
    Ag <- rasch_guess(D$X1[old, ], g1, wo); Ng <- rasch_guess(D$X2[new, ], g2, wn)
    kg <- ability_guess(D$X1[new, ], Ag$b, g1)
    B <- link(Ag$b[i1], Ng$b[i2], "SL")[["B"]]; th <- Ng$theta + B; j <- !is.na(Ag$b)
    fc <- function(t) 100 * rowMeans(plogis(outer(t, Ag$b[j], "-")) * rep(1 - g1[j], each = length(t)) + rep(g1[j], each = length(t)))
    out <- c(out, list(data.table(method = "M6 guessing floor", anchors = sum(!is.na(Ag$b[i1]) & !is.na(Ng$b[i2])),
      error = wm(th, wn) - wm(kg, wn), points = wm(fc(th), wn) - wm(fc(kg), wn), flips = NA,
      change = max(Ag$change, Ng$change))))
  }
  if (reps > 0) {
    # Abilities of old models on the new test, had they been rerun on it.
    to <- ability(D$X2[old, ], N$b)
    for (k in ks) {
      z <- replicate(reps, { i <- sample(length(old), k); B <- mean(A$theta[i] - to[i])
        l <- lm.fit(cbind(1, s2[old][i]), s1[old][i])$coefficients; if (anyNA(l)) l <- c(mean(s1[old][i]), 0)
        p <- l[1] + l[2] * s2[new]
        c(B - gap, wm(curve(N$theta + B), wn) - real,
          wm(inverse(p), wn) - gap, wm(p, wn) - real) })
      rms <- function(x) sqrt(mean(x^2))
      out <- c(out, list(data.table(method = sprintf("M7 straight line, %d models", k), error = mean(z[3, ]), points = mean(z[4, ]), rmse = rms(z[3, ]), rmse_points = rms(z[4, ])),
                         data.table(method = sprintf("M8 rerun %d models", k), error = mean(z[1, ]), points = mean(z[2, ]), rmse = rms(z[1, ]), rmse_points = rms(z[2, ]))))
    }
  }
  r <- rbindlist(out, fill = TRUE)
  for (v in c("rmse", "rmse_points", "change")) if (!v %in% names(r)) r[, (v) := NA_real_]
  r[is.na(rmse), `:=`(rmse = abs(error), rmse_points = abs(points))]
  r[, true_gap := gap][]
}

# Whole families divided at random so that each side holds at least 40% of the models.
split_families <- function(f) {
  u <- unique(f)
  repeat { o <- f %in% u[runif(length(u)) < .5]; if (mean(o) >= .4 && mean(o) <= .6) return(o) }
}
split_date <- function(date, name) { o <- order(date, name); seq_along(date) %in% o[seq_len(length(date) %/% 2)] }
