# One leaderboard, seven updates: how far does one model lie from its forecast, in points beyond the noise of the questions (K)? The same comparisons as in
# results/error_bars.csv (whole scores), with limits over makers and without the maker that misses most. Exploratory: the data had been opened before.
#   Rscript R/updates_points.R      ten seconds. Writes results/updates_points.csv
source("R/revision_measures.R"); source("R/single_model_miss.R"); suppressPackageStartupMessages(library(parallel)); RNGkind("L'Ecuyer-CMRG"); set.seed(20261230); DEALS <- 100
one <- function(s) { S <- load_set(s); f <- as.character(S$models$family); p <- S$qn$partner; kept <- !is.na(p); X <- S$old; Y <- S$new; co <- clus(S$qo); cn <- clus(S$qn); if (is.null(S$qn$cluster)) cn <- paste0("new", cn); cn[kept] <- co[p[kept]]; all <- unique(c(co, cn))
  colnames(X) <- paste0("x", seq_len(ncol(X))); colnames(Y) <- paste0("y", seq_len(ncol(Y)))
  q <- rbind(data.table(id = colnames(X), part = "old", category = as.character(S$qo$subject), unit = match(co, all)), data.table(id = colnames(Y), part = "new", category = as.character(S$qn$subject), unit = match(cn, all)))
  r <- K_of(X, Y, f, questions = q); top <- names(which.max(tapply(r$e^2, f, mean))); i <- f != top; w <- K_of(X[i, ], Y[i, ], f[i], questions = q)$row
  m <- unique(f); j <- log(sapply(m, function(z) by_maker(r$e[f != z]^2, f[f != z]))) / 2; G <- length(m)      # for the comparison of two groups: the typical miss itself
  cbind(data.table(set = s, setup = S$setup), r$row[, .(models, makers, miss, noise, K, low, high, spread)], over_noise = r$row$miss / r$row$noise, without = top, K_without = w$K, low_without = w$low, high_without = w$high, log_se = sqrt((G - 1) / G * sum((j - mean(j))^2))) }
R <- rbindlist(mclapply(paste0("bfcl_", c("b0", "b2", "b2_control", "b4", "b4_control", "b1", "b3", "b5", "b6")), one, mc.cores = 9, mc.set.seed = TRUE))
two <- function(a, b) { x <- R[set == a]; y <- R[set == b]; h <- sqrt((qt(.95, x$makers - 1) * x$log_se)^2 + (qt(.95, y$makers - 1) * y$log_se)^2); t <- x$miss / y$miss; cat(sprintf("%s against %s: typical miss %.2f against %.2f points, %.1f times (90%% limits %.1f to %.1f)\n", a, b, x$miss, y$miss, t, t * exp(-h), t * exp(h))) }
two("bfcl_b2", "bfcl_b2_control"); two("bfcl_b4", "bfcl_b4_control"); n <- names(which(sapply(R, is.double))); R[, (n) := lapply(.SD, round, 3), .SDcols = n]; fwrite(R, "results/updates_points.csv"); options(width = 220); print(R)
