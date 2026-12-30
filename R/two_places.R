# The same questions, asked and graded at two places: how far does one model lie from its forecast?
#   Rscript R/two_places.R try     models, questions and verdicts all made up
#   Rscript R/two_places.R dry     the real models and questions, made-up verdicts (python/two_places_store.py dry)
#   Rscript R/two_places.R real    once, after python/two_places_store.py real
# Rules: notes/rules_two_places.md. Arms: M (MMLU, HELM to leaderboard) decides, R (MMLU, leaderboard twice, same program) is the control, G (GSM8K, HELM to leaderboard) is second, C (MMLU, leaderboard, changed program) has no verdict.
source("R/single_model_miss.R"); library(parallel); RNGkind("L'Ecuyer-CMRG"); LIMIT <- 1.5; DRAWS <- 200; CORES <- 12; LINES <- c("straight", "parabola")
RULE <- list(M = list(floor = .35, lo = .30, hi = .40, least = 9), R = list(floor = .35, lo = .30, hi = .40, least = 8), G = list(floor = .10, lo = .10, hi = .20, least = 9), C = list(floor = .35, lo = .30, hi = .40, least = 6))
mode <- commandArgs(TRUE); if (length(mode) != 1 || !mode %in% c("try", "dry", "real")) stop("try, dry or real")
out <- if (mode == "real") "results" else file.path("data/derived/places", mode); dir.create(out, FALSE, TRUE)
if (mode == "real" && file.exists("results/places_numbers.csv")) stop("already opened")
if (mode == "real") { l <- grep("^\\| `[^`]+` \\| `[0-9a-f]{64}` \\|", readLines("notes/rules_two_places.md"), value = TRUE); want <- sub("^\\| `[^`]+` \\| `([0-9a-f]{64})`.*$", "\\1", l); name <- sub("^\\| `([^`]+)`.*$", "\\1", l)
  if (!length(l) || any(sub(" .*$", "", system2("shasum", c("-a", "256", shQuote(name)), stdout = TRUE)) != want)) stop("not frozen, or changed since the freeze") }

# ---- the measure: as for HellaSwag, but both sides are the same questions, so a block of questions is taken out at both places at once
inside <- function(lx, f) { u <- unique(f); r <- sapply(u, function(m) range(lx[f != m])); i <- match(f, u); lx >= r[1, i] & lx <= r[2, i] }
off <- function(x, y, n, f, line, logits = FALSE) {                       # forecast minus real result, in points; the own maker is not in the line; every maker counts the same
  px <- x / n; py <- y / n; lx <- logit_of(px, n); ly <- logit_of(py, n); w <- 1 / ave(seq_along(f), f, FUN = length); lx <- lx - sum(w * lx) / sum(w)
  Z <- if (line == "straight") cbind(1, lx) else cbind(1, lx, lx^2); p <- ncol(Z); k <- which(upper.tri(diag(p), TRUE), arr.ind = TRUE)
  P <- cbind(w * Z[, k[, 1]] * Z[, k[, 2]], w * Z * ly); u <- unique(f); S <- matrix(colSums(P), length(u), ncol(P), byrow = TRUE) - rowsum(P, f)[u, , drop = FALSE]
  B <- t(sapply(seq_along(u), function(i) { A <- matrix(0, p, p); A[k] <- S[i, seq_len(nrow(k))]; A[lower.tri(A)] <- t(A)[lower.tri(A)]; solve(A, S[i, nrow(k) + seq_len(p)], tol = 1e-14) }))
  fit <- rowSums(Z * B[match(f, u), , drop = FALSE]); if (logits) fit - ly else 100 * (plogis(fit) - py) }
mean_of <- function(z, f, i) by_maker(z[i], f[i])
pieces <- function(X, Y, f, line, deals = DEALS, logits = FALSE, who = unique(f)) {       # who: the makers that are scored; the lines always use all
  n <- ncol(X); x <- rowSums(X); y <- rowSums(Y); ok <- inside(logit_of(x / n, n), f) & f %in% who; e <- off(x, y, n, f, line, logits); tX <- t(X); tY <- t(Y)
  v <- rowMeans(sapply(seq_len(deals), function(d) { b <- sample(rep(seq_len(BLOCKS), length.out = n)); A <- t(rowsum(tX, b)); B <- t(rowsum(tY, b)); m <- as.vector(table(b))
    t <- sapply(seq_len(BLOCKS), function(k) off(x - A[, k], y - B[, k], n - m[k], f, line, logits)); (BLOCKS - 1) / BLOCKS * rowSums((t - rowMeans(t))^2) }))
  j <- sapply(who, function(z) { i <- f != z; k <- inside(logit_of(x[i] / n, n), f[i]) & f[i] %in% who; r <- off(x[i], y[i], n, f[i], line, logits); mean_of(r^2 - v[i], f[i], k) })
  list(M = mean_of(e^2, f, ok), N = mean_of(v, f, ok), j = j, e = e, v = v, ok = ok, makers = uniqueN(f[ok]), questions = n, from = 100 * x / n, to = 100 * y / n, f = f) }
root <- function(z) sign(z) * sqrt(abs(z)); spread_j <- function(j) { G <- length(j); sqrt((G - 1) / G * sum((j - mean(j))^2)) }
limits <- function(p) { G <- length(p$j); s <- spread_j(p$j); k <- p$ok; w <- 1 / ave(seq_along(p$f)[k], p$f[k], FUN = length)
  data.table(models = sum(k), not_scored = sum(!k), makers = p$makers, questions = p$questions, miss = sqrt(p$M), noise = sqrt(p$N), K = root(p$M - p$N), low = root(p$M * exp(-qt(.95, G - 1) * s / p$M) - p$N), high = root(p$M * exp(qt(.975, G - 1) * s / p$M) - p$N),
             common_change = weighted.mean((p$to - p$from)[k], w), correlation = cor(p$from[k], p$to[k]), spread_from = sd(p$from[k]), spread_to = sd(p$to[k])) }
both <- function(X, Y, f, ...) rbindlist(lapply(LINES, function(l) cbind(line = l, limits(pieces(X, Y, f, l, ...)))))
judge <- function(r) if (all(r$low > LIMIT)) "above" else if (all(r$high < LIMIT)) "below" else "undecided"
broken <- function(x, y, r) (x < r$lo & y >= r$hi) | (y < r$lo & x >= r$hi)              # a run that fell apart at one of the two places

# ---- data: one row per arm, side and model, the verdicts as a string of 0 and 1 in the order of results/places_questions.csv
unpack <- function(s) { m <- do.call(rbind, lapply(strsplit(s, "", fixed = TRUE), as.integer)); stopifnot(!anyNA(m), all(m %in% 0:1)); m }
if (mode == "try") source("R/two_places_try.R") else { info <- fread("results/places_models.csv")[used == "yes"]; quest <- fread("results/places_questions.csv"); ans <- fread(sprintf("data/derived/places/%s.csv.gz", mode), colClasses = "character") }
load_arm <- function(a) { i <- info[arm == a]; q <- quest[set == if (a == "G") "gsm8k" else "mmlu"][order(position)]; g <- function(s) { z <- ans[arm == a & side == s]; stopifnot(!anyDuplicated(z$model), setequal(z$model, i$model)); unpack(z[match(i$model, model), answers]) }
  X <- g("from"); Y <- g("to"); stopifnot(ncol(X) == nrow(q), identical(dim(X), dim(Y))); list(X = X, Y = Y, i = i, q = q) }

steps <- list(c(1, 2), c(2, 4), c(4, 8))
pairs_of <- function(f) { g <- CJ(i = seq_along(f), j = seq_along(f))[i < j]; g <- g[f[i] != f[j]]; n <- as.vector(table(f)[f]); g[, w := 1 / (n[i] * n[j])]; g }                      # makers alike
turned <- function(X, Y, p, z) { x <- 100 * rowMeans(X); y <- 100 * rowMeans(Y); a <- x[p$i] - x[p$j]; b <- y[p$i] - y[p$j]; k <- abs(a) >= z[1] & abs(a) < z[2]; c(sum(k), 100 * weighted.mean((a * b < 0)[k] + .5 * (b[k] == 0), p$w[k])) }
bars <- function(A, B, p) {                                               # the usual error bars beside K. textbook: two separate sets of questions; paired: from the blocks
  f <- p$f; n <- ncol(A); px <- rowMeans(A); py <- rowMeans(B); w <- 1 / ave(seq_along(f), f, FUN = length); b <- coef(lm(logit_of(py, n) ~ logit_of(px, n), weights = w))[2]; pf <- py + p$e / 100
  one <- function(name, v) { k <- p$ok; e2 <- p$e^2; r <- function(i) sqrt(by_maker(e2[i & k], f[i & k]) / by_maker(v[i & k], f[i & k])); j <- log(sapply(unique(f), function(z) r(f != z))); h <- qt(.95, length(j) - 1) * spread_j(j); a <- r(rep(TRUE, length(f)))
    data.table(bar = name, ratio = a, ratio_low = a * exp(-h), ratio_high = a * exp(h), inside_95 = 100 * by_maker(as.numeric(e2 <= qnorm(.975)^2 * v)[k], f[k])) }
  rbind(one("textbook", 1e4 * (pf * (1 - pf) / n + (b * pf * (1 - pf) / (px * (1 - px)))^2 * px * (1 - px) / n)), one("paired", p$v)) }

# ---- one arm: broken runs out, then the floor, then K, the stop rule and the rows beside
run_arm <- function(a) {
  set.seed(20261230); D <- load_arm(a); r <- RULE[[a]]; x <- rowMeans(D$X); y <- rowMeans(D$Y); br <- broken(x, y, r); low <- !br & x < r$floor; keep <- !br & !low; A <- D$X[keep, ]; B <- D$Y[keep, ]; i <- D$i[keep]; f <- i$maker; G <- uniqueN(f)
  head <- data.table(arm = a, listed = nrow(D$i), broken = sum(br), broken_names = paste(D$i$model[br], collapse = "; "), under_floor = sum(low), copies = sum(rowSums(D$X != D$Y) == 0), answers_changed = 100 * mean(A != B), makers_left = G)
  if (G < r$least) return(list(head = cbind(head, verdict = "not held: too few makers")))
  O <- setNames(mclapply(LINES, function(l) pieces(A, B, f, l, deals = 100), mc.cores = 2), LINES); o <- rbindlist(lapply(LINES, function(l) cbind(line = l, limits(O[[l]])))); v <- judge(o); p <- pairs_of(f)
  # stop rule: at each question the two places change sides with chance one half, for all models alike. It checks only the size of the noise
  control <- rbindlist(mclapply(seq_len(DRAWS), function(d) { set.seed(d); s <- runif(ncol(A)) < .5; X <- A; Y <- B; X[, s] <- B[, s]; Y[, s] <- A[, s]; z <- both(X, Y, f, deals = 4)
    data.table(arm = a, draw = d, K2_straight = z$K[1] * abs(z$K[1]), K2_parabola = z$K[2] * abs(z$K[2]), verdict = judge(z), t(sapply(steps, function(s) turned(X, Y, p, s)[2]))) }, mc.cores = CORES))
  setnames(control, c("V1", "V2", "V3"), paste0("turned_", c("1_2", "2_4", "4_8"))); faulty <- sum(control$verdict == "above") > DRAWS / 20 || abs(mean(control$K2_straight)) > .5 || abs(mean(control$K2_parabola)) > .5
  # beside, without a verdict
  all_m <- rep(TRUE, length(f)); all_q <- rep(TRUE, ncol(A)); row <- function(name, m = all_m, q = all_q, X = A, Y = B, g = f, logits = FALSE) list(name = name, m = m, q = q, X = X, Y = Y, g = g, logits = logits); yes <- function(z) !is.na(z) & z == "yes"
  kb <- !br & x >= r$floor | br; at <- function(fl) !br & x >= fl; other <- function(name, k) row(name, m = rep(TRUE, sum(k)), X = D$X[k, ], Y = D$Y[k, ], g = D$i$maker[k])
  todo <- c(list(row("the other direction", X = B, Y = A), row("in logits times 100", logits = TRUE), row("maker: who released the model", g = i$released_by), other(sprintf("floor %d%%", as.integer(100 * r$floor - if (a == "G") 5 else 10)), at(r$floor - if (a == "G") .05 else .10)), other(sprintf("floor %d%%", as.integer(100 * r$floor + 10)), at(r$floor + .10))),
    if (any(br)) list(other("with the broken runs", kb)), lapply(unique(f), function(z) row(paste("without", z), m = f != z)),
    list(row("base models", m = i$kind == "base"), row("fine-tuned models", m = i$kind != "base"), row("target runs of one version of the program", m = yes(i$main_version))),
    if (a %in% c("M", "G")) list(row("without HELM runs with other settings", m = !yes(i$helm_other)), row("without models whose replies are often not in the asked form", m = !yes(i$form_often_missing))),
    if (a %in% c("R", "C")) list(row("without exact copies", m = rowSums(A != B) > 0), row("number format unchanged", m = yes(i$same_format)), row("number format changed", m = !yes(i$same_format)), row("commit of the weights unchanged", m = yes(i$same_commit)), row("commit of the weights changed", m = !yes(i$same_commit)), row("runs on different days", m = yes(i$other_day))),
    if (a != "G") lapply(unique(D$q$group), function(z) row(paste("subjects:", z), q = D$q$group == z)))
  rows <- rbindlist(mclapply(todo, function(t) { if (uniqueN(t$g[t$m]) < 6 || sum(t$q) < 100) return(data.table(row = t$name, line = "not shown: too few makers or questions")); z <- both(t$X[t$m, t$q], t$Y[t$m, t$q], t$g[t$m], deals = 10, logits = t$logits)
    if (t$logits) { k <- c("miss", "noise", "K", "low", "high"); z[, (k) := lapply(.SD, `*`, 100), .SDcols = k] }; cbind(row = t$name, z) }, mc.cores = CORES), fill = TRUE)
  list(A = A, B = B, f = f, O = O, o = o, v = if (a == "C") "no verdict" else if (faulty) "not used: stop rule" else v, faulty = faulty, control = control, head = cbind(head, verdict = if (a == "C") "no verdict" else if (faulty) "not used: stop rule" else v), rows = rbind(cbind(row = if (a == "C") "beside" else "decides", o), rows, fill = TRUE)[, arm := a],
       bars = bars(A, B, O$straight)[, arm := a], turned = cbind(arm = a, data.table(apart = c("1 to 2", "2 to 4", "4 to 8"), t(sapply(steps, function(z) turned(A, B, p, z))), swapped = colMeans(control[, .(turned_1_2, turned_2_4, turned_4_8)], na.rm = TRUE))),
       models = data.table(arm = a, model = i$model, maker = f, scored = O$straight$ok, miss_straight = O$straight$e, miss_parabola = O$parabola$e, noise = sqrt(O$straight$v))) }
R <- setNames(lapply(c("M", "R", "G", "C"), run_arm), c("M", "R", "G", "C")); held <- Filter(function(z) !is.null(z$o), R)

# ---- is the miss between the two places larger than that of a repeat? K squared of M less K squared of R, scored on the makers both have, each maker left out of both at once
more <- NULL; if (!is.null(R$M$o) && !is.null(R$R$o)) { who <- intersect(unique(R$M$f), unique(R$R$f)); if (length(who) >= 7) { set.seed(20261231)
  more <- rbindlist(lapply(LINES, function(l) { m <- pieces(R$M$A, R$M$B, R$M$f, l, 100, who = who); r <- pieces(R$R$A, R$R$B, R$R$f, l, 100, who = who); d <- (m$M - m$N) - (r$M - r$N); s <- spread_j(m$j - r$j)
    data.table(line = l, makers = length(who), K_places = root(m$M - m$N), K_repeat = root(r$M - r$N), difference_of_squares = d, lower = d - qt(.95, length(who) - 1) * s) })) } }
larger <- !isTRUE(R$R$faulty) && ((!is.null(R$R$o) && R$R$head$verdict == "below") || (!is.null(more) && all(more$lower > 0)))      # R below and M above: the two limits already lie apart. A comparison stopped by the stop rule is not used here either

# ---- what is written (rules, section 7). Broken runs are named in every sentence
vm <- R$M$head$verdict; vr <- R$R$head$verdict; vg <- R$G$head$verdict; but <- function(a, s) { h <- R[[a]]$head; if (h$broken) sprintf("Apart from %d broken run(s) (%s), %s", h$broken, h$broken_names, s) else paste0(toupper(substr(s, 1, 1)), substring(s, 2)) }
says <- c(if (vm == "above" && larger) but("M", "on MMLU the forecast for one model typically misses by more than 1.5 points when another organisation asks, runs and grades the same questions. Condition 2 was needed here for single models.") else
  if (vm == "above") but("M", "on MMLU the forecast for one model typically misses by more than 1.5 points between the two places, but this is not shown to be more than a repeat gives. Condition 2 is not called needed.") else
  if (vm == "below") paste(but("M", "on MMLU the typical miss for one model of these makers is under 1.5 points between the two places."), if (R$M$head$broken) "For the broken runs the change of set-up mattered." else "Condition 2 was not needed here for single models.") else "Condition 2 is not settled for single models.",
  if (vr == "below") but("R", "on MMLU the typical miss for one model of these makers is under 1.5 points when the same organisation repeats its run with the same program.") else
  if (vr == "above") but("R", "on MMLU the typical miss for one model is over 1.5 points even when the same organisation repeats its run with the same program, often in another number format or after a new commit.") else "Whether a repeat by the same organisation is safe is not settled.",
  if (vg == "above") but("G", "on GSM8K the forecast for one model typically misses by more than 1.5 points between the two places; both readers are strict, and one can cut replies. This was expected because of a known fault and is weak evidence.") else
  if (vg == "below") but("G", "on GSM8K the typical miss for one model of these makers is under 1.5 points between the two places.") else "GSM8K: not settled.")
f3 <- function(d) { k <- names(which(sapply(d, is.double))); d <- copy(d); d[, (k) := lapply(.SD, round, 3), .SDcols = k]; d }; put <- function(d, n) fwrite(f3(d), file.path(out, n)); all_of <- function(k) rbindlist(lapply(held, `[[`, k), fill = TRUE)
put(rbindlist(lapply(R, `[[`, "head"), fill = TRUE), "places_arms.csv"); rows <- all_of("rows"); setcolorder(rows, "arm"); put(all_of("control"), "places_control.csv"); put(all_of("bars"), "places_bars.csv"); tt <- all_of("turned"); setnames(tt, c("V1", "V2"), c("pairs", "other_way_round")); put(tt, "places_turned.csv"); put(all_of("models"), "places_models_out.csv"); if (!is.null(more)) put(more, "places_more_than_repeat.csv")
text <- c(if (mode != "real") "MADE-UP VERDICTS, only to try the program", unlist(lapply(names(R), function(a) { h <- R[[a]]$head; z <- R[[a]]$o; k <- R[[a]]$control; c(sprintf("%s: %s%s", a, h$verdict, if (is.null(z)) "" else paste0("; ", paste(sprintf("%s line %.2f points (%.2f to %.2f)", z$line, z$K, z$low, z$high), collapse = ", "))),
  if (!is.null(z)) sprintf("   %d models of %d makers scored, %d broken, %d under the floor, %d outside the range, %d exact copies, %.1f%% of the answers changed; raw miss %.2f, common change %.2f, correlation %.3f; stop rule: mean K squared %.2f and %.2f, above in %d of %d", z$models[1], z$makers[1], h$broken, h$under_floor, z$not_scored[1], h$copies, h$answers_changed, z$miss[1], z$common_change[1], z$correlation[1], mean(k$K2_straight), mean(k$K2_parabola), sum(k$verdict == "above"), DRAWS)) })),
  if (!is.null(more)) sprintf("M against R on %d common makers, %s line: K %.2f against %.2f, difference of the squares %.2f, lower limit %.2f", more$makers, more$line, more$K_places, more$K_repeat, more$difference_of_squares, more$lower), says)
writeLines(text, file.path(out, "places_verdict.txt")); put(rows, "places_numbers.csv"); cat(text, sep = "\n")
