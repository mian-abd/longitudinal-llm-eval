# Bridges between an old and a new version of a benchmark, all scored the same way (plan v3, study B).
# k old models are rerun on q questions of the new version; or some kept questions act as anchors; or both.
source("R/link_methods.R")

# Pick k of the old models. old_scores: old-version scores; fam: families.
pick_models <- function(k, how, old_scores, fam) {
  n <- length(old_scores); bands <- function(i) { i <- i[order(old_scores[i])]; split(i, ceiling(seq_along(i) * k / length(i))) }
  one <- function(z) z[sample(length(z), 1)]
  if (how == "random") return(sample(n, k))
  if (how == "spread") return(vapply(bands(seq_len(n)), one, 0L))
  # "families": spread, taking a family not used yet whenever the band has one
  got <- integer(0); for (z in bands(seq_len(n))) { f <- z[!fam[z] %in% fam[got]]; got <- c(got, one(if (length(f)) f else z)) }
  got
}
# Simplified circle-arc link (Livingston & Kim): fixed end points, one middle point.
circle_arc <- function(x, lo, mid, hi) {
  L <- function(z) lo[2] + (hi[2] - lo[2]) / (hi[1] - lo[1]) * (z - lo[1]); y <- mid[2] - L(mid[1]); m <- mid[1]
  if (abs(y) < 1e-9 || m <= lo[1] || m >= hi[1]) return(L(x) + y * (abs(y) >= 1e-9))
  xc <- (lo[1] + hi[1]) / 2; yc <- ((m - xc)^2 + y^2 - (lo[1] - xc)^2) / (2 * y); r <- sqrt((lo[1] - xc)^2 + yc^2)
  L(x) + yc + sign(y) * sqrt(pmax(r^2 - (x - xc)^2, 0))
}
equipercentile <- function(x, xs, ys) { xs <- sort(xs); ys <- sort(ys); s <- if (sd(xs) > 0) sd(ys) / sd(xs) else 1
  ifelse(x < xs[1], ys[1] + s * (x - xs[1]), ifelse(x > xs[length(xs)], ys[length(ys)] + s * (x - xs[length(xs)]), approx(xs, ys, x, ties = mean, rule = 2)$y)) }

# Everything about one old/new division that does not depend on the draw. a1, a2: anchors (a2 may be a
# matrix, one row per anchor); U: which anchors are unchanged; low: lowest sensible scores (new, old).
prepare <- function(X1, X2, old, new, fam, a1, a2, U, edge, low) {
  A <- rasch(X1[old, ], edge = edge); N <- rasch(X2[new, ], edge = edge); s1 <- 100 * rowMeans(X1)
  add <- sum(is.na(A$b) & colSums(X1[old, ]) > 0); tb <- table(A$b); bu <- as.numeric(names(tb)); bm <- as.numeric(tb)
  P <- list(X2 = X2, old = old, new = new, fam = fam[old], A = A, N = N, s1 = s1, real = s1[new], low = low, s2n = 100 * rowMeans(X2[new, ]), J2 = ncol(X2),
            curve = function(t) 100 * (drop(plogis(outer(t, bu, "-")) %*% bm) + add) / ncol(X1), bo = A$b[a1], bn = rowMeans(matrix(N$b[a2], length(a1))))
  ok <- !is.na(P$bo) & !is.na(P$bn); P$all <- which(ok); P$U <- intersect(U, P$all); P$D0 <- outer(P$real, s1[old], "-")
  if (length(P$U)) P$BU <- link(P$bo[P$U], P$bn[P$U], "SL")[["B"]]
  P$Ball <- link(P$bo[ok], P$bn[ok], "SL")[["B"]]; P
}
score <- function(P, p) { e <- outer(p, P$s1[P$old], "-"); f <- P$D0 != 0; n <- f & abs(P$D0) < 2
  c(group = mean(p) - mean(P$real), model = sqrt(mean((p - P$real)^2)), order_all = mean(sign(e[f]) == sign(P$D0[f])), order_near = mean(sign(e[n]) == sign(P$D0[n]))) }
shrink <- function(b, k) exp(log(b) * (k - 1) / (k - 1 + 4))           # slope pulled toward 1; 4 chosen on development data

# One draw: models i (positions in old), questions j. Returns predicted old-version scores of the new models.
bridges <- function(P, i, j) {
  k <- length(i); t <- 100 * rowMeans(P$X2[P$old[i], j, drop = FALSE]); v <- if (length(j) == P$J2) P$s2n else 100 * rowMeans(P$X2[P$new, j, drop = FALSE]); y <- P$s1[P$old[i]]
  l <- lm.fit(cbind(1, t), y)$coefficients; if (anyNA(l)) l <- c(mean(y) - mean(t), 1)
  jj <- j[!is.na(P$N$b[j])]; x <- ability(P$X2[P$old[i], jj, drop = FALSE], P$N$b[jj]); h <- P$A$theta[i]; th <- P$N$theta
  b <- if (k > 1 && sd(x) > 0) pmin(pmax(sd(h) / sd(x), .5), 2) else 1; z <- function(b) P$curve(mean(h) + b * (th - mean(x))); B <- mean(h - x)
  o <- list("raw score" = v, "points: shift" = v + mean(y - t), "points: line" = l[1] + l[2] * v, "points: circle-arc" = circle_arc(v, P$low, c(mean(t), mean(y)), c(100, 100)),
            "logits: shift" = z(1), "logits: slope" = z(b), "logits: slope, pulled to 1" = z(shrink(b, k)))
  if (k >= 5) o[["points: equipercentile"]] <- equipercentile(v, t, y)
  if (length(P$U)) o[["unchanged questions + reruns"]] <- P$curve(th + (k * B + 5 * P$BU) / (k + 5))
  o
}
anchor_bridges <- function(P, size = NULL) {
  o <- list(); u <- if (is.null(size) || size >= length(P$U)) P$U else sample(P$U, size)
  if (is.null(size)) o[["anchors: all kept"]] <- P$curve(P$N$theta + P$Ball)
  if (length(u)) o[["anchors: unchanged only"]] <- P$curve(P$N$theta + link(P$bo[u], P$bn[u], "SL")[["B"]])
  o
}
