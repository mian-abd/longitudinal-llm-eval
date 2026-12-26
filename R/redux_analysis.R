# Study A2 of plan v3: is a light revision (MMLU to MMLU-Redux) safe to link through the kept questions?
# Rules: notes/analysis_rules_v3.md section 4. No model is rerun: stored choices are graded with both keys.
# Output: results/redux_links.csv, results/redux_summary.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); r <- which(D$models$main_set); M <- D$models[r]; f <- M$family; map <- fread("results/redux_map.csv")
X1 <- D$X1[r, map$row_idx + 1L]; keep <- which(map$use != ""); X2 <- X1[, keep]; re <- which(map$use[keep] == "rekeyed")
for (i in seq_along(r)) {
  a <- fread(sprintf("data/runs/mmlu/%s__%s.csv.gz", gsub("/", "__", M$model[i]), M$run1[i]), select = c("correct", "pred"))[map$row_idx[keep] + 1L]
  stopifnot(a$correct == X2[i, ]); X2[i, re] <- as.integer(a$pred[re] == map$redux_key[keep][re])
}
rm(D); u <- map$use[keep] == "same"; rms <- function(x) sqrt(mean(x^2))
links <- function(old, new, w = rep(1, length(r)), edge = FALSE) {
  wo <- w[old]; wn <- w[new]; wm <- function(x, w) { k <- w > 0; sum(w[k] * x[k]) / sum(w) }
  A <- rasch(X1[old, ], wo, edge = edge); N <- rasch(X2[new, ], wn, edge = edge); gap <- wm(ability(X1[new, ], A$b), wn); th <- wm(N$theta, wn)
  right <- sum(is.na(A$b) & colSums(X1[old, ][wo > 0, , drop = FALSE]) > 0); tb <- table(A$b); b <- as.numeric(names(tb)); m <- as.numeric(tb)
  points <- function(B) wm(100 * (drop(plogis(outer(N$theta + B, b, "-")) %*% m) + right) / ncol(X1), wn) - wm(100 * rowMeans(X1[new, ]), wn)
  bo <- A$b[keep]; bn <- N$b; ok <- !is.na(bo) & !is.na(bn); s <- (bn - bo)[ok]; k <- ok; k[ok] <- screen_shift(s); lk <- function(k) link(bo[k], bn[k], "SL")[["B"]]
  o <- list("all kept" = c(lk(ok), sum(ok)), "outliers dropped" = c(lk(k), sum(k)), "trimmed 20%" = c(-mean(s, trim = .2), sum(ok)), "unchanged key only" = c(lk(ok & u), sum(ok & u)))
  raw <- wm(100 * rowMeans(X2[new, ]) - 100 * rowMeans(X1[new, ]), wn)
  rbind(rbindlist(lapply(names(o), function(z) data.table(method = z, anchors = o[[z]][2], error = th + o[[z]][1] - gap, points = points(o[[z]][1])))),
        data.table(method = "raw score", anchors = NA, error = NA, points = raw), fill = TRUE)
}
old <- split_date(M$hub_date, M$model); e <- links(which(old), which(!old))[, split := "date"]
fams <- unique(f); boot <- rbindlist(future_lapply(1:1000, function(i) tryCatch(links(which(old), which(!old), tabulate(sample(length(fams), replace = TRUE), length(fams))[match(f, fams)]), error = function(e) NULL), future.seed = 20261226L))
F <- rbindlist(future_lapply(1:100, function(i) { o <- split_families(f); links(which(o), which(!o))[, id := i] }, future.seed = 20261227L))
R <- merge(e, boot[, .(low = quantile(error, .025, na.rm = TRUE), high = quantile(error, .975, na.rm = TRUE), resamples = .N), by = method], by = "method", sort = FALSE)
R <- merge(R[, .(method, anchors, date_error = error, low, high, date_points = points, resamples)],
           F[, .(family_mean = mean(error), family_rmse = rms(error), family_points_rmse = rms(points)), by = method], by = "method", sort = FALSE)
dg <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 4) else v)]
fwrite(dg(R), "results/redux_links.csv"); print(R, digits = 2)
# How far did the questions move, for all 134 models together?
A <- rasch(X1, edge = TRUE)$b[keep]; B <- rasch(X2, edge = TRUE); s <- B$b - A
s <- s - median(s[u]); S <- data.table(what = c("old version questions", "new version questions", "corrected key", "mean score old", "mean score new", "rekeyed: right with old key", "rekeyed: right with new key", "shift of rekeyed, median logits"),
  value = round(c(ncol(X1), ncol(X2), length(re), 100 * mean(X1), 100 * mean(X2), 100 * mean(X1[, keep][, re]), 100 * mean(X2[, re]), median(s[!u])), 3))
fwrite(S, "results/redux_summary.csv"); print(S)
a <- R[method == "all kept"]; d <- R[method == "outliers dropped"]
cat("A1", if (abs(a$date_error) <= .1 && a$family_rmse <= .1) "SUPPORTED" else "NOT SUPPORTED", "| A2", if (abs(d$date_error) >= abs(a$date_error) && d$family_rmse >= a$family_rmse) "SUPPORTED" else "NOT SUPPORTED", "\n")

# Exploratory, added after seeing the result: how large is the error when nothing changes at all?
# Both versions are the 5,321 questions with an unchanged key; old and new groups answer the very same questions.
K1 <- X1; K2 <- X2; kk <- keep; uu <- u; X1 <- K1[, kk[uu]]; X2 <- X1; keep <- seq_len(ncol(X1)); u <- rep(TRUE, ncol(X1))
ctl <- function(edge) { e <- links(which(old), which(!old), edge = edge); G <- rbindlist(future_lapply(1:100, function(i) { o <- split_families(f); links(which(o), which(!o), edge = edge) }, future.seed = 20261227L))
  merge(e[, .(method, anchors, date_error = error, date_points = points)], G[, .(family_mean = mean(error), family_rmse = rms(error), family_points_rmse = rms(points), family_worst = max(abs(error))), by = method], by = "method", sort = FALSE)[, extremes := if (edge) "kept" else "left out"] }
C <- rbind(ctl(FALSE), ctl(TRUE)); C[, what := "nothing changed"]; X1 <- K1; X2 <- K2; keep <- kk; u <- uu
C <- rbind(C, ctl(TRUE)[, what := "MMLU to Redux"])
fwrite(dg(C[method != "raw score"]), "results/redux_control.csv"); print(C[method != "raw score"], digits = 2)
cat("outlier screen over family divisions:\n"); print(F[method == "outliers dropped", summary(error)]); print(F[method == "outliers dropped", .(share_over_0.3 = mean(abs(error) > .3), fewest = min(anchors))])
