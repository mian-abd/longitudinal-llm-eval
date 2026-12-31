# Can one model be linked between two sets of questions, and does the usual error bar say how well?
#
#   Rscript R/check_one_model.R FROM.csv TO.csv DEVELOPERS.csv [switches]
#   Rscript R/check_one_model.R selftest      made-up answers with a known truth, and every refusal once
#   Rscript R/check_one_model.R known         this project's data: must give the published numbers again
#
# FROM.csv, TO.csv    columns model, question, correct (0 or 1). Models found in both files count.
# DEVELOPERS.csv      columns model, developer: who trained the base model. The word "each" instead of a file makes every model its own developer;
#                     then models that resemble each other help to predict each other, and K comes out too small.
# Switches
#   units=FILE        columns question, unit and, if wanted, category. Questions of one unit (one text, one picture) stay together.
#   limit=1.5         threshold for K in points. It makes a test only if it was written down before anybody looked at the answers.
#   guess=25          share of right answers by guessing, in percent; models within 5 points of it are named.
#   drop=models       leave out models that did not answer every question; drop=questions leaves out the questions instead.
#   out=FILE          one row per model: result, prediction, half width of the interval.
#
# How: every model's result on TO is predicted from its result on FROM, by a line on logits through the models of all OTHER developers, each developer
# counting the same. K is the typical error of this prediction in points, beyond the draw of the questions (blocks of questions are left out in turn);
# its interval comes from leaving out one developer at a time. Coverage is the share of results inside the usual 95% binomial interval. All is done with
# a straight line and with a parabola, because guessing and scores near 100% bend the relation. Measure: notes/rules_mmbench.md, section 4, and
# notes/rules_hellaswag.md, section 5. In made-up answers without any true error K averages about 0.3 points and its lower end is over 0 in 4 of 100 cases,
# so read a K of a few tenths as nothing. For averages of groups use R/link_versions.R.
source("R/single_model_miss.R")
suppressPackageStartupMessages(library(parallel)); RNGkind("L'Ecuyer-CMRG")
VERSION <- "1.0 (30 December 2026)"; SEED <- 20261230; LINES <- c(straight = 1L, parabola = 2L); LEAST <- 8
CORES <- if (.Platform$OS.type == "windows") 1L else max(1L, detectCores() - 2L)
signed_root <- function(z) sign(z) * sqrt(abs(z))

# ---- the prediction of every model from the models of all other developers, and the slope of the line there (both for shares, not logits)
from_others <- function(x, nx, y, ny, f, degree) {
  px <- x / nx; lx <- logit_of(px, nx); ly <- logit_of(y / ny, ny); w <- 1 / ave(seq_along(f), f, FUN = length)
  lx <- lx - sum(w * lx) / sum(w); Z <- outer(lx, 0:degree, "^"); u <- unique(f)
  fit <- function(d) { i <- f != d; A <- Z[i, , drop = FALSE]; solve(crossprod(A * w[i], A), crossprod(A, w[i] * ly[i]), tol = 1e-14)[, 1] }
  B <- t(vapply(u, fit, numeric(degree + 1)))[match(f, u), , drop = FALSE]
  q <- plogis(rowSums(Z * B)); g <- rowSums(sweep(Z[, seq_len(degree), drop = FALSE], 2, seq_len(degree), "*") * B[, -1, drop = FALSE])
  safe <- pmin(pmax(px, .5 / nx), 1 - .5 / nx); list(predicted = q, slope = g * q * (1 - q) / (safe * (1 - safe)), px = safe) }

in_range <- function(p, f) {                                                 # inside the range of the models of all other developers?
  u <- unique(f); r <- vapply(u, function(d) range(p[f != d]), numeric(2)); i <- match(f, u); p >= r[1, i] & p <= r[2, i] }

# ---- one pair of question sets. X, Y: 0/1 tables, models in rows, questions in columns; q: table with id, unit, part, category
measure <- function(X, Y, f, q, deals, everyone) {
  nx <- ncol(X); ny <- ncol(Y); x <- rowSums(X); y <- rowSums(Y); n <- length(x); u <- unique(f); G <- length(u)
  ok <- everyone | in_range(x / nx, f); alike <- function(z, g) mean(tapply(z, g, mean))
  tX <- t(X); tY <- t(Y); ix <- match(colnames(X), q$id); iy <- match(colnames(Y), q$id)
  blocks <- lapply(seq_len(deals), function(i) { b <- deal(q)
    count <- function(tM, k) { z <- matrix(0, n, BLOCKS); s <- rowsum(tM, b[k]); z[, as.integer(rownames(s))] <- t(s); z }
    list(x = count(tX, ix), y = count(tY, iy), nx = tabulate(b[ix], BLOCKS), ny = tabulate(b[iy], BLOCKS)) })
  lapply(LINES, function(d) {
    p <- from_others(x, nx, y, ny, f, d); e <- 100 * (y / ny - p$predicted)
    one_out <- function(b, k) { yy <- y - b$y[, k]; m <- ny - b$ny[k]; 100 * (yy / m - from_others(x - b$x[, k], nx - b$nx[k], yy, m, f, d)$predicted) }
    v <- rowMeans(vapply(blocks, function(b) { r <- vapply(seq_len(BLOCKS), function(k) one_out(b, k), numeric(n)); (BLOCKS - 1) / BLOCKS * rowSums((r - rowMeans(r))^2) }, numeric(n)))
    half <- 100 * qnorm(.975) * sqrt(p$predicted * (1 - p$predicted) / ny + p$slope^2 * p$px * (1 - p$px) / nx); inside <- abs(e) <= half
    M <- alike(e[ok]^2, f[ok]); N <- alike(v[ok], f[ok])
    j <- vapply(u, function(z) { i <- f != z; k <- everyone | in_range((x / nx)[i], f[i]); a <- 100 * ((y / ny)[i] - from_others(x[i], nx, y[i], ny, f[i], d)$predicted); alike((a^2 - v[i])[k], f[i][k]) }, 0)
    s <- sqrt((G - 1) / G * sum((j - mean(j))^2)); end <- function(p, side) signed_root(M * exp(side * qt(p, G - 1) * s / M) - N)
    list(row = data.table(line = names(LINES)[d], error = sqrt(M), draw = sqrt(N), K = signed_root(M - N), low = end(.95, -1), high = end(.975, 1), by_developer = 100 * alike(as.numeric(inside)[ok], f[ok]), by_model = 100 * mean(inside[ok])),
         models = data.table(line = names(LINES)[d], model = rownames(X), developer = f, from = 100 * x / nx, to = 100 * y / ny, predicted = 100 * p$predicted, half_width = half, inside = inside, judged = ok), without = signed_root(j)) }) }
judge <- function(t, limit) if (all(t$low > limit)) "above" else if (all(t$high < limit)) "below" else "undecided"      # both lines have to agree

# ---- the whole check. units: table with question, unit and perhaps category
check_one_model <- function(X, Y, f, units = NULL, limit = NULL, guess = NULL, deals = 20, draws = 100, everyone = FALSE, cores = CORES) {
  stopifnot(nrow(X) == nrow(Y), nrow(X) == length(f)); f <- as.character(f); id <- union(colnames(X), colnames(Y)); both <- intersect(colnames(X), colnames(Y))
  if (uniqueN(f) < LEAST) stop("Only ", uniqueN(f), " developers took both sets; at least ", LEAST, " are needed for an interval, and 20 or more are better.")
  q <- data.table(id = id, part = fifelse(id %in% both, "both", fifelse(id %in% colnames(X), "from", "to")), unit = paste("alone", id), category = "")
  if (!is.null(units)) { k <- match(id, units$question); q[!is.na(k), unit := paste("unit", units$unit[k[!is.na(k)]])]; if ("category" %in% names(units)) q[!is.na(k), category := as.character(units$category[k[!is.na(k)]])] }
  if (uniqueN(q$unit) < 2 * BLOCKS || min(ncol(X), ncol(Y)) < 2 * BLOCKS) stop("Fewer than ", 2 * BLOCKS, " questions or units: too few to tell the draw of the questions from an error of the link.")
  r <- measure(X, Y, f, q, deals, everyone); same <- length(both) == length(id); T <- rbindlist(lapply(r, `[[`, "row"))
  if (same) T[, `:=`(by_developer = NA_real_, by_model = NA_real_)]
  # control: a split that nobody could notice. Same questions twice: the sides of single questions change places. Else: random halves of all questions, as large as the smaller set
  Z <- cbind(X, Y); colnames(Z) <- c(paste0("x", seq_len(ncol(X))), paste0("y", seq_len(ncol(Y)))); of <- match(c(colnames(X), colnames(Y)), id); small <- min(ncol(X), ncol(Y))
  control <- if (draws > 0) rbindlist(mclapply(seq_len(draws), function(d) { set.seed(SEED + d)
    if (same) { s <- sample(c(TRUE, FALSE), ncol(X), TRUE); A <- X; B <- Y[, colnames(X)]; A[, s] <- Y[, colnames(X)][, s]; B[, s] <- X[, s]; qq <- q }
    else { u <- sample(unique(q$unit)); at <- cumsum(tabulate(match(q$unit[of], u), length(u))); a <- q$unit[of] %in% u[at <= small]; b <- q$unit[of] %in% u[at > small & at <= 2 * small]; A <- Z[, a]; B <- Z[, b]; qq <- data.table(id = colnames(Z), q[of, .(part, unit, category)])[a | b] }
    cbind(draw = d, measure(A, B, f, qq, 1, everyone)$straight$row) }, mc.cores = cores))
  odd <- function(M) { all <- colSums(M); apply(M, 1, function(m) { o <- all - m; if (sd(m) == 0 || sd(o) == 0) 0 else cor(m, o) }) < .05 }      # answers that do not go with those of the other models
  px <- 100 * rowMeans(X); py <- 100 * rowMeans(Y); m <- rownames(X); near <- if (is.null(guess)) NULL else m[px < guess + 5 | py < guess + 5]
  list(table = T, models = rbindlist(lapply(r, `[[`, "models")), without = r$straight$without, control = control, developers = uniqueN(f), n = nrow(X), from = ncol(X), to = ncol(Y), shared = length(both), same = same,
       outside = m[!r$straight$models$judged], odd = m[odd(X) | odd(Y)], near = near, average = c(from = mean(tapply(px, f, mean)), to = mean(tapply(py, f, mean))), spread = sd(py), limit = limit, verdict = if (is.null(limit)) NULL else judge(T, limit)) }

show_check <- function(r) {
  say <- function(...) cat(sprintf(...), sep = ""); T <- r$table; names_of <- function(m) paste0(paste(head(m, 6), collapse = ", "), if (length(m) > 6) sprintf(" and %d more", length(m) - 6))
  say("%d models of %d developers, from %d questions to %d, %d of them in both files.\n", r$n, r$developers, r$from, r$to, r$shared)
  say("Average, developers alike: %.1f%% and %.1f%%. The line takes up such a change; it is no part of K. Spread of the models on the second set: %.1f points.\n\n", r$average[1], r$average[2], r$spread)
  row <- function(name, a) say("%-50s %-22s %s\n", name, a[1], a[2]); share <- function(v) if (r$same) c("not given", "not given") else sprintf("%.0f%%", v)
  row("Prediction for one model, in points", c("straight line", "parabola")); row("typical error", sprintf("%.2f", T$error)); row("  explained by the draw of the questions", sprintf("%.2f", T$draw))
  row("excess error K (interval over developers)", sprintf("%.2f (%.2f to %.2f)", T$K, T$low, T$high)); row("inside the 95% binomial interval, by developer", share(T$by_developer)); row("  the same, by model", share(T$by_model)); cat("\n")
  if (!is.null(r$control)) { k <- r$control; K2 <- mean(sign(k$K) * k$K^2); over <- if (is.null(r$limit)) 0 else r$limit; high <- mean(k$low > over)
    say("Control, %d %s: K %.2f on average%s; the lower end is over %g in %.0f%% of the draws.\n", nrow(k), if (r$same) "draws with the sides of single questions exchanged at random" else "random halves of all questions", signed_root(K2), if (r$same) "" else sprintf(", coverage %.0f%%", mean(k$by_model)), over, 100 * high)
    if (abs(K2) > 1 || high > .1) say("WARNING: the control should show nothing. Do not use the numbers above.\n") }
  w <- r$without; say("Without any one developer K (straight line) lies between %.2f (without %s) and %.2f (without %s).\n", min(w), names(which.min(w)), max(w), names(which.max(w)))
  if (length(r$outside)) say("Not judged, because no other developer has a model that low or that high: %s.\n", names_of(r$outside))
  if (length(r$odd)) say("LOOK AT THESE, their answers do not go with those of the other models (a broken run, another order of questions, a wrong key?): %s.\n", names_of(r$odd))
  if (length(r$near)) say("Within 5 points of guessing, consider leaving them out: %s.\n", names_of(r$near))
  if (r$same) say("Both files hold the same questions. The binomial interval is made for two draws of questions, so no coverage is given.\n") else if (r$shared) say("The binomial interval counts the %d shared questions as two draws and is too wide. A coverage near 95%% shows nothing here; use K.\n", r$shared)
  if (r$developers < 20) say("Only %d developers: one of them can decide the outcome.\n", r$developers)
  if (abs(diff(T$K)) > .5) say("The two lines differ by more than half a point: the shape of the relation matters, so trust neither alone.\n")
  if (!is.null(r$limit)) say("Threshold %g: %s. Counts as a test only if the threshold was fixed before the scores were read.\n", r$limit, r$verdict)
  say("K is in points of the second set. It cannot be compared between benchmarks or directions, and it does not say why models differ.\n") }

# ---- reading the files
read_answers <- function(file) {
  d <- fread(file, colClasses = list(character = c("model", "question"))); if (!all(c("model", "question", "correct") %in% names(d))) stop(file, ": columns model, question and correct are needed.")
  if (!all(d$correct %in% 0:1)) stop(file, ": correct has to be 0 or 1 everywhere. Partial credit does not fit the binomial interval.")
  if (anyDuplicated(d[, .(model, question)])) stop(file, ": a model answers a question twice."); d }
as_matrix <- function(d, models) { w <- dcast(d[model %in% models], model ~ question, value.var = "correct"); m <- as.matrix(w[, -1]); rownames(m) <- w$model; m[models, , drop = FALSE] }
from_files <- function(from, to, developers, units = NULL, drop = NULL, ...) {
  a <- read_answers(from); b <- read_answers(to); m <- sort(intersect(a$model, b$model)); X <- as_matrix(a, m); Y <- as_matrix(b, m); left <- c(sprintf("%d models stand in one file only.", uniqueN(c(a$model, b$model)) - length(m)))
  gap <- rowSums(is.na(X)) + rowSums(is.na(Y)) > 0
  if (any(gap)) { if (is.null(drop)) stop(sum(gap), " models did not answer every question, for example ", m[gap][1], ". Use drop=models or drop=questions to leave them, or the questions, out.")
    if (drop == "models") { X <- X[!gap, ]; Y <- Y[!gap, ]; m <- m[!gap]; left <- c(left, sprintf("%d models left out because they did not answer every question.", sum(gap))) } else if (drop == "questions") { i <- colSums(is.na(X)) == 0; j <- colSums(is.na(Y)) == 0; X <- X[, i]; Y <- Y[, j]; left <- c(left, sprintf("%d and %d questions left out because some model did not answer them.", sum(!i), sum(!j))) } else stop("drop has to be models or questions.") }
  if (developers == "each") { f <- m; left <- c(left, "Every model counts as its own developer: relatives help to predict each other, and K comes out too small.") } else {
    w <- fread(developers, colClasses = "character"); if (!all(c("model", "developer") %in% names(w))) stop(developers, ": columns model and developer are needed."); if (anyDuplicated(w$model)) stop(developers, ": a model stands there twice.")
    lost <- setdiff(m, w[developer != "" & !is.na(developer), model]); if (length(lost)) stop(developers, ": no developer for ", length(lost), " models, for example ", lost[1], "."); f <- w$developer[match(m, w$model)] }
  if (!is.null(units)) { file <- units; units <- fread(file, colClasses = "character"); if (!all(c("question", "unit") %in% names(units)) || anyDuplicated(units$question)) stop(file, ": columns question and unit are needed, each question once.") }
  r <- check_one_model(X, Y, f, units, ...); r$left <- left; r }

a <- if (sys.nframe() == 0L) commandArgs(TRUE) else character(0)
if (length(a) && a[1] %in% c("selftest", "known")) source("R/check_one_model_tests.R") else if (length(a) >= 3) {
  o <- a[-(1:3)]; s <- setNames(sub("^[a-z]+=", "", o), sub("=.*$", "", o)); bad <- !grepl("^(units|limit|guess|drop|out)=.+", o); if (any(bad)) stop("not understood: ", paste(o[bad], collapse = " ")); get <- function(k) if (k %in% names(s)) s[[k]] else NULL
  number <- function(k) { v <- get(k); if (is.null(v)) return(NULL); v <- suppressWarnings(as.numeric(v)); if (is.na(v)) stop(k, " has to be a number."); v }
  set.seed(SEED); r <- from_files(a[1], a[2], a[3], get("units"), get("drop"), limit = number("limit"), guess = number("guess")); cat(r$left, sep = "\n"); show_check(r)
  if (!is.null(get("out"))) { fwrite(r$models[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], get("out")); cat("One row per model and line:", get("out"), "\n") }
  files <- c(a[1:2], if (a[3] != "each") a[3], get("units")); cat(sprintf("\nR/check_one_model.R %s, seed %d, %s. md5: %s\n", VERSION, SEED, R.version.string, paste(basename(files), tools::md5sum(files), collapse = "; ")))
} else if (sys.nframe() == 0L) cat(sub("^# ?", "", readLines("R/check_one_model.R")[1:22]), sep = "\n")
