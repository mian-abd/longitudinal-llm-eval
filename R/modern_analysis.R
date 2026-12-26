# Study D of plan v3: do 10 options still make questions harder for today's models, and does the old link break?
# Rules: notes/analysis_rules_v3.md section 5.   Rscript R/modern_analysis.R [simulate]
# Output: results/modern_accuracy.csv, modern_shift.csv, modern_subjects.csv; data/derived/modern.rds (for confirm_bridges.R)
source("R/link_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 9); options(future.globals.maxSize = 8e9)
dg <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 4) else v)]
study <- function(X1, X2, isU, fam, date, name, B = 1000L) {
  n <- nrow(X1); J <- ncol(X1); old <- split_date(date, name); u <- unique(fam)
  one <- function(w, q) {                                       # q: questions, whole pairs
    b <- rasch(cbind(X1[, q], X2[, q]), w, edge = TRUE)$b; s <- b[J + seq_len(J)] - b[seq_len(J)]; z <- isU[q]
    wo <- w[old]; wn <- w[!old]; wm <- function(x) sum(wn * x) / sum(wn)
    A <- rasch(X1[old, q], wo, edge = TRUE); N <- rasch(X2[!old, q], wn, edge = TRUE); C <- rasch(X1[!old, q], wn, edge = TRUE)
    gap <- wm(ability(X1[!old, q], A$b)); e <- function(k, N) link(A$b[k], N$b[k], "SL")[["B"]] - gap
    k <- screen_shift(N$b - A$b)
    c("shift, O minus U" = mean(s[!z]) - mean(s[z]), "change of O" = mean(s[!z]), "change of U (asked twice)" = mean(s[z]), "link error, all kept" = e(rep(TRUE, J), N), "link error, outliers dropped" = if (sum(k) > 5) e(k, N) else NA,
      "link error, unchanged only" = e(z, N), "link error, no change (4-option form both times)" = e(rep(TRUE, J), C), "true gap" = gap)
  }
  E <- one(rep(1, n), seq_len(J)); iO <- which(!isU); iU <- which(isU)
  R <- do.call(rbind, future_lapply(seq_len(B), function(i) { w <- tabulate(sample(length(u), replace = TRUE), length(u))[match(fam, u)]
    tryCatch(one(w, c(sample(iO, replace = TRUE), sample(iU, replace = TRUE))), error = function(e) rep(NA_real_, length(E))) }, future.seed = 20261226L))
  ok <- !is.na(R[, 1]); data.table(quantity = names(E), estimate = E, low = apply(R, 2, quantile, .025, na.rm = TRUE), high = apply(R, 2, quantile, .975, na.rm = TRUE), resamples = sum(ok))
}
if ("simulate" %in% commandArgs(TRUE)) {                         # known truth: O +0.8, U +0
  set.seed(4); n <- 45; J <- 600; isU <- rep(c(FALSE, TRUE), c(400, 200)); th <- rnorm(n, seq(.5, 1.5, length.out = n), .8); b <- rnorm(J, 0, 1.2)
  dr <- function(b) matrix(as.integer(runif(n * J) < plogis(outer(th, b, "-"))), n); print(study(dr(b), dr(b + .8 * !isU), isU, rep(1:15, 3), seq_len(n), as.character(1:n), 200L), digits = 2); quit()
}
d <- fread("data/runs/modern.csv"); M <- fread("results/pair2_models.csv"); Q <- fread("results/modern_questions.csv", colClasses = list(character = "pro_id")); d[, c("pro_id", "form") := tstrsplit(id, ":", fixed = TRUE)]
d <- d[!finish %in% c("content_filter", "error")]                # the provider refused or failed: missing, not wrong
d[, group := Q$group[match(pro_id, Q$pro_id)]]; stopifnot(!anyNA(d$group), !anyDuplicated(d[, .(model, id)]))
ac <- d[, .(replies = .N, no_letter = mean(is.na(letter) | letter == ""), cut_off = mean(finish == "length"), O_4_options = mean(correct[group == "O" & form == "old"]), O_10_options = mean(correct[group == "O" & form == "new"]),
            U_first = mean(correct[group == "U" & form == "old"]), U_again = mean(correct[group == "U" & form == "new"]), dollars = sum(cost)), by = model]
ac <- merge(M[, .(model, family, listed)], ac, by = "model", all.x = TRUE)[, used := !is.na(replies) & replies >= .95 * 1200 & no_letter < .2 & O_4_options >= .3]
fwrite(dg(ac), "results/modern_accuracy.csv"); u <- ac[used == TRUE][order(model)]; print(ac[, !c("listed")], digits = 2, nrows = 50); cat(nrow(u), "models used,", uniqueN(u$family), "families,", round(sum(ac$dollars, na.rm = TRUE), 2), "dollars\n"); stopifnot(nrow(u) >= 30)
d <- d[model %in% u$model]; full <- d[, .N, by = pro_id][N == 2 * nrow(u), pro_id]; cat(nrow(Q) - length(full), "questions dropped because some provider refused them\n"); Q <- Q[pro_id %in% full]
g <- function(f) { m <- as.matrix(dcast(d[form == f & pro_id %in% full], model ~ pro_id, value.var = "correct")[, -1]); m <- m[, Q$pro_id]; stopifnot(!anyNA(m)); unname(m) }
X1 <- g("old"); X2 <- g("new"); saveRDS(list(models = u, questions = Q, X1 = X1, X2 = X2), "data/derived/modern.rds"); isU <- Q$group == "U"
z <- study(X1, X2, isU, u$family, u$listed, u$model); fwrite(dg(z), "results/modern_shift.csv"); print(z, digits = 2)
b <- rasch(cbind(X1, X2), edge = TRUE)$b; J <- ncol(X1); s <- b[J + seq_len(J)] - b[seq_len(J)]
S <- data.table(Q, shift = s, four = 100 * colMeans(X1), ten = 100 * colMeans(X2))[, .(questions = .N, first_form = mean(four), second_form = mean(ten), change_logits = mean(shift)), by = .(group, category)][order(group, category)]; fwrite(dg(S), "results/modern_subjects.csv")
cat("mean scores: O 4 options", 100 * mean(X1[, !isU]), " O 10 options", 100 * mean(X2[, !isU]), " U", 100 * mean(X1[, isU]), 100 * mean(X2[, isU]), " same letter and result on U asked twice:", 100 * mean(X1[, isU] == X2[, isU]), "\n")
a <- z[1]; cat("D1:", if (a$estimate > .1 && a$low > 0) "THE SHIFT HOLDS" else if (a$low > -.1 && a$high < .1) "IT DOES NOT HOLD" else "CANNOT TELL", "\n"); a <- z[quantity == "link error, all kept"]; cat("D3:", if (a$estimate < -.1 && a$high < 0) "HOLDS" else "DOES NOT HOLD", "\n")
