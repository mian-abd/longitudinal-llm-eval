# How many anchors help? Score the same links against two targets.
#
# Settles log.md Q-001. The design matches R/sim_grid.R (Rasch, N(0,1) anchors,
# 20 unique items per form, 0.5 logit shift). Each link is scored against
#   population: the shift the groups were drawn with (used in August), and
#   sample:     the gap between the models actually drawn (what a benchmark
#               comparison of specific models needs).
# Output: results/anchor_count_targets.csv
#   Rscript R/anchor_count_targets.R

suppressPackageStartupMessages({
  library(mirt); library(equateIRT); library(data.table)
  library(future); library(future.apply)
})
REPS <- 200L; SHIFT <- 0.5; N_UNIQUE <- 20L
plan(multisession, workers = min(8L, availableCores() - 4L))

one <- function(n_anchor, N, item_seed) {
  set.seed(item_seed)
  b_anchor <- sort(rnorm(n_anchor))
  b_A <- c(b_anchor, rnorm(N_UNIQUE)); b_B <- c(b_anchor, rnorm(N_UNIQUE))
  for (try in 1:50) {
    set.seed(item_seed + 100000L * try)
    tA <- rnorm(N); tB <- rnorm(N, SHIFT)
    gen <- function(t, b) matrix(rbinom(length(t) * length(b), 1, plogis(outer(t, b, "-"))), length(t))
    XA <- gen(tA, b_A); XB <- gen(tB, b_B)
    if (all(colMeans(XA) %between% c(1e-9, 1 - 1e-9), colMeans(XB) %between% c(1e-9, 1 - 1e-9))) break
    if (try == 50) stop("no estimable data")
  }
  a <- paste0("A", seq_len(n_anchor))
  colnames(XA) <- c(a, paste0("U", 1:N_UNIQUE)); colnames(XB) <- c(a, paste0("V", 1:N_UNIQUE))
  fit <- function(X) mirt(X, 1, "Rasch", verbose = FALSE)
  mA <- fit(XA); mB <- fit(XB)
  stopifnot(extract.mirt(mA, "converged"), extract.mirt(mB, "converged"))
  mods <- modIRT(est.mods = list(mA, mB), names = c("A", "B"), display = FALSE)
  B <- direc(mods = mods, which = c("A", "B"), method = "Stocking-Lord")$B
  data.table(n_anchor, N, attempts = try, B, sample_gap = mean(tB) - mean(tA))
}

cells <- CJ(n_anchor = c(5L, 10L, 20L, 40L, 80L), N = c(100L, 395L, 800L), rep = seq_len(REPS))
cells[, seed := 20260000L + .I]
out <- rbindlist(future_lapply(seq_len(nrow(cells)), function(i)
  one(cells$n_anchor[i], cells$N[i], cells$seed[i]), future.seed = TRUE))
stopifnot(nrow(out) == nrow(cells), all(is.finite(out$B)))

rmse <- function(e) sqrt(mean(e^2))
se <- function(e) sd(e^2) / sqrt(length(e)) / (2 * rmse(e))      # delta method
s <- out[, .(reps = .N, bias_sample = mean(B + sample_gap),
             rmse_population = rmse(B + SHIFT), se_population = se(B + SHIFT),
             rmse_sample = rmse(B + sample_gap), se_sample = se(B + sample_gap),
             sampling_floor = sqrt(2 / N[1])), by = .(N, n_anchor)][order(N, n_anchor)]
fwrite(s[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/anchor_count_targets.csv")
print(s, digits = 3)
cat("PASS: anchor-count targets\n")
