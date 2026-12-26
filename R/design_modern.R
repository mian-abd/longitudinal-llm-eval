# Design only: how precise would a 4- against 10-option experiment with modern models be?
# Draws m models (whole families first) and q reused 10-option questions plus 200 unchanged ones from the
# MMLU data and repeats the analysis. Prints the spread over draws. Output: results/design_modern.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 8e9)
D <- readRDS("data/derived/pair.rds"); M <- D$models; w <- which(M$main_set & M$mmlu >= 55); O <- which(D$map$group == "O"); U <- which(D$map$group == "U"); cat(length(w), "models to draw from\n")
one <- function(m, q) {
  f <- sample(unique(M$family[w])); r <- NULL; for (z in f) { k <- w[M$family[w] == z]; r <- c(r, k[sample(length(k), min(length(k), 6))]); if (length(r) >= m) break }
  r <- head(r, m); r <- sample(r); i <- c(sample(O, q), sample(U, 200)); X1 <- D$X1[r, D$map$i1[i]]; X2 <- D$X2[r, D$map$i2[i]]; ch <- seq_len(q)
  b <- rasch(cbind(X1, X2), edge = TRUE)$b; s <- b[length(i) + seq_along(i)] - b[seq_along(i)]
  o <- seq_len(length(r) %/% 2); n <- setdiff(seq_along(r), o); A <- rasch(X1[o, ], edge = TRUE); N <- rasch(X2[n, ], edge = TRUE); g <- mean(ability(X1[n, ], A$b)); u <- -ch
  j <- sample(length(o), min(10, length(o))); to <- ability(X2[o, ], N$b)
  c(models = length(r), shift = mean(s[ch]) - mean(s[-ch]), all_kept = link(A$b[ch], N$b[ch], "SL")[["B"]] - g, unchanged = link(A$b[u], N$b[u], "SL")[["B"]] - g, rerun10 = mean(A$theta[j] - to[j]) - g)
}
Z <- rbindlist(lapply(c(30, 45), function(m) rbindlist(lapply(c(200, 400, 600), function(q) { R <- do.call(rbind, future_lapply(1:200, function(i) one(m, q), future.seed = 1L)); data.table(m, q, got = mean(R[, 1]), quantity = colnames(R)[-1], mean = round(colMeans(R)[-1], 3), sd = round(apply(R, 2, sd)[-1], 3)) }))))
fwrite(Z, "results/design_modern.csv"); print(dcast(Z, m + got + q ~ quantity, value.var = "sd")); print(dcast(Z, m + q ~ quantity, value.var = "mean"))
