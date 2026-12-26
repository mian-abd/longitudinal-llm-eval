# S0, the auditor: hide the new models' answers on the old version, estimate them with every approach, compare with the truth. Rules: notes/s0_rules.md.
#   Rscript R/s0_compare.R tune                  options of method I on the two building sets
#   Rscript R/s0_compare.R run|half|small [SET ...] [draws=2000] [merge]     complete tables | half of all answers missing | 12 + 12 models and 300 + 300 questions
# Output: results/s0_{tune,run,half,small}_{average,models}.csv
source("R/predict_correct.R"); suppressPackageStartupMessages(library(parallel)); rms <- function(x) sqrt(mean(x^2, na.rm = TRUE))
A <- commandArgs(TRUE); MODE <- A[1]; stopifnot(MODE %in% c("tune", "run", "half", "small")); n0 <- grep("^draws=", A, value = TRUE); DRAWS <- if (length(n0)) as.integer(sub("draws=", "", n0)) else 2000L
CORES <- as.integer(Sys.getenv("CORES", "8")); ALL <- c("open134", "hosted42", "chat142", "livebench", "gsm_direct", "gsm_steps"); SETS <- intersect(ALL, A[-1]); if (!length(SETS)) SETS <- if (MODE == "tune") ALL[1:2] else ALL
BUD <- c(100, 300, 1000, 3000); S <- lapply(setNames(SETS, SETS), function(s) readRDS(sprintf("data/store/%s.rds", s)))

# One division of the models into old and new. Returns only what an estimator may see, plus the truth in its own slot.
divide <- function(s, split) {
  n <- nrow(s$old); o <- if (split == "date") split_date(s$models$date, s$models$model) else split_families(s$models$family); old <- which(o); new <- which(!o); Xo <- s$old; Xn <- s$new; qo <- s$qo; qn <- s$qn; tg <- s$target
  if (MODE == "small") { old <- pick_models(12L, "families", rowMeans(Xo[old, ]), s$models$family[old]) |> (\(i) old[i])(); new <- sort(new[sample.int(length(new), min(12L, length(new)))]); kq <- which(!is.na(qn$partner)); kq <- kq[sample.int(length(kq), min(100L, length(kq)))]
    jn <- unique(c(kq, sample.int(ncol(Xn), min(300L, ncol(Xn))))); jn <- sort(jn[seq_len(min(300L, length(jn)))]); pt <- unique(qn$partner[jn]); pt <- pt[!is.na(pt)]; jo <- unique(c(pt, tg[sample.int(length(tg), min(300L, length(tg)))])); jo <- sort(jo[seq_len(min(max(300L, length(pt)), length(jo)))])
    Xo <- Xo[, jo]; qo <- qo[jo]; tg <- which(jo %in% tg); Xn <- Xn[, jn]; qn <- qn[jn]; qn[, partner := match(partner, jo)] }
  T1 <- Xo[old, ]; T2 <- Xn[new, ]; if (MODE == "half") { T1[runif(length(T1)) < .5] <- NA; T2[runif(length(T2)) < .5] <- NA }
  same <- identical(s$name, "livebench"); fA <- rasch_gaps(T1); fN <- rasch_gaps(T2); k <- which(!is.na(qn$partner))
  list(old = old, new = new, A = fA, N = fN, T2 = T2, target = tg, so = qo$subject, sn = qn$subject, fam = s$models$family[old], fam_new = s$models$family[new], old_scores = 100 * rowMeans(T1, na.rm = TRUE), pool = if (same) which(is.na(qn$partner)) else seq_len(ncol(Xn)),
       kept = k, partner = qn$partner[k], unchanged = qn$change[k] == "none", re = function(g, j) Xn[cbind(old[g], j)], ask = function(g, j) Xo[cbind(new[g], tg[j])], truth = rowMeans(Xo[new, tg, drop = FALSE]))
}
kept_shift <- function(d, w) { p <- d$partner[w]; u <- unique(p); bn <- d$N$b[d$kept[w]]; if (length(u) < length(p)) bn <- as.numeric(tapply(bn, factor(p, u), mean)); link(d$A$b[u], bn, "SL")[["B"]] }
inside <- function(l, h, t) l <= t & t <= h
one <- function(d, P1, P2, Q) {
  G <- length(d$new); J <- length(d$target); t <- d$truth; tb <- mean(t); L <- list(); M <- list(); f <- function(b) P1$sum(rep(b, G)) / J; put <- function(n, est, lo = NA, hi = NA) L[[n]] <<- c(err = est - tb, cover = if (is.na(lo)) NA else inside(lo, hi, tb), half = (hi - lo) / 2); mod <- function(n, est, lo = rep(NA, G), hi = rep(NA, G)) M[[n]] <<- c(rmse = rms(est - t), cover = mean(inside(lo, hi, t)), half = mean(hi - lo) / 2)
  a <- plan_back(G, J, Q); y0 <- d$ask(a$g, a$j); a[, y := y0]
  x <- plain_average(P1, a); put("G random answers", x$est, x$low, x$high); own <- rep(NA_real_, G); v <- tapply(a$y, a$g, mean); own[as.integer(names(v))] <- v; if (!anyNA(own)) mod("own answers only", own)
  for (w in 1:2) { P <- list(P1, P2)[[w]]; tag <- c("", ", by subject")[w]; x <- correct_average(P, a); put(paste0("H prediction corrected", tag), x$est, x$low, x$high); mod(paste0("one shift for all", tag), P$sum(rep(x$shift, G)) / J)
    x <- correct_models(P, a); mod(paste0("I own deviations", tag), x$est, x$low, x$high); put(paste0("I average", tag), x$average, x$average - 1.96 * x$average_se, x$average + 1.96 * x$average_se)
    s1 <- uniroot(function(b) mean(P$sum(rep(b, G))) / J - tb, c(-10, 10), extendInt = "yes")$root; r <- t - P$sum(rep(s1, G)) / J; noise <- mean(P$slope(rep(s1, G))) / J^2; M[[paste0("size", tag)]] <- c(told = x$size, real = sqrt(max(0, sum(r^2) / (G - 1) - noise)), raw = NA) }
  # J: second half of the budget goes to the questions that say most about each model
  i <- a[, .I[seq_len(ceiling(.N / 2))], by = g]$V1; a1 <- a[i]; z <- correct_models(P2, a1)$d; b <- rbindlist(lapply(seq_len(G), function(h) { m <- sum(a$g == h) - sum(a1$g == h); if (m < 1) return(NULL); p <- P2$th[h, P2$s] + z[h] - P2$b; p[a1$j[a1$g == h]] <- 99; data.table(g = h, j = order(abs(p) + runif(J, 0, 1e-6))[seq_len(m)]) }))
  if (nrow(b)) { y1 <- d$ask(b$g, b$j); b[, y := y1]; x <- correct_models(P2, rbind(a1[, .(g, j, y)], b)); mod("J picked questions, by subject", x$est, x$low, x$high); put("J average, by subject", x$average, x$average - 1.96 * x$average_se, x$average + 1.96 * x$average_se) }
  w <- plan_forward(d$old_scores, d$fam, d$pool, Q); y2 <- d$re(w$g, w$j); w[, y := y2]; b <- forward_shift(d$A, d$N, w); x <- forward_interval(d$A, d$N, w, d$fam, d$fam_new); put("F old models rerun", mean(f(b)), mean(f(x$shift - 1.96 * x$se)), mean(f(x$shift + 1.96 * x$se))); put("F with family differences", mean(f(x$shift)), mean(f(x$shift - 1.96 * x$se)), mean(f(x$shift + 1.96 * x$se))); mod("F old models rerun", f(b))
  w <- plan_forward(d$old_scores, d$fam, d$pool, Q, 10L, TRUE); y3 <- d$re(w$g, w$j); w[, y := y3]; b <- forward_shift(d$A, d$N, w); put("B 10 old models, same questions", mean(f(b))); mod("B 10 old models, same questions", f(b))
  b <- d$kept1; put("E kept questions", mean(f(b))); mod("E kept questions", f(b)); if (!is.na(d$kept2)) { put("E unchanged questions", mean(f(d$kept2))); mod("E unchanged questions", f(d$kept2)) }
  z <- function(X, kind) data.table(kind = kind, way = names(X), v1 = vapply(X, `[[`, 0, 1), v2 = vapply(X, `[[`, 0, 2), v3 = vapply(X, `[[`, 0, 3)); rbind(z(L, "average"), z(M, "models"))[, answers := Q]
}
prep <- function(s, split) { d <- divide(s, split); d$kept1 <- kept_shift(d, rep(TRUE, length(d$kept))); d$kept2 <- if (sum(d$unchanged) >= 20) kept_shift(d, d$unchanged) else NA; P <- lapply(c(FALSE, TRUE), function(z) predictor(d$A, d$N, d$T2, d$target, d$so, d$sn, z)); list(d = d, P = P) }

if (MODE == "tune") {
  V <- if ("round3" %in% A) data.table(subject = c(FALSE, TRUE, TRUE), slope = c(.1, .1, 0), scale = NA_real_, prior = "normal") else if ("round2" %in% A) rbind(CJ(subject = TRUE, slope = c(0, .1, .25), scale = c(.1, .15, .25), prior = "normal"), CJ(subject = TRUE, slope = c(0, .1, .25), scale = c(.05, .1, .2), prior = "cauchy")) else CJ(subject = c(FALSE, TRUE), slope = c(0, .25, .5), scale = c(.25, .5, 1), prior = "normal")
  g <- rbind(CJ(set = SETS, split = "date", seed = 1:200), CJ(set = SETS, split = "family", seed = 1:200)); g <- g[sample(.N)]
  R <- rbindlist(mclapply(seq_len(nrow(g)), function(i) { set.seed(7000 + g$seed[i]); e <- prep(S[[g$set[i]]], g$split[i]); d <- e$d; G <- length(d$new); J <- length(d$target)
    rbindlist(lapply(c(300, 1000), function(Q) { a <- plan_back(G, J, Q); y0 <- d$ask(a$g, a$j); a[, y := y0]; rbindlist(lapply(seq_len(nrow(V)), function(k) { x <- if (is.na(V$scale[k])) correct_models(e$P[[1 + V$subject[k]]], a, V$slope[k]) else correct_models(e$P[[1 + V$subject[k]]], a, V$slope[k], V$scale[k], prior = V$prior[k]); data.table(V[k], answers = Q, rmse = rms(x$est - d$truth), cover = mean(inside(x$low, x$high, d$truth)), avg = x$average - mean(d$truth), avg_cover = abs(x$average - mean(d$truth)) < 1.96 * x$average_se) })) }))[, `:=`(set = g$set[i], split = g$split[i])] }, mc.cores = CORES))
  Z <- R[, .(model_error = 100 * rms(rmse), model_cover = 100 * mean(cover), average_error = 100 * rms(avg), average_cover = 100 * mean(avg_cover)), by = .(set, split, answers, subject, slope, scale, prior)][order(set, split, answers, subject, slope, prior, scale)]
  fwrite(Z[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)], sprintf("results/s0_tune%s.csv", if ("round3" %in% A) 3 else if ("round2" %in% A) 2 else 1)); options(width = 180); print(dcast(Z, slope + prior + scale + subject ~ set + split + answers, value.var = c("model_error", "model_cover")), digits = 3, nrows = 200); quit()
}
PER <- if (MODE == "run") 10L else if (MODE == "half") 20L else 2L                          # draws of answers per division (the date division is always the same models)
out <- list(); for (s in SETS) { t0 <- Sys.time(); g <- CJ(split = c("date", "family"), block = seq_len(ceiling(DRAWS / PER)))
  R <- mclapply(seq_len(nrow(g)), function(i) { set.seed(1e5 + 7 * i); e <- prep(S[[s]], g$split[i]); rbindlist(lapply(seq_len(PER), function(r) rbindlist(lapply(BUD[BUD <= length(e$d$new) * length(e$d$target) / 2 | BUD == 100], function(Q) one(e$d, e$P[[1]], e$P[[2]], Q)))))[, `:=`(split = g$split[i], block = i)] }, mc.cores = CORES, mc.preschedule = FALSE)
  bad <- !vapply(R, is.data.table, TRUE); if (any(bad)) cat(s, "failed blocks:", sum(bad), as.character(R[bad][[1]]), "\n"); out[[s]] <- rbindlist(R[!bad])[, set := s]; cat(s, format(Sys.time() - t0), "\n") }
R <- rbindlist(out); F <- sprintf("data/derived/s0_%s.rds", MODE); if ("merge" %in% A) R <- rbind(readRDS(F)[!set %in% SETS], R); saveRDS(R, F); rd <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)]; options(width = 200)
a <- R[kind == "average", .(draws = .N, error = 100 * rms(v1), mean_error = 100 * mean(v1), covers = 100 * mean(v2), half_width = 100 * mean(v3)), by = .(set, split, answers, way)]; fwrite(rd(a), sprintf("results/s0_%s_average.csv", MODE))
m <- R[kind == "models" & !way %like% "^size", .(draws = .N, error = 100 * rms(v1), covers = 100 * mean(v2), half_width = 100 * mean(v3)), by = .(set, split, answers, way)]; fwrite(rd(m), sprintf("results/s0_%s_models.csv", MODE))
z <- R[way %like% "^size", .(told = 100 * mean(v1), real = 100 * mean(v2), typical_miss = 100 * rms(v1 - v2)), by = .(set, split, answers, way)]; fwrite(rd(z), sprintf("results/s0_%s_size.csv", MODE))
