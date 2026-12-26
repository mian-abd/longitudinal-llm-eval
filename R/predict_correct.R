# Predict, then correct: planner, predictor and correctors of plan v4, section 6. Used by R/s0_*.R. Description for a second program: notes/s0_method.md.
# Correctors only ever receive the two tables and the answers that were asked. Everything is on the old version's scale.
source("R/linking_functions.R"); source("R/bridge_methods.R")

# --- Tables with gaps: Rasch by joint maximum likelihood, mean ability zero (same rules as rasch(), edge = TRUE) ------------------
rasch_gaps <- function(X, tol = 1e-5, maxit = 300) {
  O <- !is.na(X); if (all(O)) { f <- rasch(X, edge = TRUE); return(f[c("theta", "b")]) }
  s <- colSums(X, na.rm = TRUE); n <- colSums(O); r <- rowSums(X, na.rm = TRUE); stopifnot(n > 0); ok <- s > 0 & s < n; O1 <- O[, ok] * 1; s1 <- s[ok]; J <- rowSums(O1); r1 <- pmin(pmax(rowSums(X[, ok], na.rm = TRUE), .5), J - .5)
  th <- qlogis(r1 / J); th <- th - mean(th); b <- -qlogis(s1 / n[ok]) + drop(crossprod(O1, th)) / n[ok]; cl <- function(x) pmax(pmin(x, 1), -1)
  for (i in seq_len(maxit)) {
    P <- plogis(outer(th, b, "-")) * O1; W <- P * (1 - P); b1 <- b - cl((s1 - colSums(P)) / colSums(W))
    P <- plogis(outer(th, b1, "-")) * O1; t1 <- th + cl((r1 - rowSums(P)) / rowSums(P * (1 - P))); m <- mean(t1); t1 <- t1 - m; b1 <- b1 - m
    d <- max(abs(b1 - b), abs(t1 - th)); th <- t1; b <- b1; if (d < tol) break
  }
  stopifnot(d < 1e-2); out <- rep(NA_real_, ncol(X)); out[ok] <- b
  if (any(!ok)) { E <- O[, !ok, drop = FALSE] * 1; se <- (s * (n - 1) / n + .5)[!ok]; lo <- rep(-30, ncol(E)); hi <- rep(30, ncol(E))              # everyone or no one right: half an answer short, by bisection
    for (i in 1:45) { mid <- (lo + hi) / 2; up <- colSums(plogis(outer(th, mid, "-")) * E) > se; lo[up] <- mid[up]; hi[!up] <- mid[!up] }; out[!ok] <- (lo + hi) / 2 }
  list(theta = th, b = out)
}

# --- Predictor ----------------------------------------------------------------------------------------------------------------------
# A: fit of the old models on the old version, N: fit of the new models on the new version, X2: the new models' table (for abilities by subject).
# Returns abilities by subject (th), how much abilities differ between subjects (spread; corrected for being measured around each model's own mean), difficulties of the target questions (b), their subjects (s), the squared error with which each ability is known
# (noise; from the number of questions answered), and a fast score curve.
predictor <- function(A, N, X2, target, so, sn, by_subject = TRUE) {
  G <- length(N$theta); u <- sort(unique(so[target])); th <- matrix(N$theta, G, length(u)); sds <- NULL; O <- !is.na(X2); P <- plogis(outer(N$theta, N$b, "-")); noise <- 1 / rowSums(P * (1 - P) * O); w <- tabulate(match(so[target], u), length(u)) / length(target); vk <- matrix(0, G, length(u))
  if (by_subject && length(unique(sn)) > 1) for (k in seq_along(u)) { j <- which(sn == u[k]); if (length(j) < 5) next
    y <- X2[, j, drop = FALSE]; O <- !is.na(y); y[!O] <- 0; d <- rep(0, G); v <- 0
    for (i in 1:6) { P <- plogis(outer(N$theta + d, N$b[j], "-")) * O; I <- pmax(rowSums(P * (1 - P)), 1e-6); S <- rowSums(y - P); z <- d + pmax(pmin(S / I, 1), -1); v <- max(0, mean((z - mean(z))^2 * G / (G - 1) - 1 / I)); d <- z * v / (v + 1 / I) }
    th[, k] <- N$theta + d; sds <- c(sds, sqrt(v)); vk[, k] <- v / (v * I + 1) }
  noise <- pmax(noise, drop(vk %*% w^2))                                                                                                                       # each deviation shrunk by its reliability
  b <- A$b[target]; s <- match(so[target], u); g <- seq(-14, 14, .02)
  cur <- lapply(seq_along(u), function(k) { x <- b[s == k]; if (length(unique(x)) > 3000) x <- round(x, 2); q <- unique(x); m <- tabulate(match(x, q), length(q)); P <- plogis(outer(g, q, "-")); cbind(drop(P %*% m), drop((P * (1 - P)) %*% m)) })
  at <- function(d, w) { tot <- rep(0, G); for (k in seq_along(u)) { z <- (pmax(pmin(th[, k] + d, 13.9), -13.9) + 14) / .02; i <- floor(z); f <- z - i; tot <- tot + cur[[k]][i + 1, w] * (1 - f) + cur[[k]][i + 2, w] * f }; tot }
  list(th = th, noise = noise, spread = if (length(sds) > 1) sqrt(mean(sds^2) * length(sds) / (length(sds) - 1)) else 0, b = b, s = s, G = G, J = length(b), level = drop(th %*% tabulate(s, length(u))) / length(b), sum = function(d) at(d, 1), slope = function(d) at(d, 2))
}
eta <- function(P, g, j) P$th[cbind(g, P$s[j])] - P$b[j]

# --- Planner ------------------------------------------------------------------------------------------------------------------------
# Back bridge: Q pairs of a new model (1..G) and an old question (1..J), the same number per model give or take one, questions at random.
plan_back <- function(G, J, Q) { Q <- min(Q, floor(G * J / 2)); m <- rep(Q %/% G, G); x <- Q - sum(m); if (x) { i <- sample(G, x); m[i] <- m[i] + 1L }
  data.table(g = rep(seq_len(G), m), j = unlist(lapply(m, function(k) sample.int(J, k))), chance = Q / (G * J)) }
# Forward bridge: k old models spread over ability and families, each on its own random new questions (pool), or all on the same ones.
plan_forward <- function(old_scores, fam, pool, Q, k = 30L, same = FALSE) { k <- min(k, length(old_scores)); q <- min(max(1L, as.integer(round(Q / k))), length(pool)); i <- pick_models(k, "families", old_scores, fam)
  if (same) { j <- rep(pool[sample.int(length(pool), q)], k) } else j <- unlist(lapply(seq_len(k), function(z) pool[sample.int(length(pool), q)])); data.table(g = rep(i, each = q), j = j) }

# --- Correctors ---------------------------------------------------------------------------------------------------------------------
fit_shift <- function(e, y) { a <- 0; for (i in 1:50) { p <- plogis(e + a); d <- (sum(y - p) + 0) / max(sum(p * (1 - p)), 1e-6); d <- max(min(d, 1), -1); a <- a + d; if (abs(d) < 1e-8 || abs(a) > 12) break }; a }
# H. Average of the new models on the old version. One shift is fitted to the answers, so the average leftover is zero and the answer is the average prediction.
# The interval comes from the leftovers y - p and does not assume that the prediction is right.
correct_average <- function(P, a) { e <- eta(P, a$g, a$j); s <- fit_shift(e, a$y); r <- a$y - plogis(e + s); Q <- nrow(a); est <- mean(P$sum(s)) / P$J + mean(r)
  se <- sqrt(sum((r - mean(r))^2) / (Q - 2) / Q * (1 - Q / (P$G * P$J))); h <- qt(.975, Q - 2) * se; list(est = est, low = est - h, high = est + h, se = se, shift = s) }
# G. The same from the answers alone.
plain_average <- function(P, a) { Q <- nrow(a); m <- mean(a$y); h <- qt(.975, Q - 1) * sqrt(var(a$y) / Q * (1 - Q / (P$G * P$J))); list(est = m, low = m - h, high = m + h) }

# I. Every model's own score. Model g's answers follow ability - difficulty + a + c * (its level) + u_g, with u_g normal, variance tau^2 + the known error of g's ability. Asked answers are kept as they are and
# the others are predicted. tau is averaged over a grid, so not knowing it widens the interval. Its prior is half normal; the scale is how much abilities differ between
# subjects in the new version, which is known for free (at least 0.15; 0.2 if there are no subjects). c is held near 0 by a normal prior with sd `slope_sd` (0 = no slope).
TAU <- c(.01, .05, .1, .15, .2, .25, .3, .37, .45, .55, .67, .82, 1, 1.25, 1.6, 2.1)
correct_models <- function(P, a, slope_sd = .1, tau_scale = if (P$spread > 0) max(.15, P$spread) else .2, taus = TAU, prior = c("normal", "cauchy")) {
  prior <- match.arg(prior); lp <- if (prior == "normal") -taus^2 / (2 * tau_scale^2) else -log1p((taus / tau_scale)^2); a <- a[order(a$g), ]; e <- eta(P, a$g, a$j); y <- a$y; G <- P$G; gi <- a$g; end <- cumsum(tabulate(gi, G)) + 1L; beg <- c(1L, end[-G]); add <- function(v) { v <- c(0, cumsum(v)); v[end] - v[beg] }; z <- P$level - mean(P$level); if (sd(z) > 0) z <- z / sd(z) else z[] <- 0
  use <- slope_sd > 0; al <- fit_shift(e, y); ct <- 0; u <- rep(0, G); Z <- if (use) cbind(1, z) else cbind(rep(1, G)); pr <- if (use) diag(c(0, 1 / slope_sd^2)) else matrix(0); f0 <- if (use) c(al, 0) else al; u0 <- u
  R <- lapply(taus, function(tau) { it2 <- 1 / (tau^2 + P$noise); f <- f0; u <- u0                                                       # start from the previous tau
    for (i in 1:30) { d <- drop(Z %*% f) + u; p <- plogis(e + d[gi]); S <- add(y - p); W <- add(p * (1 - p)); D <- W + it2; gu <- S - u * it2; gf <- drop(crossprod(Z, S)) - drop(pr %*% f)
      M <- crossprod(Z, Z * (W - W^2 / D)) + pr; sf <- solve(M, gf - drop(crossprod(Z, W / D * gu))); su <- (gu - W * drop(Z %*% sf)) / D; k <- min(1, 1 / max(abs(sf), abs(su))); f <- f + k * sf; u <- u + k * su; if (k == 1 && max(abs(sf), abs(su)) < 1e-6) break }
    f0 <<- f; u0 <<- u; d <- drop(Z %*% f) + u; q <- e + d[gi]; ll <- sum(y * q - log1p(exp(q))) - sum(u^2 * it2) / 2 + .5 * sum(log(it2)) - .5 * sum(log(D)) - .5 * as.numeric(determinant(M)$modulus) - if (use) f[2]^2 / (2 * slope_sd^2) else 0
    Vi <- solve(M); T <- Z * (it2 / D); vd <- 1 / D + rowSums((T %*% Vi) * T)                                                                    # variance of a + c z + u; T: what is left of the fixed part after u adapts
    p <- plogis(q); un <- P$sum(d) - add(p); sl <- pmax(P$slope(d) - add(p * (1 - p)), 0); m <- (add(y) + un) / P$J; h <- sl / P$J; av <- drop(crossprod(T, h)) / G
    list(ll = ll, m = m, v = h^2 * vd + sl / P$J^2, av = mean(m), vav = sum(h^2 / D) / G^2 + drop(av %*% Vi %*% av) + sum(sl) / (P$J * G)^2, size = sqrt(tau^2 + mean(P$noise)) * mean(P$slope(d)) / P$J, d = d) })
  w <- vapply(R, `[[`, 0, "ll") + lp + log(c(diff(taus), diff(taus)[length(taus) - 1])); w <- exp(w - max(w)); w <- w / sum(w); M <- sapply(R, `[[`, "m"); V <- sapply(R, `[[`, "v"); m <- drop(M %*% w); v <- drop(V %*% w) + drop((M - m)^2 %*% w)
  av <- vapply(R, `[[`, 0, "av"); A <- sum(av * w); va <- sum(vapply(R, `[[`, 0, "vav") * w) + sum((av - A)^2 * w)
  list(est = m, se = sqrt(v), low = m - 1.96 * sqrt(v), high = m + 1.96 * sqrt(v), average = A, average_se = sqrt(va), size = sum(w * vapply(R, `[[`, 0, "size")), tau = sum(w * taus), weights = w, d = drop(sapply(R, `[[`, "d") %*% w))
}

# F. Forward bridge: old models' answers to new questions. A: old models' fit, N: new models' fit. The interval allows families and models to react differently to the
# revision, with sizes learned from the old models, and carries that over to the new ones. fam: families of all old models, fam_new: of the new ones.
forward_shift <- function(A, N, a) -fit_shift(A$theta[a$g] - N$b[a$j], a$y)
forward_interval <- function(A, N, a, fam, fam_new, taus = c(.02, .08, .15, .25, .37, .55, .8), scale = .35) {
  e <- A$theta[a$g] - N$b[a$j]; y <- a$y; m <- unique(a$g); F <- unique(fam[m]); nm <- length(m); nf <- length(F); im <- match(a$g, m); fm <- match(fam[m], F); X <- cbind(1, outer(fm, seq_len(nf), "==") * 1, diag(nm)); w0 <- tabulate(match(fam_new, F), nf) / length(fam_new); out <- !fam_new %in% F
  wo <- if (any(out)) sum((table(fam_new[out]) / length(fam_new))^2) else 0; L <- c(1, w0, rep(0, nm)); g <- CJ(tf = taus, tm = taus); x <- c(fit_shift(e, y), rep(0, nf + nm))
  R <- lapply(seq_len(nrow(g)), function(k) { pr <- c(0, rep(1 / g$tf[k]^2, nf), rep(1 / g$tm[k]^2, nm))
    for (i in 1:30) { p <- plogis(e + drop(X %*% x)[im]); S <- drop(rowsum(y - p, im)); W <- drop(rowsum(p * (1 - p), im)); H <- crossprod(X, X * W); diag(H) <- diag(H) + pr; s <- solve(H, drop(crossprod(X, S)) - pr * x); k2 <- min(1, 1 / max(abs(s))); x <- x + k2 * s; if (max(abs(s)) < 1e-6) break }
    q <- e + drop(X %*% x)[im]; Vi <- solve(H); list(ll = sum(y * q - log1p(exp(q))) - sum(pr * x^2) / 2 + .5 * sum(log(pr[-1])) - .5 * as.numeric(determinant(H)$modulus), m = sum(L * x), v = drop(L %*% Vi %*% L) + g$tf[k]^2 * wo + g$tm[k]^2 / length(fam_new)) })
  w <- vapply(R, `[[`, 0, "ll") - (g$tf^2 + g$tm^2) / (2 * scale^2) + log(rep(c(.06, .065, .085, .11, .15, .215, .25), 7) * rep(c(.06, .065, .085, .11, .15, .215, .25), each = 7)); w <- exp(w - max(w)); w <- w / sum(w); mm <- vapply(R, `[[`, 0, "m"); m <- sum(w * mm)
  list(shift = -m, se = sqrt(sum(w * vapply(R, `[[`, 0, "v")) + sum(w * (mm - m)^2)))
}
