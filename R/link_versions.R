# Link a new version of a benchmark to the old one through models that took both.
#
#   Rscript R/link_versions.R OLD.csv NEW.csv [TARGET]     your data
#   Rscript R/link_versions.R selftest                     made-up answers with a known truth
#   Rscript R/link_versions.R calibrate                    is the stated error right on this project's data?
#
# OLD.csv, NEW.csv: columns model, question, correct (0 or 1); every model answers every question in its file.
# Models found in both files are the bridge. Questions with the same name in both files are the kept questions.
# TARGET: wanted error of a group average in points (default 2).
#
# It returns old-version scores for the models that took only the new one, the likely size of the error, how many
# more models to rerun for the target, and a warning if the kept questions became harder or easier.
# Link: equipercentile with 10 or more shared models, one shift in points with fewer (better on the development data).
source("R/bridge_methods.R")

# curve: use the equipercentile link. A resample can hold very few different scores; then only a shift can be fitted.
predict_old <- function(v, x, y, curve) pmin(pmax(if (curve && uniqueN(x) >= 3 && sd(y) > 0) equipercentile(v, x, y) else v + mean(y) - mean(x), 0), 100)

# Xo, Xn: 0/1 tables, models in rows (named), questions in columns (named).
link_versions <- function(Xo, Xn, target = 2, B = 400L) {
  both <- intersect(rownames(Xo), rownames(Xn)); only <- setdiff(rownames(Xn), both); k <- length(both)
  if (k < 2) stop("Rerun at least 2 old models on the new version (10 is better). Kept questions alone cannot show whether they changed.")
  if (!length(only)) stop("No model took only the new version, so there is nothing to predict.")
  curve <- k >= 10
  y <- 100 * rowMeans(Xo)[both]; x <- 100 * rowMeans(Xn)[both]; v <- 100 * rowMeans(Xn)[only]; p <- predict_old(v, x, y, curve)
  # Group error: draw the shared models and the new questions again. One model: also the scatter around the link, each
  # shared model predicted from the others.
  J <- ncol(Xn); b <- replicate(B, { i <- both[sample.int(k, replace = TRUE)]; j <- sample.int(J, replace = TRUE); mean(predict_old(100 * rowMeans(Xn[only, j, drop = FALSE]), 100 * rowMeans(Xn[i, j, drop = FALSE]), y[i], curve)) })
  left <- vapply(seq_len(k), function(i) if (k > 2) y[i] - predict_old(x[i], x[-i], y[-i], curve) else NA_real_, 0)
  group <- sd(b); scatter <- sqrt(mean(left^2)); out <- list(shared = k, new_models = length(only), predicted = p, group_error = group, model_error = scatter,
    more_reruns = max(0L, as.integer(ceiling(k * (group / target)^2)) - k), outside = mean(v > max(x) | v < min(x)))
  # Kept questions, on the shared models only. Two tests: did they move together (average change per model), and did some
  # move while others did not (net flips per question larger than chance)?
  kept <- intersect(colnames(Xo), colnames(Xn))
  if (length(kept) >= 10) {
    D <- Xn[both, kept, drop = FALSE] - Xo[both, kept, drop = FALSE]; d <- 100 * rowMeans(D); q <- qt(.975, k - 1); se <- sd(d) / sqrt(k)
    m <- colSums(D); f <- colSums(abs(D)); uneven <- if (sum(f * (f - 1)) > 0) sum(m^2 - f) / sqrt(2 * sum(f * (f - 1))) else 0
    out$kept <- length(kept); out$kept_move <- mean(d); out$kept_give <- q * se
    out$kept_says <- if ((abs(mean(d)) > 1 && abs(mean(d)) > q * se) || uneven > 3) "changed" else if (k < 5 || q * se > 3) "cannot tell" else "no sign"
  }
  out
}
show_link <- function(r, target) {
  cat(sprintf("%d shared models link the versions for %d new ones.\n\nPredicted score on the old version:\n", r$shared, r$new_models)); for (m in names(sort(-r$predicted))) cat(sprintf("  %-50s %5.1f\n", m, r$predicted[m]))
  cat(sprintf("\nLikely error: %.1f points for the group average, about %s for one model.\n", r$group_error, if (is.na(r$model_error)) "unknown" else sprintf("%.1f", r$model_error)))
  if (r$more_reruns > 40) cat(sprintf("Far from the target of %.1f points. Rerun old models spread over the whole range of old scores, from the lowest to the highest.\n", target)) else if (r$more_reruns > 0) cat(sprintf("For %.1f points, rerun about %d more old models, spread over the range of old scores.\n", target, r$more_reruns)) else cat(sprintf("This meets the target of %.1f points.\n", target))
  if (r$shared < 10) cat("Fewer than 10 shared models: the stated error is itself uncertain.\n")
  if (r$outside > 0) cat(sprintf("%.0f%% of the new models score outside the range of the shared ones; their predictions are extrapolated.\n", 100 * r$outside))
  if (!is.null(r$kept)) cat(sprintf("%s%d kept questions, %+.1f points on the shared models (give or take %.1f): %s\n", if (r$kept_says == "changed") "WARNING: " else "", r$kept, r$kept_move, r$kept_give,
    c(changed = "they changed, do not use them as anchors.", "cannot tell" = "too few or too uneven models to tell whether they changed.", "no sign" = "no sign of a change.")[r$kept_says]))
}
as_table <- function(f) {
  d <- fread(f); stopifnot(all(c("model", "question", "correct") %in% names(d)), all(d$correct %in% 0:1)); if (anyDuplicated(d[, .(model, question)])) stop(f, ": a model answers a question twice")
  w <- dcast(d, model ~ question, value.var = "correct"); m <- as.matrix(w[, -1]); rownames(m) <- w$model; if (anyNA(m)) stop(f, ": some models did not answer every question"); m
}

a <- if (sys.nframe() == 0L) commandArgs(TRUE) else character(0)
if (length(a) && a[1] %in% c("selftest", "calibrate")) {
  suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9); rms <- function(x) sqrt(mean(x^2))
  summary_of <- function(R) R[, .(real_error = rms(error), stated_error = rms(stated), inside_2x = mean(abs(error) < 2 * stated), one_model_real = rms(model_real), one_model_stated = rms(model_stated), warned = mean(warned), cannot_tell = mean(unsure)), by = case]
  run <- function(Xo, Xn, old, new, i, j, kept_old, kept_new, case) {     # i: shared models, j: new questions they and the new models take
    P <- Xo; N <- Xn[c(i, new), j, drop = FALSE]; r <- link_versions(P[old, ], N, B = 200L); e <- r$predicted - 100 * rowMeans(Xo[names(r$predicted), ])
    data.table(case, error = mean(e), stated = r$group_error, model_real = rms(e), model_stated = r$model_error, warned = identical(r$kept_says, "changed"), unsure = identical(r$kept_says, "cannot tell"))
  }
}
if (length(a) && a[1] == "selftest") {
  one <- function(z, k, move) { n <- 80; J <- 600; th <- rnorm(n, rep(c(0, .5), each = 40)); b <- rnorm(J, 0, 1.2); dr <- function(b) matrix(as.integer(runif(n * J) < plogis(outer(th, b, "-"))), n, J, dimnames = list(sprintf("m%02d", 1:n), sprintf("q%03d", 1:J)))
    X <- dr(b); run(X, dr(b + if (move == "uneven") rep(c(-1.5, 1.5), J / 2) else as.numeric(move)), sprintf("m%02d", 1:40), sprintf("m%02d", 41:80), sprintf("m%02d", pick_models(k, "spread", 100 * rowMeans(X)[1:40], 1:40)), 1:300, 0, 0, sprintf("%2d shared models, questions moved: %s", k, move)) }
  G <- expand.grid(z = 1:300, k = c(2, 3, 5, 10), move = c("0", "1", "uneven"), stringsAsFactors = FALSE); R <- rbindlist(future_lapply(seq_len(nrow(G)), function(q) one(1, G$k[q], G$move[q]), future.seed = 5L)); S <- summary_of(R); print(S, digits = 2)
  X <- matrix(1L, 3, 3, dimnames = list(1:3, 1:3)); stopifnot(inherits(try(link_versions(X, X[1, , drop = FALSE] * 1L), silent = TRUE), "try-error"))
  t10 <- S[case %like% "^10"]; stopifnot(t10$real_error / t10$stated_error < 1.5, t10$real_error / t10$stated_error > .6, S[case %like% ": 0", warned] < .1, t10[case %like% ": (1|uneven)", warned] > .95, S[case %like% "^ [23]" & case %like% ": 0", cannot_tell] > .85)
  Y <- matrix(rep(c(1L, 0L), c(40, 60)), 8, 100, byrow = TRUE, dimnames = list(1:8, 1:100)); r <- link_versions(Y[1:6, ], Y); stopifnot(all(r$predicted >= 0 & r$predicted <= 100), is.finite(r$group_error))   # every model tied
  cat("SELFTEST PASS\n")
} else if (length(a) && a[1] == "calibrate") {
  R <- rbindlist(lapply(c(10, 5), function(K) rbindlist(lapply(c("pair", "template"), function(s) {
    D <- readRDS(sprintf("data/derived/%s.rds", s)); M <- D$models; w <- if (s == "pair") which(M$main_set) else seq_len(nrow(M)); M <- M[w]
    Xo <- D$X1[w, ]; Xn <- D$X2[w, ]; colnames(Xo) <- paste0("o", seq_len(ncol(Xo))); colnames(Xn) <- paste0("n", seq_len(ncol(Xn))); colnames(Xn)[D$map$i2] <- colnames(Xo)[D$map$i1]; rownames(Xo) <- rownames(Xn) <- M$model
    o0 <- split_date(M$hub_date, M$model); rbindlist(future_lapply(1:200, function(z) { date <- z <= 100; o <- if (date) o0 else split_families(M$family)
      i <- which(o)[pick_models(K, "families", 100 * rowMeans(Xo)[o], M$family[o])]; run(Xo, Xn, which(o), which(!o), i, sample(ncol(Xn), 300), 0, 0, paste(if (s == "pair") "development models," else "unseen models,", if (date) "date," else "family,", K, "shared")) }, future.seed = 6L)) }))))
  S <- summary_of(R); print(S, digits = 2); fwrite(S[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)], "results/tool_calibration.csv")
} else if (length(a) >= 2) {
  t <- if (length(a) > 2) as.numeric(a[3]) else 2; set.seed(1); show_link(link_versions(as_table(a[1]), as_table(a[2]), t), t)
} else if (sys.nframe() == 0L) cat(sub("^# ?", "", readLines("R/link_versions.R")[1:15]), sep = "\n")
