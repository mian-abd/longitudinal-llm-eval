# S0, thesis T1: is the error of the kept-question link what change, set-up and skills say it should be? Rules: notes/s0_rules.md, A5.
#   Rscript R/s0_causes.R [divisions=200]     Output: results/s0_causes.csv, s0_causes_sampled.csv
# On the logit scale, for the shift a link adds to the new models' abilities:  error = skills - drift of the NEW models, where drift = change + set-up.
# We predict it with the drift of the OLD models. So the remainder is how differently old and new models react (plus rounding from the linking method).
source("R/predict_correct.R"); suppressPackageStartupMessages(library(parallel)); rms <- function(x) sqrt(mean(x^2)); n0 <- grep("^divisions=", commandArgs(TRUE), value = TRUE); ND <- if (length(n0)) as.integer(sub("divisions=", "", n0)) else 200L
CORES <- as.integer(Sys.getenv("CORES", "8")); SETS <- c("open134", "chat142", "hosted42", "livebench", "gsm_direct", "gsm_steps"); S <- lapply(setNames(SETS, SETS), function(s) readRDS(sprintf("data/store/%s.rds", s)))
# Difficulty of each question for models of known ability, half an answer away from none and all.
diff_at <- function(th, X) { n <- nrow(X); s <- pmin(pmax(colSums(X), .5), n - .5); u <- sort(unique(s)); lo <- rep(-30, length(u)); hi <- -lo; for (i in 1:50) { m <- (lo + hi) / 2; up <- colSums(plogis(outer(th, m, "-"))) > u; lo[up] <- m[up]; hi[!up] <- m[!up] }; ((lo + hi) / 2)[match(s, u)] }
shift_of <- function(th, b, X) { t <- sum(X); uniroot(function(a) sum(plogis(outer(th + a, b, "-"))) - t, c(-8, 8), extendInt = "yes", tol = 1e-7)$root }
one <- function(s, split, seed) {
  set.seed(seed); o <- if (split == "date") split_date(s$models$date, s$models$model) else split_families(s$models$family); old <- which(o); new <- which(!o); tg <- s$target; k <- which(!is.na(s$qn$partner)); p <- s$qn$partner[k]; same <- s$name == "livebench"
  A <- rasch(s$old[old, ], edge = TRUE); N <- rasch(s$new[new, ], edge = TRUE); P <- predictor(A, N, s$new[new, ], tg, s$qo$subject, s$qn$subject, FALSE); G <- P$G; f <- function(a) 100 * mean(P$sum(rep(a, G))) / P$J; truth <- 100 * mean(s$old[new, tg])
  ideal <- uniroot(function(a) f(a) - truth, c(-8, 8), extendInt = "yes", tol = 1e-7)$root
  mean_by <- function(b, q) as.numeric(tapply(b, factor(q, unique(q)), mean))
  drift <- function(th, X, w) { u <- unique(p[w]); -link(A$b[u], mean_by(diff_at(th, X[, k[w], drop = FALSE]), p[w]), "SL")[["B"]] }                                        # how much harder the new form is, for models with abilities th on the old scale
  repeated <- function(m) { if (!is.null(s$again)) -link(A$b[tg], diff_at(A$theta, s$again[m, ]), "SL")[["B"]] else NA }
  res <- lapply(c("all kept", "unchanged"), function(what) { w <- if (what == "all kept") rep(TRUE, length(k)) else s$qn$change[k] == "none"; if (sum(w) < 20) return(NULL); u <- unique(p[w]); B <- link(A$b[u], mean_by(N$b[k[w]], p[w]), "SL")[["B"]]
    d_old <- if (same) 0 else drift(A$theta, s$new[old, ], w); skills <- shift_of(N$theta, A$b[u], s$old[new, u]) - ideal; U <- s$qn$change[k] == "none"; setup <- if (same) 0 else if (sum(U) >= 20) drift(A$theta, s$new[old, ], U) else repeated(old)
    d_new <- if (same) 0 else drift(N$theta + shift_of(N$theta, A$b[u], s$old[new, u]), s$new[new, ], w); guess <- skills - d_old
    # Added after the first run (exploratory): the same bookkeeping in points, because a logit is not the same unit in two groups of models. Old models' loss on the kept questions, new form against old form.
    loss <- if (same) 0 else 100 * (mean(s$old[old, u]) - mean(matrix(colMeans(s$new[old, k[w], drop = FALSE])[order(p[w])], ncol = length(u))))
    unit <- if (same) 1 else sd(N$b[k[w]]) / sd(diff_at(A$theta, s$new[old, k[w]]))
    # The same from small samples: 1,000 answers for each of the three quantities, each from its own models and questions.
    m <- 1000; wk <- k[w]; g1 <- sample(length(old), m, TRUE); j1 <- sample(length(wk), m, TRUE); y1 <- s$new[cbind(old[g1], wk[j1])]; ds <- if (same) 0 else -fit_shift(A$theta[g1] - A$b[p[w][j1]], y1); g2 <- sample(G, m, TRUE); j2 <- sample(length(u), m, TRUE); s2 <- fit_shift(N$theta[g2] - A$b[u[j2]], s$old[cbind(new[g2], u[j2])]); g3 <- sample(G, m, TRUE); j3 <- sample(length(tg), m, TRUE); s3 <- fit_shift(N$theta[g3] - A$b[tg[j3]], s$old[cbind(new[g3], tg[j3])])
    data.table(link = what, in_points = f(ideal + skills) - truth - loss, unit_fixed = f(ideal + skills - unit * d_old) - truth, unit = unit, error = f(B) - truth, predicted = f(ideal + guess) - truth, sampled = f(s3 + (s2 - s3) - ds) - f(s3), logit_error = B - ideal, skills = skills, change = -(d_old - setup), set_up = -setup, reaction = d_old - d_new, method = (B - ideal) - (skills - d_new)) })
  rbindlist(res)[, split := split]
}
out <- rbindlist(lapply(SETS, function(n) { t0 <- Sys.time(); R <- mclapply(c(0, seq_len(ND)), function(i) if (i == 0) one(S[[n]], "date", 1) else one(S[[n]], "family", i), mc.cores = CORES, mc.preschedule = FALSE); bad <- !vapply(R, is.data.table, TRUE); if (any(bad)) cat(n, "failed:", sum(bad), as.character(R[bad][[1]]), "\n"); cat(n, format(Sys.time() - t0), "\n"); rbindlist(R[!bad])[, set := n] }))
rd <- function(x, k = 2) x[, lapply(.SD, function(v) if (is.double(v)) round(v, k) else v)]
Z <- out[, .(divisions = .N, link_error = rms(error), mean_error = mean(error), mean_predicted = mean(predicted), remainder = rms(error - predicted), remainder_mean = mean(error - predicted), remainder_sampled = rms(error - sampled), remainder_points = rms(error - in_points), remainder_unit = rms(error - unit_fixed), unit_low = min(unit), unit_high = max(unit), logit_error = mean(logit_error), skills = mean(skills), change = mean(change), set_up = mean(set_up), reaction = mean(reaction), method = mean(method)), by = .(set, link, split)]
fwrite(rd(Z, 3), "results/s0_causes.csv"); options(width = 230); print(rd(Z), nrows = 50)
