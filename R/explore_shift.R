# Exploratory follow-ups to Q1. Not in the frozen rules; label them so when reported.
#   1. Shift by number of options (dose-response).
#   2. How much of the O minus U shift is left when only the original options count.
#   3. Interval for the main test when questions are resampled as well as model families.
# Output: results/anchor_shift_by_options.csv, results/anchor_shift_explore.csv
source("R/linking_functions.R")
D <- readRDS("data/derived/pair.rds"); Z <- readRDS("data/derived/rescored.rds")
M <- D$models; mp <- D$map; r <- which(M$main_set); X1 <- D$X1[r, ]; X2 <- D$X2[r, ]
bands <- function(b, n = 5) cut(rank(b, ties.method = "first"), n, labels = FALSE)
adjusted <- function(d, group, st, g) { k <- group %in% c("U", g) & is.finite(d); x <- as.numeric(group[k] == g)
  xm <- x - ave(x, st[k]); ym <- d[k] - ave(d[k], st[k]); sum(xm * ym) / sum(xm^2) }
edge_b <- function(Y, th, w) {               # difficulties at known abilities, edge-corrected
  n <- sum(w); s <- drop(crossprod(Y, w)); s <- ifelse(s > 0 & s < n, s, s * (n - 1) / n + .5); v <- unique(s)
  vapply(v, function(t) uniroot(function(z) sum(w * plogis(th - z)) - t, c(-30, 30), tol = 1e-8)$root, 0)[match(s, v)] }
one <- function(w = rep(1, length(r))) {
  a <- rasch(X1, w, edge = TRUE); b <- rasch(X2, w, edge = TRUE)
  b1 <- a$b[mp$i1]; d <- b$b[mp$i2] - b1; st <- paste(mp$category, bands(b1))
  d4 <- edge_b(Z$Y[r, ], b$theta, w) - b1[Z$k]
  list(d = d, st = st, d4 = d4)
}
e <- one(); g <- mp$group; g4 <- g[Z$k]
same <- seq_along(g) %in% Z$k                # the same questions, scored both ways
opt <- mp[, .(options = n_options, d = e$d, st = e$st, g)]
tab <- opt[g != "U", .(questions = .N, mean_shift = mean(d), minus_unchanged = {
  y <- rbind(data.table(d, st, grp = "x"), opt[g == "U", .(d, st, grp = "U")]); adjusted(y$d, y$grp, y$st, "x") }), by = options][order(options)]
print(tab, digits = 3); fwrite(tab[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)], "results/anchor_shift_by_options.csv")
est <- c(all_options = adjusted(e$d[same], g[same], e$st[same], "O"), original_four_only = adjusted(e$d4, g4, e$st[Z$k], "O"))
set.seed(20261225); f <- M$family[r]; u <- unique(f)
R <- replicate(1000, { w <- tabulate(sample(length(u), replace = TRUE), length(u))[match(f, u)]; z <- one(w)
  i <- sample(length(g), replace = TRUE); j <- sample(length(g4), replace = TRUE)
  c(adjusted(z$d[same], g[same], z$st[same], "O"), adjusted(z$d4, g4, z$st[Z$k], "O"),
    adjusted(z$d[i], g[i], z$st[i], "O"), adjusted(z$d4[j], g4[j], z$st[Z$k][j], "O")) })
q <- apply(R, 1, quantile, c(.025, .975), na.rm = TRUE)
out <- data.table(scored_on = names(est), O_minus_U = est, low = q[1, 1:2], high = q[2, 1:2], low_with_questions = q[1, 3:4], high_with_questions = q[2, 3:4])
print(out, digits = 3); fwrite(out[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/anchor_shift_explore.csv")
