# Does the main finding (options added = harder questions = broken link) repeat on the unseen chat-template models?
# Exploratory: not one of the frozen rules of plan v3. Same definitions as anchor_shift.R and link_error.R.
#   Rscript R/replicate_template.R [dev]    dev: the published numbers must come back.   Output: results/template_replication.csv
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9)
dev <- "dev" %in% commandArgs(TRUE); D <- readRDS(if (dev) "data/derived/pair.rds" else "data/derived/template.rds")
r <- if (dev) which(D$models$main_set) else seq_len(nrow(D$models)); M <- D$models[r]; D$X1 <- D$X1[r, ]; D$X2 <- D$X2[r, ]; mp <- D$map; f <- M$family; u <- unique(f); n <- length(r)
band <- function(b, k = 5) cut(rank(b, ties.method = "first"), k, labels = FALSE)
shift <- function(w) { b1 <- rasch(D$X1, w, edge = TRUE)$b[mp$i1]; d <- rasch(D$X2, w, edge = TRUE)$b[mp$i2] - b1; s <- paste(mp$category, band(b1)); k <- mp$group != "P"; x <- as.numeric(mp$group[k] == "O"); y <- d[k]; s <- s[k]
  x <- x - ave(x, s); sum(x * (y - ave(y, s))) / sum(x^2) }
old <- which(split_date(M$hub_date, M$model)); new <- setdiff(seq_len(n), old)
pick <- function(z) z[method %in% c("M1 all kept questions", "M2 drop outliers", "M5 unchanged questions only")]
one <- function(o, w, reps = 0L) pick(link_all(D, o, setdiff(seq_len(n), o), w, draws = 2L, reps = reps))
E <- one(old, rep(1, n)); s <- shift(rep(1, n))
B <- future_lapply(1:500, function(i) { w <- tabulate(sample(length(u), replace = TRUE), length(u))[match(f, u)]; tryCatch(list(s = shift(w), e = one(old, w)), error = function(e) NULL) }, future.seed = 20261229L); B <- Filter(Negate(is.null), B)
Fm <- rbindlist(future_lapply(1:100, function(i) one(which(split_families(f)), rep(1, n)), future.seed = 20261230L))
Q <- function(x) quantile(x, c(.025, .975), na.rm = TRUE); bs <- vapply(B, `[[`, 0, "s"); be <- rbindlist(lapply(B, `[[`, "e"))
R <- rbind(data.table(quantity = "O minus U shift, logits", estimate = s, low = Q(bs)[1], high = Q(bs)[2], family_rmse = NA_real_, points = NA_real_),
  merge(E[, .(method, estimate = error, points)], merge(be[, .(low = Q(error)[1], high = Q(error)[2]), by = method], Fm[, .(family_rmse = sqrt(mean(error^2))), by = method], by = "method"), by = "method")[, .(quantity = paste("link error:", method), estimate, low, high, family_rmse, points)])
R[, `:=`(true_gap = E$true_gap[1], resamples = length(B))]; print(R, digits = 3)
if (!dev) fwrite(R[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/template_replication.csv")
