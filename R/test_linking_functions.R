# Tests for R/linking_functions.R: against mirt, against equateIRT, and on simulated
# data of the real size with a known answer. Rscript R/test_linking_functions.R
source("R/linking_functions.R")
suppressPackageStartupMessages(library(mirt))
set.seed(20261225)
pass <- function(name, ok, ...) { cat(if (ok) "PASS" else "FAIL", name, ..., "\n"); invisible(ok) }
draw <- function(th, b, g = 0) { P <- plogis(outer(th, b, "-")); P <- rep(g, each = length(th)) * (1 - P) + P
  matrix(as.integer(runif(length(P)) < P), length(th)) }
res <- c()

# 1. Difficulties agree with mirt on a test short enough for its grid.
th <- rnorm(134, 0, .8); b <- rnorm(150)
X <- draw(th, b); colnames(X) <- paste0("i", 1:150); X <- X[, colSums(X) > 0 & colSums(X) < 134]
m <- mirt(X, 1, "Rasch", verbose = FALSE, quadpts = 121, technical = list(NCYCLES = 3000))
bm <- -coef(m, simplify = TRUE)$items[, "d"]; r <- rasch(X)
bj <- r$b * (ncol(X) - 1) / ncol(X)                 # known small-test correction
res["mirt"] <- pass("Rasch against mirt", max(abs((bj - mean(bj)) - (bm - mean(bm)))) < .03,
  "largest difference", signif(max(abs((bj - mean(bj)) - (bm - mean(bm)))), 2))

# 2. Whole-model weights equal physically repeating the models.
w <- sample(0:3, 134, TRUE); i <- rep(1:134, w); a <- rasch(X, w); d <- rasch(X[i, ])
res["weights"] <- pass("weights equal repetition", isTRUE(all.equal(a$b, d$b, tolerance = 1e-6)) &&
  isTRUE(all.equal(fit_stats(X, a), fit_stats(X[i, ], d), tolerance = 1e-6)))

# 3. Linking constants agree with equateIRT.
bo <- rnorm(80); bn <- 1.2 * bo - .4 + rnorm(80, 0, .3)
nm <- paste0("I", 1:80)
as_mod <- function(slope) {                         # equateIRT fixes A only if slopes are exactly 1
  f <- function(b) { x <- cbind(b, slope); dimnames(x) <- list(nm, c("b", "a")); x }
  equateIRT::modIRT(coef = list(o = f(bo), n = f(bn)), names = c("o", "n"), ltparam = FALSE, display = FALSE)
}
for (free in c(FALSE, TRUE)) for (z in list(c("SL", "Stocking-Lord"), c("HB", "Haebara"), c("MM", "mean-mean"))) {
  if (free && z[1] == "MM") next
  e <- suppressWarnings(equateIRT::direc(mods = as_mod(if (free) 1 + 1e-7 else 1), which = c("n", "o"), method = z[2]))
  mine <- link(bo, bn, z[1], free); lab <- paste(z[2], if (free) "free A" else "A = 1")
  res[lab] <- pass(lab, max(abs(c(e$A, e$B) - mine[1:2])) < 2e-3, "| equateIRT", round(c(e$A, e$B), 4), "| ours", round(mine[1:2], 4))
}

# 4. Real-size simulation with a known answer.
N <- 134; J <- 6000; thN <- rnorm(N, 0, .8); new <- rep(c(FALSE, TRUE), N / 2); thN <- thN + .4 * new
b0 <- rnorm(J, -.5, 1.1)
run <- function(shift, g1 = 0, g2 = 0) {
  X1 <- draw(thN, b0, g1); X2 <- draw(thN, b0 + shift, g2)
  o <- rasch(X1[!new, ]); n <- rasch(X2[new, ])
  key <- mean(ability(X1[new, ], o$b))
  L <- link(o$b, n$b); g <- NA
  if (length(g1) > 1) { go <- rasch_guess(X1[!new, ], g1); gn <- rasch_guess(X2[new, ], g2)
    stopifnot(go$converged, gn$converged)
    kg <- rasch_guess(X1, g1)$theta; g <- link(go$b, gn$b, "MM")[["B"]] - (mean(kg[new]) - mean(kg[!new])) }
  c(key = key, error = L[["B"]] - key, guess = g, A = L[["A"]])
}
z <- rowMeans(replicate(10, run(0)))
res["null"] <- pass("no change gives no error", abs(z["error"]) < .02, round(z, 3))
z <- rowMeans(replicate(10, run(.3)))
res["shift"] <- pass("questions 0.3 harder give error -0.3", abs(z["error"] + .3) < .02, round(z, 3))
z <- rowMeans(replicate(5, run(0, rep(.25, J), rep(.10, J))))
res["guess"] <- pass("guessing only: Rasch link is wrong, floor-corrected link is not",
  z["error"] < -.1 && abs(z["guess"]) < .05, round(z, 3))

# 5. The edge correction leaves ordinary questions alone and keeps the rest finite.
Y <- X[, 1:100]; Y[, 1] <- 0L; Y[, 2] <- 1L; e <- rasch(Y, edge = TRUE); q <- rasch(Y)
res["edge"] <- pass("edge correction", all(is.finite(e$b)) && all.equal(e$b[3:100], q$b[3:100]) == TRUE && all(is.na(q$b[1:2])))
cat(if (all(res)) "ALL PASS\n" else "SOME FAILED\n"); if (!all(res)) quit(status = 1)
