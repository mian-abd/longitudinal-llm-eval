# Q1: how far did kept questions move? Rules: notes/analysis_rules.md, sections 3, 4, 7.
# Output: results/anchor_shift_main.csv, anchor_shift_groups.csv, anchor_shift_checks.csv,
#         anchor_shift_models.csv, anchor_shift_questions.csv
#   Rscript R/anchor_shift.R [simulate]   (simulate: same code, made-up answers, no output files)
source("R/linking_functions.R")
suppressPackageStartupMessages({ library(future); library(future.apply) })
plan(multicore, workers = as.integer(Sys.getenv("WORKERS", "10"))); options(future.globals.maxSize = 4e9)
D <- readRDS("data/derived/pair.rds"); B <- 1000L
SIM <- "simulate" %in% commandArgs(TRUE)
M <- D$models; map <- copy(D$map)
if (SIM) {                                   # known truth: everything +0.2, group O a further +0.3
  set.seed(1); th <- qlogis(pmin(pmax((M$mmlu - 24) / 76, .02), .98))
  b1 <- rnorm(14042, 0, 1.1); b2 <- rnorm(12032, .8, 1.1); b2[map$i2] <- b1[map$i1] + .2 + .3 * (map$group == "O") + rnorm(nrow(map), 0, .4)
  dr <- function(b) { P <- plogis(outer(th, b, "-")); matrix(as.integer(runif(length(P)) < P), nrow(P)) }
  D$X1 <- dr(b1); D$X2 <- dr(b2); B <- 200L
}

# Adjusted difference of a group from U: one level per subject x difficulty band.
adjusted <- function(d, group, stratum, g) {
  k <- group %in% c("U", g) & is.finite(d); x <- as.numeric(group[k] == g); y <- d[k]; s <- stratum[k]
  xm <- x - ave(x, s); ym <- y - ave(y, s)
  sum(xm * ym) / sum(xm^2)
}
bands <- function(b, n = 5) cut(rank(b, ties.method = "first"), n, labels = FALSE)
model_shift <- function(X, th, b) {          # shift that explains each model's score on a set
  r <- pmin(pmax(rowSums(X), .5), ncol(X) - .5); u <- unique(b); m <- tabulate(match(b, u), length(u))
  d <- rep(0, length(r))
  for (i in 1:100) { P <- plogis(outer(th - d, u, "-")); e <- pmax(pmin((drop(P %*% m) - r) / drop((P * (1 - P)) %*% m), 1), -1)
    d <- d + e; if (max(abs(e)) < 1e-9) break }
  d
}
analyse <- function(rows, w = rep(1, length(rows)), mp = map, x1 = seq_len(14042), x2 = seq_len(12032),
                    nb = 5, by_model = TRUE, cal = NULL) {
  X1 <- D$X1[rows, ]; X2 <- D$X2[rows, ]
  if (is.null(cal)) cal <- function(X, items, which) { b <- rep(NA_real_, ncol(X)); r <- rasch(X[, items], w, edge = TRUE); b[items] <- r$b; list(theta = r$theta, b = b) }
  c1 <- cal(X1, x1, 1); c2 <- cal(X2, x2, 2)
  b1 <- c1$b[mp$i1]; d <- c2$b[mp$i2] - b1
  st <- paste(mp$category, bands(b1, nb))
  out <- c(O = adjusted(d, mp$group, st, "O"), P = adjusted(d, mp$group, st, "P"),
           raw_U = mean(d[mp$group == "U"], na.rm = TRUE), raw_O = mean(d[mp$group == "O"], na.rm = TRUE),
           raw_P = mean(d[mp$group == "P"], na.rm = TRUE))
  if (by_model) {
    s <- sapply(c("U", "O"), function(g) { k <- mp$group == g; model_shift(X2[, mp$i2[k]], c1$theta, b1[k]) })
    diff <- s[, "O"] - s[, "U"]
    out <- c(out, slope = unname(coef(lm(diff ~ c1$theta, weights = w))[2]))
    attr(out, "models") <- data.table(model = M$model[rows], theta = c1$theta, shift_U = s[, "U"], shift_O = s[, "O"])
  }
  attr(out, "d") <- data.table(pro_id = mp$pro_id, group = mp$group, category = mp$category, b_mmlu = b1, shift = d)
  out
}
boot <- function(rows, ..., n = B) {
  f <- M$family[rows]; u <- unique(f)
  R <- future_sapply(seq_len(n), function(i) {
    w <- tabulate(sample(length(u), replace = TRUE), length(u))[match(f, u)]
    x <- tryCatch(analyse(rows, w, ...), error = function(e) NULL)
    if (is.null(x)) rep(NA_real_, 6) else { attributes(x) <- list(names = names(x)); x[c("O", "P", "raw_U", "raw_O", "raw_P", if ("slope" %in% names(x)) "slope")] }
  }, future.seed = 20261225L)
  R
}
q <- function(x) quantile(x, c(.025, .975), na.rm = TRUE)
main <- which(M$main_set)
est <- analyse(main); R <- boot(main); rownames(R) <- c("O", "P", "raw_U", "raw_O", "raw_P", "slope")
lab <- c(O = "O minus U, adjusted (main test, C5)", P = "P minus U, adjusted", raw_U = "U, average shift",
         raw_O = "O, average shift", raw_P = "P, average shift", slope = "H2: change in O minus U per logit of ability")
tab <- data.table(quantity = lab[rownames(R)], estimate = est[rownames(R)], low = apply(R, 1, q)[1, ], high = apply(R, 1, q)[2, ],
                  failed_resamples = rowSums(is.na(R)))
print(tab, digits = 3)
if (SIM) { cat("truth: O minus U 0.3; U 0.2 before centring; slope 0\n"); quit() }
fwrite(tab[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/anchor_shift_main.csv")
d <- attr(est, "d"); fwrite(d[, .(pro_id, group, category, b_mmlu = round(b_mmlu, 3), shift = round(shift, 3))], "results/anchor_shift_questions.csv")
g <- d[, .(questions = .N, mean = mean(shift), sd = sd(shift), share_harder = mean(shift > 0)), by = group]
print(g, digits = 3); fwrite(g, "results/anchor_shift_groups.csv")
ms <- attr(est, "models"); fwrite(ms[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/anchor_shift_models.csv")

# Section 7 checks. 300 resamples each: these only show whether the main answer holds.
adj_w <- function(rows, scheme) {            # other weights: strata counted by U or by O
  z <- attr(analyse(rows, by_model = FALSE), "d"); z[, st := paste(category, bands(b_mmlu))]
  s <- z[group %in% c("U", "O"), .(u = mean(shift[group == "U"]), o = mean(shift[group == "O"]), nu = sum(group == "U"), no = sum(group == "O")), by = st][nu > 0 & no > 0]
  s[, weighted.mean(o - u, if (scheme == "U") nu else no)]
}
gc1 <- rep(.25, 14042); gc2 <- 1 / D$pro$n_options
floor_cal <- function(X, items, which) { r <- rasch_guess(X[, items], (if (which == 1) gc1 else gc2)[items]); b <- rep(NA_real_, ncol(X)); b[items] <- r$b
  if (!r$converged) warning("floor model change ", signif(r$change, 2)); list(theta = r$theta, b = b) }
fixed <- fread("results/mmlu_pro_item_map.csv")[answer_fixed == TRUE, pro_id]
derived <- match(fread("results/mmlu_pro_item_map.csv")$pro_id, D$pro$question_id)
all <- seq_len(nrow(M))
specs <- list("all 179 models" = list(all), "MMLU at least 40" = list(which(M$mmlu >= 40)),
  "same precision on both tests" = list(main[M$dtype1[main] == M$dtype2[main]]),
  "models with at most 10% ties" = list(main[M$ties[main] <= 10]),
  "without Mistral 7B family" = list(main[M$family[main] != "mistral-7b"]),
  "without questions corrected later" = list(main, mp = map[!pro_id %in% fixed]),
  "calibrated on MMLU-derived questions only" = list(main, x2 = derived),
  "3 difficulty bands" = list(main, nb = 3), "10 difficulty bands" = list(main, nb = 10))
for (ct in sort(unique(map$category))) if (map[category == ct & group == "U", .N] >= 30)
  specs[[paste("subject:", ct)]] <- list(main, mp = map[category == ct])
chk <- rbindlist(lapply(names(specs), function(s) { a <- c(specs[[s]], by_model = FALSE); e <- do.call(analyse, a); r <- do.call(boot, c(a, n = 300L))
  data.table(check = s, models = length(specs[[s]][[1]]), estimate = e[["O"]], low = q(r[1, ])[1], high = q(r[1, ])[2]) }))
chk <- rbind(chk, data.table(check = c("strata weighted by U", "strata weighted by O"), models = length(main), estimate = c(adj_w(main, "U"), adj_w(main, "O"))),
  data.table(check = "guessing floor in the model", models = length(main), estimate = analyse(main, by_model = FALSE, cal = floor_cal)[["O"]]), fill = TRUE)
print(chk, digits = 3); fwrite(chk[, lapply(.SD, function(x) if (is.double(x)) round(x, 4) else x)], "results/anchor_shift_checks.csv")
