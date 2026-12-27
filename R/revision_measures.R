# What a revision does to scores: the measures and links of notes/design_v6.md. Functions only; R/revision_run.R applies them, R/test_revision_measures.R checks them.
# A set S: old, new (models x questions, 0 to 1), qo (id, subject, cluster), qn (id, subject, cluster, partner = column of old, change), models (model, family), answers ("rerun", "rescored", "copied").
source("R/linking_functions.R")
el <- function(share, n) log((share * n + .5) / ((1 - share) * n + .5))                 # empirical logit
sroot <- function(v) sign(v) * sqrt(abs(v))
clus <- function(q) if (is.null(q$cluster)) as.character(q$id) else as.character(q$cluster)
split_families <- function(f) { u <- unique(f); repeat { o <- f %in% u[runif(length(u)) < .5]; if (mean(o) >= .4 && mean(o) <= .6) return(o) } }
label <- function(S) { x <- S$qn$change; x[x == "none"] <- "untouched"; x }

# --- Kept pairs: one column per kept old question; several new copies are averaged ---------------------------------------
kept_pairs <- function(S) {
  k <- which(!is.na(S$qn$partner)); if (!length(k)) return(NULL); p <- S$qn$partner[k]; j <- sort(unique(p)); f <- factor(p, levels = j)
  new <- if (anyDuplicated(p)) t(rowsum(t(S$new[, k, drop = FALSE]), f) / as.vector(table(f))) else S$new[, k[match(j, p)], drop = FALSE]
  list(old = S$old[, j, drop = FALSE], new = unname(new), label = label(S)[k][match(j, p)], cluster = clus(S$qo)[j])
}

# --- M1: old minus new = change of kept questions + exchange. Points, one row per model; the parts add up exactly --------
shift_parts <- function(S) {
  k <- which(!is.na(S$qn$partner)); ko <- unique(S$qn$partner[k]); ro <- setdiff(seq_len(ncol(S$old)), ko); an <- setdiff(seq_len(ncol(S$new)), k); m <- function(X, j) rowMeans(X[, j, drop = FALSE])
  o <- rowMeans(S$old); n <- rowMeans(S$new); wr <- length(ro) / ncol(S$old); wa <- length(an) / ncol(S$new); if (!length(k)) return(data.table(total = 100 * (o - n), kept = NA_real_, removed = NA_real_, added = NA_real_, w_removed = wr, w_added = wa))
  Ko <- m(S$old, ko); Kn <- m(S$new, k); R <- if (length(ro)) wr * (m(S$old, ro) - Ko) else 0 * o; A <- if (length(an)) -wa * (m(S$new, an) - Kn) else 0 * o
  stopifnot(abs((o - n) - (Ko - Kn) - R - A) < 1e-9); data.table(total = 100 * (o - n), kept = 100 * (Ko - Kn), removed = 100 * R, added = 100 * A, w_removed = wr, w_added = wa)
}

# --- M2: change per label, and its true unevenness between questions: products between different families only -----------
cross_cov <- function(D, fam) { D <- D - rowMeans(D); f <- rowsum(D, fam); n <- as.vector(table(fam)[rownames(f)]); G <- nrow(D); (sum(colSums(D)^2) - sum(f^2)) / (G^2 - sum(n^2)) / (ncol(D) - 1) }
change_by_label <- function(S) {
  P <- kept_pairs(S); if (is.null(P)) return(NULL); G <- nrow(P$old); D <- P$old - P$new; l <- el(colMeans(P$old), G) - el(colMeans(P$new), G)
  one <- function(j, n) data.table(label = n, questions = length(j), points = 100 * mean(D[, j]), logits = mean(l[j]), sigma_d = if (length(j) > 9) 100 * sroot(cross_cov(D[, j, drop = FALSE], S$models$family)) else NA_real_)
  rbind(one(seq_along(P$label), "all kept"), rbindlist(lapply(sort(unique(P$label)), function(x) one(which(P$label == x), x))))
}

# --- M3: spread of models about the line, question noise removed --------------------------------------------------------
halves <- function(u, s) { a <- logical(length(u)); for (i in split(seq_along(u), s)) { i <- i[sample.int(length(i))]; n <- length(i); a[i[seq_len(n %/% 2 + (n %% 2) * (runif(1) < .5))]] <- TRUE }; setNames(a, u) }
spread <- function(S, B = 200, free = TRUE) {
  co <- clus(S$qo); cn <- clus(S$qn); i <- !is.na(S$qn$partner); cn[i] <- co[S$qn$partner[i]]; if (is.null(S$qn$cluster)) cn[!i] <- paste0("new:", cn[!i])
  u <- unique(data.table(c = c(co, cn), s = as.character(c(S$qo$subject, S$qn$subject))), by = "c"); if (max(table(u$s)) < 2) u$s <- "all"; G <- nrow(S$old)
  r <- replicate(B, { a <- halves(u$c, u$s); ho <- a[co]; hn <- a[cn]; if (min(sum(ho), sum(!ho), sum(hn), sum(!hn)) < 2) return(rep(NA_real_, 3))
    oa <- rowMeans(S$old[, ho, drop = FALSE]); ob <- rowMeans(S$old[, !ho, drop = FALSE]); na <- el(rowMeans(S$new[, hn, drop = FALSE]), sum(hn)); nb <- el(rowMeans(S$new[, !hn, drop = FALSE]), sum(!hn)); la <- el(oa, sum(ho)); lb <- el(ob, sum(!ho))
    b <- if (free) (cov(la, nb) + cov(lb, na)) / (2 * cov(na, nb)) else 1; ea <- la - b * na; eb <- lb - b * nb; s <- function(e) e - mean(e)
    pa <- 100 * (oa - plogis(mean(ea) + b * na)); pb <- 100 * (ob - plogis(mean(eb) + b * nb)); c(b, sum(s(pa) * s(pb)) / (G - 1 - free), sum(s(ea) * s(eb)) / (G - 1 - free)) })
  m <- rowMeans(r, na.rm = TRUE); data.table(slope = m[1], tau2 = m[2], tau2_logit = m[3])
}
# How alike models move on the identical questions: spread between models with question noise removed (two halves of the questions), and the share moving the way the mean does. Points.
movement <- function(S, B = 200) { P <- kept_pairs(S); u <- if (is.null(P)) FALSE else P$label == "untouched"; if (sum(u) < 20) return(data.table(moved = NA_real_, moved_sd = NA_real_, moved_same_way = NA_real_)); D <- 100 * (P$old - P$new)[, u, drop = FALSE]; k <- ncol(D); m <- rowMeans(D)
  v <- mean(replicate(B, { i <- sample.int(k, k %/% 2); cov(rowMeans(D[, i, drop = FALSE]), rowMeans(D[, -i, drop = FALSE])) })); data.table(moved = mean(m), moved_sd = sroot(v), moved_same_way = if (all(m == 0)) NA_real_ else mean(sign(m) == sign(mean(m)))) }
raw_distance <- function(S) { x <- el(rowMeans(S$new), ncol(S$new)); o <- rowMeans(S$old); f <- lm(el(o, ncol(S$old)) ~ x); 100 * (o - plogis(fitted(f))) }   # what a user of published scores suffers
subset_models <- function(S, g) { S$old <- S$old[g, , drop = FALSE]; S$new <- S$new[g, , drop = FALSE]; S$models <- S$models[g]; S }
eff_families <- function(fam) { n <- table(fam); sum(n)^2 / sum(n^2) }
spread_interval <- function(S, B = 60, ...) {                                             # jackknife over families on log tau^2; approximate, only with 5 or more effective families
  f <- unique(S$models$family); k <- eff_families(S$models$family); t0 <- spread(S, 2 * B, ...)$tau2; j <- vapply(f, function(x) spread(subset_models(S, S$models$family != x), B, ...)$tau2, 0); o <- data.table(tau_low = NA_real_, tau_high = NA_real_, loo_low = sroot(min(j)), loo_high = sroot(max(j)), eff_families = k)
  if (k >= 5 && t0 > 0 && all(j > 0)) { n <- length(f); l <- log(j); h <- qt(.975, k - 1) * sqrt((n - 1) / n * sum((l - mean(l))^2)); o[, `:=`(tau_low = sqrt(t0 * exp(-h)), tau_high = sqrt(t0 * exp(h)))] }
  o
}

# --- M0: nothing changed. Kept pairs swap forms with probability 1/2, removed and added are pooled and dealt again -------
# If questions were only removed (or only added), which ones were removed (added) is drawn at random; whole clusters are not kept together.
swap_unevenness <- function(S) { P <- kept_pairs(S); D <- P$old - P$new; f <- S$models$family; F <- unique(f); W <- matrix(sample(c(-1, 1), length(F) * ncol(D), TRUE), length(F)); 100 * sroot(cross_cov(D * W[match(f, F), ], f)) }   # here the swap is drawn for each family and question
swap_set <- function(S) {
  k <- which(!is.na(S$qn$partner)); old <- S$old; new <- S$new; if (length(k)) { k1 <- k[!duplicated(S$qn$partner[k])]; s <- k1[runif(length(k1)) < .5]; p <- S$qn$partner[s]; old[, p] <- S$new[, s]; new[, s] <- S$old[, p] }
  ro <- setdiff(seq_len(ncol(old)), S$qn$partner[k]); an <- setdiff(seq_len(ncol(new)), k)
  if (length(ro) && length(an)) { X <- cbind(S$old[, ro, drop = FALSE], S$new[, an, drop = FALSE])[, sample.int(length(ro) + length(an)), drop = FALSE]; old[, ro] <- X[, seq_along(ro)]; new[, an] <- X[, length(ro) + seq_along(an)] }
  if (length(ro) && !length(an)) { i <- sample.int(ncol(old), length(k)); X <- old; X[, S$qn$partner[k]] <- new[, k]; new[, k] <- X[, i]; S$qn$partner[k] <- i; old <- X }
  if (length(an) && !length(ro)) { i <- sample.int(ncol(new)); new <- new[, i]; S$qn <- S$qn[i]; old <- new[, match(seq_len(ncol(old)), S$qn$partner)]; j <- sample.int(ncol(new), ncol(old)); old <- new[, j]; S$qn$partner <- NA_integer_; S$qn$partner[j] <- seq_along(j); S$qo <- S$qo[rep(1, ncol(old))]; S$qo$id <- S$qn$id[j]; S$qo$subject <- S$qn$subject[j]; if (!is.null(S$qo$cluster)) S$qo$cluster <- S$qn$cluster[j] }
  S$old <- old; S$new <- new; S
}

# --- Links between two groups of models: old models took the old version only, new models the new one only ---------------
# No scale model is needed. Screens look at the difference of question logits between the groups (Angoff's delta plot); a constant gap between the groups does not matter to them.
# The link is a line on the logit scale from the score on the anchor questions to the old score, fitted on the old models and applied to the new ones.
screen_once <- function(d, se) { s <- mad(d); if (s == 0) abs(d - median(d)) == 0 else abs(d - median(d)) <= 2.7 * s }
screen_repeat <- function(d, se) { k <- rep(TRUE, length(d)); for (i in 1:50) { s <- mad(d[k]); if (s == 0) { k <- d == median(d[k]); break }; n <- abs(d - median(d[k])) <= 1.645 * s; if (identical(n, k)) break; k <- n }; k }
screen_trim <- function(d, se) { q <- quantile(d, c(.2, .8)); d >= q[1] & d <= q[2] }
screen_mode <- function(d, se) { h <- max(median(se), .1); x <- density(d, bw = h, n = 1024); abs(d - x$x[which.max(x$y)]) <= 1.645 * h }
SCREENS <- list("2.7 once" = screen_once, "1.645 repeated" = screen_repeat, "trim 20" = screen_trim, "mode" = screen_mode); MIN_ANCHORS <- 5
divisions <- function(fam, n = 200, seed = 1) { set.seed(seed); u <- replicate(3 * n, split_families(fam)); u <- unique(t(u)); u[seq_len(min(n, nrow(u))), , drop = FALSE] }   # each row: TRUE = old model
prep_links <- function(S) { P <- if (any(!is.na(S$qn$partner))) kept_pairs(S) else NULL; list(old = S$old, new = S$new, P = P, u = if (is.null(P)) NULL else P$label == "untouched", fam = S$models$family, rest = setdiff(seq_len(ncol(S$old)), S$qn$partner[which(S$qn$change == "none" & !is.na(S$qn$partner))]), fresh = is.na(S$qn$partner) | S$qn$change != "none") }   # rest: old questions without an identical one in the new version; fresh: new questions without an identical old one
# Which old models are rerun: as many families as possible, otherwise at random. One fixed number per model, division and draw, so that leaving a family out changes nothing else.
rerun_order <- function(fam, nd, draws = 20, seed = 1) { set.seed(seed); G <- length(fam); r <- matrix(runif(G * nd * draws), G); g <- match(fam, unique(fam)); n <- as.vector(table(factor(g))); st <- cumsum(c(0, n))[g]
  array(apply(r, 2, function(x) { o <- order(g, x); k <- integer(G); k[o] <- seq_len(G); k - st + x }), c(G, draws, nd)) }                                  # rank inside the family plus the number itself; the smallest are taken
links_fast <- function(L, div, g = rep(TRUE, nrow(L$old)), qk = NULL, qo = NULL, qn = NULL, reruns = c(10, 5, 20), rr = rerun_order(L$fam, nrow(div))) {   # g: models used; qk, qo, qn: kept pairs, old and new questions used
  old <- L$old[g, , drop = FALSE]; new <- L$new[g, , drop = FALSE]; rest <- seq_len(ncol(L$old)) %in% L$rest; if (!is.null(qo)) { old <- old[, qo, drop = FALSE]; rest <- rest[qo] }; fresh <- L$fresh; if (!is.null(qn)) { new <- new[, qn, drop = FALSE]; fresh <- fresh[qn] }
  div <- div[, g, drop = FALSE]; rr <- rr[g, , , drop = FALSE]; ok <- rowSums(div) >= 5 & rowSums(!div) >= 3; div <- div[ok, , drop = FALSE]; rr <- rr[, , ok, drop = FALSE]
  o <- rowMeans(old); y <- el(o, ncol(old)); n <- rowMeans(new); x <- x0 <- el(n, ncol(new)); nd <- nrow(div); G <- length(o)
  fit <- function(ax, i, y1 = y) { b <- cov(ax[i], y1[i]) / var(ax[i]); if (!is.finite(b)) b <- 0; c(mean(y1[i]) - b * mean(ax[i]), b) }; err <- function(cf, z, j, o1 = o) 100 * (mean(plogis(cf[1] + cf[2] * z[j])) - mean(o1[j]))
  R <- cbind("no link" = 100 * drop((!div) %*% (n - o)) / rowSums(!div)); one <- function(k, shift = FALSE, y1 = y, o1 = o, x = x0) vapply(seq_len(nd), function(d) { w <- which(div[d, ]); j <- !div[d, ]                       # over the draws: root mean square of the error, with the sign of the mean
    e <- vapply(seq_len(dim(rr)[2]), function(z) { i <- w[order(rr[w, z, d])[seq_len(min(k, length(w)))]]; err(if (shift) c(mean(y1[i] - x[i]), 1) else fit(x, i, y1), x, j, o1) }, 0); s <- sign(mean(e)); (if (s == 0) 1 else s) * sqrt(mean(e^2)) }, 0)
  for (k in reruns) R <- cbind(R, one(k)); colnames(R)[-1] <- sprintf("line, %d rerun", reruns); R <- cbind(R, "line, all rerun" = vapply(seq_len(nd), function(d) err(fit(x, div[d, ]), x, !div[d, ]), 0), "shift, 10 rerun" = one(10, TRUE))
  if (is.null(L$P)) return(R)
  A <- L$P$old[g, , drop = FALSE]; B <- L$P$new[g, , drop = FALSE]; u <- L$u; if (!is.null(qk)) { A <- A[, qk, drop = FALSE]; B <- B[, qk, drop = FALSE]; u <- u[qk] }; K <- length(u); no <- rowSums(div); nn <- rowSums(!div)
  po <- (div %*% A) / no; pn <- ((!div) %*% B) / nn; D <- el(po, no) - el(pn, nn); V <- sqrt(1 / (po * no + .5) + 1 / ((1 - po) * no + .5) + 1 / (pn * nn + .5) + 1 / ((1 - pn) * nn + .5))
  M <- c(list("all kept" = matrix(TRUE, nd, K)), lapply(SCREENS, function(f) t(vapply(seq_len(nd), function(d) f(D[d, ], V[d, ]), logical(K)))), list(untouched = matrix(u, nd, K, byrow = TRUE)))
  E <- vapply(M, function(m) { q <- rowSums(m); ax <- el(A %*% t(m) / rep(q, each = G), rep(q, each = G)); bx <- el(B %*% t(m) / rep(q, each = G), rep(q, each = G)); vapply(seq_len(nd), function(d) if (q[d] < MIN_ANCHORS) NA_real_ else err(fit(ax[, d], div[d, ]), bx[, d], !div[d, ]), 0) }, numeric(nd)); if (nd == 1) E <- t(E)
  null <- function(q) if (sum(q) < MIN_ANCHORS) rep(NA_real_, nd) else { ax <- el(rowMeans(A[, q, drop = FALSE]), sum(q)); vapply(seq_len(nd), function(d) err(fit(ax, div[d, ]), ax, !div[d, ]), 0) }
  rs <- if (sum(rest) < 20 || sum(u) < MIN_ANCHORS) matrix(NA_real_, nd, 3) else { o1 <- rowMeans(old[, rest, drop = FALSE]); y1 <- el(o1, sum(rest)); ax <- el(rowMeans(A[, u, drop = FALSE]), sum(u)); bx <- el(rowMeans(B[, u, drop = FALSE]), sum(u)); cbind(vapply(seq_len(nd), function(d) err(fit(ax, div[d, ], y1), bx, !div[d, ], o1), 0), one(10, FALSE, y1, o1), if (sum(fresh) < 90) NA_real_ else one(10, FALSE, y1, o1, el(rowMeans(new[, fresh, drop = FALSE]), sum(fresh)))) }
  cbind(R, E, "untouched, old form again" = null(u), "all kept, old form again" = null(rep(TRUE, K)), "rest: untouched" = rs[, 1], "rest: line, 10 rerun" = rs[, 2], "rest: line, 10 rerun, new part" = rs[, 3])   # the last one needs about 100 such questions (90, so that a block may be left out)
}
rms <- function(x) sqrt(mean(x^2, na.rm = TRUE))

# --- T1 and T2 with standard errors: jackknife over families plus jackknife over blocks of questions --------------------
blocks <- function(S, n = 20, seed = 1) { set.seed(seed); co <- clus(S$qo); cn <- clus(S$qn); i <- !is.na(S$qn$partner); cn[i] <- co[S$qn$partner[i]]; if (is.null(S$qn$cluster)) cn[!i] <- paste0("new:", cn[!i]); u <- unique(c(co, cn)); n <- min(n, length(u)); b <- setNames(sample(rep_len(seq_len(n), length(u))), u); list(o = b[co], n = b[cn], k = b[co[sort(unique(S$qn$partner[i]))]], count = n) }
jack <- function(f, S, L, cores = 4, deals = 5) {                                        # f(g, qk, qo, qn) -> named vector. How blocks fall into 20 groups is chance, so the variance is averaged over several deals (20 for the tests that decide)
  fam <- S$models$family; F <- unique(fam); G <- length(fam); all <- rep(TRUE, G); full <- f(all, NULL, NULL, NULL); v <- function(m) { n <- nrow(m); (n - 1) / n * colSums((m - rep(colMeans(m), each = n))^2) }
  a <- do.call(rbind, parallel::mclapply(F, function(x) f(fam != x, NULL, NULL, NULL), mc.cores = cores)); B <- lapply(seq_len(deals), function(d) blocks(S, seed = d)); J <- CJ(x = seq_len(B[[1]]$count), d = seq_len(deals))
  q <- do.call(rbind, parallel::mclapply(seq_len(nrow(J)), function(i) { b <- B[[J$d[i]]]; x <- J$x[i]; f(all, b$k != x, b$o != x, b$n != x) }, mc.cores = cores)); stopifnot("a part of the jackknife is missing" = is.numeric(a) && nrow(a) == length(F) && is.numeric(q) && nrow(q) == nrow(J)); vq <- Reduce(`+`, lapply(seq_len(deals), function(d) v(q[J$d == d, , drop = FALSE]))) / deals
  data.table(what = names(full), estimate = full, se_families = sqrt(v(a)), se_questions = sqrt(vq), df = eff_families(fam) - 1)[, se := sqrt(se_families^2 + se_questions^2)][]
}
LIMIT <- 2; REAL <- 1                                                                               # points: T1 and T2; T3; notes/design_v6.md section 7
tests <- function(S, n_div = 200, cores = 4, deals = 5) {
  L <- prep_links(S); div <- divisions(L$fam, n_div); rr <- rerun_order(L$fam, nrow(div)); u <- L$u; if (is.null(u) || !sum(u)) return(NULL); lo <- function(X, j, qk) { j <- if (is.null(qk)) j else j & qk; X[, j, drop = FALSE] }
  f <- function(g, qk, qo, qn) { E <- links_fast(L, div, g, qk, qo, qn, 10, rr); r <- apply(E, 2, rms); A <- lo(L$P$old[g, , drop = FALSE], u, qk); B <- lo(L$P$new[g, , drop = FALSE], u, qk)
    a <- r[c("rest: line, 10 rerun", "rest: line, 10 rerun, new part")]; if (!is.finite(a[2])) a[2] <- NA
    c("rest: untouched minus rerun" = r[["rest: untouched"]] - min(a, na.rm = !is.na(a[1])), "rest: error untouched" = r[["rest: untouched"]], "rest: error rerun, whole new score" = a[[1]], "rest: error rerun, new part" = a[[2]], "untouched minus rerun" = r[["untouched"]] - r[["line, 10 rerun"]], "change of untouched" = 100 * mean(A - B), "best screen minus untouched" = min(r[names(SCREENS)], na.rm = TRUE) - r[["untouched"]], "error untouched" = r[["untouched"]], "error rerun" = r[["line, 10 rerun"]]) }
  gr <- table(clus(S$qo)[L$rest]); gr <- if (length(gr)) sum(gr)^2 / sum(gr^2) else 0; left <- min(vapply(unique(L$fam), function(x) mean(rowSums(div[, L$fam != x, drop = FALSE]) >= 5 & rowSums(!div[, L$fam != x, drop = FALSE]) >= 3), 0))      # effective groups of edits in the rest; share of divisions left without the most important family
  o <- jack(f, S, L, cores, deals); o[startsWith(what, "rest"), df := pmin(df, max(gr, 1.5) - 1)]; o[, `:=`(low = estimate - qt(.95, df) * se, high = estimate + qt(.95, df) * se)]       # one-sided 95% each way
  data.table(set = S$name, answers = S$answers, setup = S$setup, models = nrow(S$old), touched = 1 - mean(u), untouched = sum(u), rest = length(L$rest), rest_groups = gr, divisions_left = left, share_of_old = sum(u) / ncol(S$old), o)
}
# Eligible: at least 100 identical questions, 30 models, answers rerun; T1 also 100 questions in the rest of the old version, from at least 5 effective groups of edits. T1 and T3 also need half of the divisions when any one family is taken out. T1 is judged on the rest, against the better of two reruns (whole new score, new questions only); T3 on the whole old score.
verdict <- function(o) { v <- function(w) o[what == w]; a <- v("rest: untouched minus rerun"); d <- v("untouched minus rerun"); m <- v("change of untouched"); e <- d$answers == "rerun" && d$untouched >= 100 && d$models >= 30
  c(T1 = if (d$setup != "same") "other set-up" else if (!e || d$rest < 100 || d$rest_groups < 5 || d$divisions_left < .5) "not eligible" else if (a$high < LIMIT) "holds" else if (a$low > LIMIT) "fails" else "undecided",
    T2 = if (d$setup != "changed") "same set-up" else if (!e) "not eligible" else if (abs(m$estimate) >= LIMIT && (m$low > 0 || m$high < 0)) "holds: they move" else if (m$low > -LIMIT && m$high < LIMIT) "fails: they stay" else "undecided",
    T3 = if (d$setup != "changed") "same set-up" else if (!e || d$divisions_left < .5) "not eligible" else if (d$estimate >= REAL && d$low > 0) "holds" else if (d$high < REAL) "fails" else "undecided") }

# --- Who enters: right on at least 2 points above chance on the old version. The new score never leaves a model out, because a collapse is part of the change ---
# Where some questions are answered by doing nothing (S$need marks the others), a model must be right on at least 2% of the others.
enter <- function(S, chance = 0) { k <- if (is.null(S$need)) 100 * rowMeans(S$old) >= 100 * chance + 2 else 100 * rowMeans(S$old[, S$need, drop = FALSE]) >= 2; o <- subset_models(S, which(k)); o$dropped <- S$models$model[!k]; o }
# Only one kind of question: with a call (calls = TRUE) or without. A link uses only the kinds that make up at least 5% of what it predicts.
only_kind <- function(S, calls = TRUE) { i <- which(S$need == calls); j <- which(S$need_new == calls); S$old <- S$old[, i, drop = FALSE]; S$new <- S$new[, j, drop = FALSE]; S$qo <- S$qo[i]; S$qn <- S$qn[j]; S$qn$partner <- match(S$qn$partner, i); S$need <- S$need[i]; S$need_new <- S$need_new[j]; S$name <- paste0(S$name, if (calls) "_calls" else "_nocalls"); S }
match_kinds <- function(S) { r <- setdiff(seq_len(ncol(S$old)), S$qn$partner[which(S$qn$change == "none")]); w <- mean(S$need[r]); if (w > .95) only_kind(S, TRUE) else if (w < .05) only_kind(S, FALSE) else S }   # the target is the rest of the old version (T1)
# Change of the identical questions: models that met the new set-up minus models that did not. Families that are in both groups leave both at once; degrees of freedom from the smaller group.
exposed_minus_control <- function(E, C, cores = 4) {
  S <- E; S$old <- rbind(E$old, C$old); S$new <- rbind(E$new, C$new); S$models <- rbind(E$models, C$models); x <- rep(c(TRUE, FALSE), c(nrow(E$old), nrow(C$old))); P <- kept_pairs(S); u <- P$label == "untouched"; D <- 100 * (P$old - P$new)
  o <- jack(function(g, qk, qo, qn) { m <- rowMeans(D[, if (is.null(qk)) u else u & qk, drop = FALSE]); c("exposed minus control" = mean(m[g & x]) - mean(m[g & !x])) }, S, NULL, cores); o[, df := min(eff_families(E$models$family), eff_families(C$models$family)) - 1]; o[, `:=`(low = estimate - qt(.95, df) * se, high = estimate + qt(.95, df) * se)][]
}
# Change of some questions whose surroundings changed, minus the change of the identical questions, for the same models on the same days. Each of these questions counts as its own block.
contrast <- function(S, subjects, cores = 4, against = NULL, placebo = FALSE) {   # against: only identical questions of these categories; placebo: only those of these questions that did not change either
  S$qo$cluster[S$qo$subject %in% subjects] <- as.character(S$qo$id[S$qo$subject %in% subjects]); P <- kept_pairs(S); s <- S$qo$subject[sort(unique(S$qn$partner))]; j <- s %in% subjects & (!placebo | P$label == "untouched"); u <- P$label == "untouched" & !s %in% subjects & (is.null(against) | s %in% against); D <- 100 * (P$old - P$new); stopifnot(sum(j) > 9, sum(u) > 9)
  o <- jack(function(g, qk, qo, qn) { k <- if (is.null(qk)) TRUE else qk; m <- function(i) mean(D[g, i & k]); c("these" = m(j), "identical ones" = m(u), "these minus identical ones" = m(j) - m(u)) }, S, NULL, cores); o[, `:=`(low = estimate - qt(.95, df) * se, high = estimate + qt(.95, df) * se, questions = sum(j), identical = sum(u))][]
}
CHANCE <- c(open134 = .25, chat142 = .25, hosted42 = .25, redux134 = .25); COLLAPSED <- c("0-hero/Matter-0.2-7B-DPO", "abhishek/autotrain-llama3-70b-orpo-v1")   # chat142c: the chat set without two runs that collapsed on the new version
load_set <- function(s) { S <- readRDS(sprintf("data/store/%s.rds", sub("^chat142c$", "chat142", s))); if (s == "chat142c") { S <- subset_models(S, which(!S$models$model %in% COLLAPSED)); S$name <- s }; enter(S, if (S$name %in% c(names(CHANCE), "chat142c")) CHANCE[[sub("c$", "", S$name)]] else 0) }
