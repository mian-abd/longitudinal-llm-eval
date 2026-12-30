# How far does one model lie from where its result on some questions puts it on others? (notes/rules_mmbench.md, section 4)
# K: the typical miss in points. Line on logits from the models of all other makers, every maker counting the same, noise of the questions taken off.
suppressMessages(library(data.table)); LIMIT <- 2; BLOCKS <- 20; DEALS <- 20

# ---- blocks: questions of one unit stay together, the parts and categories are spread evenly
deal <- function(q, unit = q$unit, cell = paste(q$part, q$category), nb = BLOCKS) {
  first <- !duplicated(unit); u <- data.table(unit = unit[first], cell = cell[first], n = as.integer(table(unit)[as.character(unit[first])]))
  u <- u[sample.int(.N)][order(cell, -n)]; full <- numeric(nb); b <- integer(nrow(u)); own <- NULL; at <- ""
  for (i in seq_len(nrow(u))) { if (u$cell[i] != at) { own <- numeric(nb); at <- u$cell[i] }
    k <- order(own, full, runif(nb))[1]; b[i] <- k; own[k] <- own[k] + u$n[i]; full[k] <- full[k] + u$n[i] }
  b[match(unit, u$unit)] }

# ---- the measure
logit_of <- function(p, n) log((p * n + .5) / ((1 - p) * n + .5))
misses <- function(x, nx, y, ny, f, link = "line") {                    # right answers and numbers of questions, per model; f: maker
  px <- x / nx; py <- y / ny; if (link == "none") return(100 * (px - py))
  lx <- logit_of(px, nx); ly <- logit_of(py, ny); w <- 1 / ave(seq_along(f), f, FUN = length)
  s <- cbind(w, w * lx, w * ly, w * lx^2, w * lx * ly); s <- matrix(colSums(s), length(f), 5, byrow = TRUE) - rowsum(s, f)[as.character(f), , drop = FALSE]
  b <- (s[, 5] - s[, 2] * s[, 3] / s[, 1]) / (s[, 4] - s[, 2]^2 / s[, 1]); 100 * (plogis((s[, 3] - b * s[, 2]) / s[, 1] + b * lx) - py) }   # the own maker is not in the line
by_maker <- function(z, f) mean(tapply(z, f, mean))
sums <- function(X, b, w) { X <- sweep(X, 2, w, "*"); list(right = t(rowsum(t(ifelse(is.na(X), 0, X)), b)), n = t(rowsum(t(sweep(!is.na(X), 2, w, "*")), b))) }
noise_of <- function(A, B, f, link) {                                     # leave out one block of questions at a time
  t <- lapply(list(A$right, A$n, B$right, B$n), rowSums); nb <- ncol(A$n)
  e <- sapply(seq_len(nb), function(k) misses(t[[1]] - A$right[, k], t[[2]] - A$n[, k], t[[3]] - B$right[, k], t[[4]] - B$n[, k], f, link))
  (nb - 1) / nb * rowSums((e - rowMeans(e))^2) }

# x: matrix the common result is taken from, y: matrix of the target; questions: table with id (name of column), part, category, unit
K_of <- function(X, Y, f, wx = rep(1, ncol(X)), link = "line", deals = DEALS, unit = "unit", as_blocks = FALSE, questions = Q) {
  q <- questions[match(union(colnames(X), colnames(Y)), id)]
  v <- rowMeans(sapply(seq_len(deals), function(i) { b <- if (as_blocks) match(q[[unit]], unique(q[[unit]])) else deal(q, q[[unit]])
    lev <- sort(unique(b)); g <- function(Z, w) sums(Z, factor(b[match(colnames(Z), q$id)], lev), w); A <- g(X, wx); B <- g(Y, rep(1, ncol(Y)))
    fill <- function(S) lapply(S, function(m) { z <- matrix(0, nrow(m), length(lev), dimnames = list(rownames(m), lev)); z[, colnames(m)] <- m; z }); noise_of(fill(A), fill(B), f, link) }))
  sx <- sums(X, rep(1, ncol(X)), wx); sy <- sums(Y, rep(1, ncol(Y)), rep(1, ncol(Y)))
  e <- misses(sx$right[, 1], sx$n[, 1], sy$right[, 1], sy$n[, 1], f, link); m <- by_maker(e^2, f); n <- by_maker(v, f); makers <- unique(f); G <- length(makers)
  j <- sapply(makers, function(z) { i <- f != z; by_maker(misses(sx$right[i, 1], sx$n[i, 1], sy$right[i, 1], sy$n[i, 1], f[i], link)^2 - v[i], f[i]) })
  s <- sqrt((G - 1) / G * sum((j - mean(j))^2)); low <- m * exp(-qt(.95, G - 1) * s / m) - n; high <- m * exp(qt(.975, G - 1) * s / m) - n; root <- function(z) sign(z) * sqrt(abs(z))
  list(row = data.table(models = length(f), makers = G, common = ncol(X), target = ncol(Y), miss = sqrt(m), noise = sqrt(n), K = root(m - n), low = root(low), high = root(high), mean_miss = by_maker(e, f),
                        spread = sd(100 * sy$right[, 1] / sy$n[, 1])), e = e, v = v, K2 = m - n) }
verdict <- function(r) if (r$high < LIMIT) "below" else if (r$low > LIMIT) "above" else "undecided"
