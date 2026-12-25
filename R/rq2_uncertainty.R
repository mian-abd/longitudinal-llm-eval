# Error ranges for the RQ2 comparison on GSM8K (plan task 1.4, log Q-002).
# Two problems with the August numbers: no intervals, and the scoring direction (high outfit
# only) was picked on the same 88 labelled questions it was then scored on.
#   1. Paired bootstrap over questions, 2,000 resamples, for AUROC, precision and F1.
#   2. Honest score for ours: in each resample, choose the best of our options on the drawn
#      questions, score it on the questions not drawn.
# Models are not resampled: that needs refitting, so these ranges are too narrow if anything.
# Needs data/derived/gsm_platinum_labels.csv (python/prep_gsm_labels.py).
# Output: results/rq2_uncertainty.csv
suppressPackageStartupMessages(library(data.table))
rd <- function(f) fread(sprintf("results/rq2_%s_gsm.csv", f))
d <- merge(rd("nullcal")[, .(fb_item_id, infit, outfit, flag_null_either, flag_null_noisy)],
           rd("fbstats")[, .(fb_item_id, tetrachoric, n_invalid, majority_vote)], by = "fb_item_id")
d <- merge(d, fread("data/derived/gsm_platinum_labels.csv"), by = "fb_item_id")[!is.na(platinum_label)]
bad <- d$platinum_label == 0; stopifnot(nrow(d) == 997, sum(bad) == 88)
S <- cbind("Ours: outfit, high side" = d$outfit, "Ours: infit, high side" = d$infit, "Ours: outfit, both sides" = abs(d$outfit - 1), "Ours: infit, both sides" = abs(d$infit - 1),
           "Theirs: tetrachoric" = -d$tetrachoric, "Theirs: vote count" = d$n_invalid)
FL <- cbind("Ours: calibrated, noisy side" = d$flag_null_noisy, "Ours: calibrated, either side" = d$flag_null_either, "Theirs: majority vote" = d$majority_vote == 0)
auc <- function(s, y) { r <- rank(s); n <- sum(y); (sum(r[y]) - n * (n + 1) / 2) / (n * sum(!y)) }
measure <- function(i) {
  y <- bad[i]; a <- apply(S[i, ], 2, auc, y = y); p <- colSums(FL[i, ] & y) / colSums(FL[i, ]); r <- colSums(FL[i, ] & y) / sum(y); f <- 2 * p * r / (p + r)
  c(setNames(a, paste("AUROC |", names(a))), setNames(p, paste("Precision |", names(p))), setNames(f, paste("F1 |", names(f))),
    "AUROC | Difference, theirs (tetrachoric) minus ours (outfit)" = a[[5]] - a[[1]], "Precision | Difference, ours (noisy side) minus theirs (vote)" = p[[1]] - p[[3]],
    "F1 | Difference, theirs (vote) minus ours (noisy side)" = f[[3]] - f[[1]])
}
set.seed(20261225); n <- nrow(d); est <- measure(seq_len(n)); oob <- numeric(2000); pick <- character(2000)
B <- t(vapply(1:2000, function(b) { i <- sample(n, replace = TRUE); o <- setdiff(seq_len(n), i); k <- which.max(apply(S[i, 1:4], 2, auc, y = bad[i]))
  oob[b] <<- auc(S[o, k], bad[o]); pick[b] <<- colnames(S)[k]; measure(i) }, est))
out <- data.table(quantity = names(est), estimate = est, low = apply(B, 2, quantile, .025), high = apply(B, 2, quantile, .975))
out <- rbind(out, data.table(quantity = "AUROC | Ours, option chosen on other questions", estimate = mean(oob), low = quantile(oob, .025), high = quantile(oob, .975)))
stopifnot(abs(est[["AUROC | Ours: outfit, high side"]] - 0.7706) < 1e-3, abs(est[["AUROC | Theirs: tetrachoric"]] - 0.8345) < 1e-3)   # August values
out[, c("measure", "method") := tstrsplit(quantity, " | ", fixed = TRUE)]
fwrite(out[, .(measure, method, estimate = round(estimate, 4), low = round(low, 4), high = round(high, 4))], "results/rq2_uncertainty.csv")
print(out[, .(measure, method, estimate, low, high)], digits = 3); print(table(pick) / 2000)
