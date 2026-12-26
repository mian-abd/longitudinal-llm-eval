# Planning evidence for plan v4: the same replay when BOTH forms are only partly answered, on five finished data sets, each with its own truth.
# Every model gets a random share of the questions of each form; a mixed logistic model fills in the rest; then the usual link is run on the filled table.
# Exploratory.   Rscript R/plan_replay_both.R   Output: results/plan_replay_both.csv
source("R/link_methods.R"); suppressPackageStartupMessages({library(mgcv); library(parallel)}); rms <- function(x) sqrt(mean(x^2)); G <- readRDS("data/derived/modern.rds"); set.seed(8)
pick <- function(D, grp, nq, keep) { mp <- D$map; r <- sample(which(mp$group == grp), nq); X1 <- D$X1[keep, mp$i1[r]]; X2 <- D$X2[keep, mp$i2[r]]; list(X1 = X1, X2 = X2) }
P <- readRDS("data/derived/pair.rds"); kp <- which(rowMeans(P$X1) >= .35); T <- readRDS("data/derived/template.rds"); kt <- which(rowMeans(T$X1) >= .35); iO <- G$questions$group == "O"
dt <- function(D) { z <- intersect(c("date", "listed", "created", "released", "submitted"), names(D$models)); if (length(z)) as.character(D$models[[z[1]]]) else NULL }
S <- list("hosted, options 4 to 10" = list(X1 = G$X1[, iO], X2 = G$X2[, iO], d = G$models$listed), "hosted, unchanged" = list(X1 = G$X1[, !iO], X2 = G$X2[, !iO], d = G$models$listed),
          "134 open models, options 4 to 10" = c(pick(P, "O", 400, kp), list(d = dt(P)[kp])), "134 open models, unchanged" = c(pick(P, "U", 300, kp), list(d = dt(P)[kp])), "142 chat models, options 4 to 10" = c(pick(T, "O", 400, kt), list(d = dt(T)[kt])))
half <- function(s) { d <- if (is.null(s$d)) seq_len(nrow(s$X1)) else s$d; o <- order(d); seq_along(d) %in% o[seq_len(length(d) %/% 2)] }
measure <- function(A, B, X1, old) { J <- ncol(A); b <- rasch(cbind(A, B), edge = TRUE)$b; a <- rasch(A[old, ], edge = TRUE); N <- rasch(B[!old, ], edge = TRUE); L <- link(a$b, N$b, "SL")[["B"]]; c(shift = mean(b[J + seq_len(J)] - b[seq_len(J)]), link = mean(100 * rowMeans(plogis(outer(N$theta + L, a$b, "-")))) - 100 * mean(A[!old, ])) }
one <- function(s, frac, seed) { set.seed(seed); n <- nrow(s$X1); J <- ncol(s$X1); draw <- function() as.vector(replicate(J, { r <- frac * n; seq_len(n) %in% sample(n, floor(r) + (runif(1) < r - floor(r))) }))
  D <- data.table(m = factor(rep(seq_len(n), 2 * J)), j = factor(rep(rep(seq_len(J), each = n), 2)), new = rep(0:1, each = n * J), y = c(s$X1, s$X2)); D[, jn := j]; k <- c(draw(), draw())
  g <- bam(y ~ new + s(m, bs = "re") + s(m, by = new, bs = "re") + s(j, bs = "re") + s(jn, by = new, bs = "re"), family = binomial, data = D[k], discrete = TRUE, nthreads = 1L, drop.unused.levels = FALSE); p <- predict(g, D, type = "response", discrete = FALSE); p[k] <- D$y[k]
  A <- matrix(p[D$new == 0], n); B <- matrix(p[D$new == 1], n); o <- half(s); c(cells = sum(k), measure(A, B, NULL, o) - measure(s$X1, s$X2, NULL, o), one_model = rms(100 * (rowMeans(B) - rowMeans(s$X2)))) }
g <- CJ(set = names(S), frac = c(.03, .1, .2, .35), seed = 1:12)[!(grepl("^1", set) & frac > .2)]; g <- g[sample(.N)]
R <- mclapply(seq_len(nrow(g)), function(i) tryCatch(one(S[[g$set[i]]], g$frac[i], g$seed[i]), error = function(e) rep(NA_real_, 4)), mc.cores = 8L, mc.preschedule = FALSE); R <- cbind(g, do.call(rbind, R)); cat("failed:", sum(is.na(R$cells)), "\n")
tr <- rbindlist(lapply(names(S), function(z) { m <- measure(S[[z]]$X1, S[[z]]$X2, NULL, half(S[[z]])); data.table(set = z, models = nrow(S[[z]]$X1), questions = ncol(S[[z]]$X1), true_shift = m[["shift"]], true_link_error = m[["link"]]) }))
Z <- merge(tr, R[!is.na(cells), .(answers = round(mean(cells)), full_answers = 0, shift_off_by = rms(shift), link_off_by = rms(link), link_bias = mean(link), one_model_off_by = rms(one_model)), by = .(set, frac)], by = "set")[, full_answers := 2 * models * questions][order(set, frac)]
fwrite(Z[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], "results/plan_replay_both.csv"); options(width = 220); print(Z, digits = 2)
