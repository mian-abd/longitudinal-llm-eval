# Planning evidence for plan v4: how many of the answers we already bought were needed?
# Study D is complete (42 models x 589 questions x 2 forms), so we can hide most of the 10-option answers, predict them, and compare with the truth.
# Exploratory, development use only.   Rscript R/plan_replay.R   Output: results/plan_replay.csv, plan_free_difficulty.csv, plan_cell_prediction.csv
source("R/link_methods.R"); suppressPackageStartupMessages({library(mgcv); library(parallel)}); rms <- function(x) sqrt(mean(x^2)); W <- 8L
G <- readRDS("data/derived/modern.rds"); M <- G$models; o <- which(G$questions$group == "O"); X1 <- G$X1[, o]; X2 <- G$X2[, o]; n <- nrow(X1); J <- ncol(X1); fam <- M$family
A <- rasch(X1, edge = TRUE); th <- A$theta; b1 <- A$b                                    # known from the old form, which every model has
# Free information: 134 older open models answered the same questions in both forms (public files, no cost).
P <- readRDS("data/derived/pair.rds"); mp <- P$map; k <- match(G$questions$pro_id[o], as.character(mp$pro_id)); stopifnot(!anyNA(k))
ok <- rowMeans(P$X1) >= .35; f1 <- rasch(P$X1[ok, mp$i1[k]], edge = TRUE)$b; f2 <- rasch(P$X2[ok, mp$i2[k]], edge = TRUE)$b
full <- rasch(cbind(X1, X2), edge = TRUE)$b; d_true <- full[J + seq_len(J)] - full[seq_len(J)]
old <- split_date(M$listed, M$model)
link_points <- function(Z) { a <- rasch(X1[old, ], edge = TRUE); N <- rasch(Z[!old, ], edge = TRUE); B <- link(a$b, N$b, "SL")[["B"]]; mean(100 * rowMeans(plogis(outer(N$theta + B, a$b, "-")))) - 100 * mean(X1[!old, ]) }
D <- data.table(m = rep(seq_len(n), J), j = rep(seq_len(J), each = n), y = c(X2), y1 = c(X1), th = rep(th, J), b1 = rep(b1, each = n), f1 = rep(f1, each = n), f2 = rep(f2, each = n)); D[, `:=`(mf = factor(m), jf = factor(j))]
truth <- c(shift = mean(d_true), score = 100 * mean(X2), link = link_points(X2)); cat("full data:", round(truth, 2), "\n")
# Mixed logistic model of the new form. info: "old" uses the old form only, "free" adds the older models' difficulties.
fit <- function(S, info) { S <- copy(S); f <- if (info == "free") y ~ th + b1 + f1 + f2 + y1 + s(mf, bs = "re") + s(jf, bs = "re") else y ~ th + b1 + y1 + s(mf, bs = "re") + s(jf, bs = "re"); bam(f, family = binomial, data = S, discrete = TRUE, nthreads = 1L, drop.unused.levels = FALSE) }
one <- function(seed, frac, design, info) { set.seed(seed); N <- n * J; q <- round(frac * N)
  s <- switch(design, "random cells" = as.vector(sapply(seq_len(J), function(j) { r <- frac * n; z <- floor(r) + (runif(1) < r - floor(r)); if (z) (j - 1) * n + sample(n, z) else integer(0) }) |> unlist()),
              "few models, all questions" = { z <- sample(n, max(2, round(frac * n))); which(D$m %in% z) }, "all models, few questions" = { z <- sample(J, max(4, round(frac * J))); which(D$j %in% z) })
  g <- fit(D[s], info); p <- predict(g, D, type = "response", discrete = FALSE); Z <- matrix(p, n); full_p <- Z; Z[s] <- D$y[s]
  t2 <- rasch(cbind(X1, Z), edge = TRUE)$b; c(cells = length(s), shift = mean(t2[J + seq_len(J)] - t2[seq_len(J)]) - truth[["shift"]], score = 100 * mean(Z) - truth[["score"]], link = link_points(Z) - truth[["link"]], one_model = rms(100 * (rowMeans(Z) - rowMeans(X2))), raw_score = 100 * mean(D$y[s]) - truth[["score"]]) }
g <- CJ(frac = c(.01, .02, .05, .1, .25), design = c("random cells", "few models, all questions", "all models, few questions"), info = c("old", "free"), seed = 1:24); g <- g[!(design != "random cells" & info == "old") & !(design == "few models, all questions" & frac < .05)]
R <- mclapply(seq_len(nrow(g)), function(i) tryCatch(one(g$seed[i], g$frac[i], g$design[i], g$info[i]), error = function(e) rep(NA_real_, 6)), mc.cores = W); R <- cbind(g, do.call(rbind, R)); cat("failed fits:", sum(is.na(R$cells)), "\n")
Z <- R[!is.na(cells), .(answers_bought = round(mean(cells)), shift_logits = rms(shift), group_score = rms(score), group_score_no_prediction = rms(raw_score), link_error = rms(link), one_model_score = rms(one_model)), by = .(design, info, frac)][order(design, info, frac)]
fwrite(Z[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], "results/plan_replay.csv"); print(Z, digits = 2)
# Can difficulty and its change be read off free data?
co <- function(a, b) round(cor(a, b), 2); F <- data.table(what = c("difficulty, 4 options: older open models against hosted models", "difficulty, 10 options: same", "change in difficulty per question: same", "change against option count is not used"), correlation = c(co(f1, full[seq_len(J)]), co(f2, full[J + seq_len(J)]), co(f2 - f1, d_true), NA))[1:3]
F <- rbind(F, data.table(what = "average change, logits: older open models (these questions)", correlation = round(mean(f2 - f1), 2)), data.table(what = "average change, logits: hosted models", correlation = round(mean(d_true), 2))); setnames(F, "correlation", "value"); fwrite(F, "results/plan_free_difficulty.csv"); print(F)
# Predicting single answers for families never seen: train on other families.
auc <- function(p, y) { r <- rank(p); (sum(r[y == 1]) - sum(y == 1) * (sum(y == 1) + 1) / 2) / (sum(y == 1) * sum(y == 0)) }
cv <- rbindlist(mclapply(unique(fam), function(f) { tr <- D[!fam[m] %in% f]; te <- D[fam[m] %in% f]; a <- glm(y ~ th + b1, binomial, tr); b <- glm(y ~ th + b1 + y1, binomial, tr); c1 <- glm(y ~ th + b1 + y1 + f1 + f2, binomial, tr)
  bj <- rasch(X2[!fam %in% f, ], edge = TRUE)$b; tr[, b2 := bj[j]]; te[, b2 := bj[j]]; d <- glm(y ~ th + b1 + y1 + b2, binomial, tr); te[, .(y, j, m, none = mean(tr$y), score_only = predict(a, te, type = "r"), plus_old_answer = predict(b, te, type = "r"), plus_free = predict(c1, te, type = "r"), plus_other_models_new_form = predict(d, te, type = "r"))] }, mc.cores = W))
v <- c("none", "score_only", "plus_old_answer", "plus_free", "plus_other_models_new_form"); C <- data.table(predictor = v, auc = sapply(v, function(z) auc(cv[[z]], cv$y)), accuracy = sapply(v, function(z) mean((cv[[z]] > .5) == cv$y)), correlation = sapply(v, function(z) if (z == "none") 0 else cor(cv[[z]], cv$y)))[, answers_saved_by_correction := correlation^2]
fwrite(C[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], "results/plan_cell_prediction.csv"); print(C, digits = 2)
