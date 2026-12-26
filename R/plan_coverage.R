# Planning evidence for plan v4: prediction with a correction (prediction-powered inference). Are its 95% intervals honest, and how much does prediction save?
# Target: the average of the complete 10-option table of study D, from n answers bought at random. Predictor cross-fitted in 5 parts.   Output: results/plan_coverage.csv, plan_cost.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(parallel)); rms <- function(x) sqrt(mean(x^2)); G <- readRDS("data/derived/modern.rds"); o <- which(G$questions$group == "O"); X1 <- G$X1[, o]; X2 <- G$X2[, o]; n <- nrow(X1); J <- ncol(X1); A <- rasch(X1, edge = TRUE)
P <- readRDS("data/derived/pair.rds"); k <- match(G$questions$pro_id[o], as.character(P$map$pro_id)); ok <- rowMeans(P$X1) >= .35; f2 <- rasch(P$X2[ok, P$map$i2[k]], edge = TRUE)$b
D <- data.table(m = rep(seq_len(n), J), y = c(X2), y1 = c(X1), th = rep(A$theta, J), b1 = rep(A$b, each = n), f2 = rep(f2, each = n)); N <- nrow(D); truth <- mean(D$y)
one <- function(seed, q) { set.seed(seed); s <- sample(N, q); fo <- rep(1:5, length.out = q); y <- D$y[s]; f <- numeric(q); pool <- 0
  for (z in 1:5) { g <- suppressWarnings(glm(y ~ th + b1 + y1 + f2, binomial, D[s[fo != z]])); p <- predict(g, D, type = "response"); f[fo == z] <- p[s[fo == z]]; pool <- pool + mean(p) * mean(fo == z) }
  lam <- cov(y, f) / var(f); lam <- max(0, min(lam, 1)); e <- mean(y) - lam * (mean(f) - pool); se <- sqrt(var(y - lam * f) / q * (1 - q / N)); p0 <- pool; sr <- sqrt(var(y) / q * (1 - q / N))
  data.table(answers = q, method = c("answers only", "prediction only", "prediction, corrected"), err = c(mean(y), p0, e) - truth, hit = c(abs(mean(y) - truth) < 1.96 * sr, NA, abs(e - truth) < 1.96 * se), half = c(1.96 * sr, NA, 1.96 * se)) }
R <- rbindlist(mclapply(seq_len(1600), function(i) one(i, c(100, 200, 400, 800)[1 + i %% 4]), mc.cores = 8L)); Z <- R[, .(typical_error = 100 * rms(err), bias = 100 * mean(err), covered = 100 * mean(hit), half_width = 100 * mean(half)), by = .(answers, method)][order(answers, method)]
fwrite(Z[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)], "results/plan_coverage.csv"); print(Z, digits = 2)

