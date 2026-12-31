# Turn a model's score on old questions into a score on new ones, with an interval, or say that it cannot be done.
#
#   Rscript R/convert_score.R OLD.csv NEW.csv DEVELOPERS.csv [guess=25] [out=FILE]     your own data
#   Rscript R/convert_score.R selftest      made-up answers with a known truth, and every refusal once; a check of the program, never evidence
#   Rscript R/convert_score.R export        the four links of this project as tables for the second program
#   Rscript R/convert_score.R links         the four links, backward in time; writes results/convert_*.csv
#
# OLD.csv, NEW.csv    columns model, question, correct (0 or 1). Models in OLD that are not in NEW are converted; models in both make the line and the interval.
# DEVELOPERS.csv      columns model, developer: who trained the base model.
# guess               share of right answers by guessing on the old questions, in percent. Without it nobody is refused for being near guessing.
#
# How: a line on logits through the models that took both sets, every developer counting the same, foretells the new score. The half width of the interval is the
# weighted 90% point of the errors that the line of the OTHER developers makes for each developer (a jackknife over developers with the weights of conformal
# intervals for groups; known method: Lee, Barber and Willett). The model's own developer is out of everything. At least 9 other developers are needed.
# The 90% is an average over developers and only approximate. It is not a promise for one model, and none for models of another time than those in NEW.
# Rules, and what the check backward in time can say: notes/rules_convert.md. Results: notes/results_convert.md.
source("R/single_model_miss.R")
LEVEL <- .90; LEAST_DEV <- 9L; WIDE <- 5; NEAR <- 5; ODD <- .05; SEED <- 20261230; TOL <- 1e-9; DRAWS <- 10000L; SPLITS <- 500L

# ---- the line. x, y: right answers; nx, ny: questions; f: developer. degree 2 is the parabola of the appendix
fit <- function(lx, ly, f, degree = 1L) { k <- match(f, unique(f)); w <- 1 / tabulate(k)[k]; Z <- outer(lx, 0:degree, "^"); solve(crossprod(Z * w, Z), crossprod(Z, w * ly), tol = 1e-14)[, 1] }
at <- function(b, lx) as.vector(100 * plogis(outer(lx, seq_along(b) - 1, "^") %*% b))

# ---- everything a judged developer needs: the line through the later models (none of its own), their errors, the half width. NULL: no later model left
bar_for <- function(lx, ly, new, f, degree = 1L) {                             # lx, ly: logits of the later models; new: their real new scores in points; f: their developers
  u <- unique(f); G <- length(u); if (G < 3) return(list(G = G, half = Inf, b = NULL))
  b <- fit(lx, ly, f, degree); k <- degree + 1L; own <- match(f, u); v <- 1 / tabulate(own)[own]; Z <- outer(lx, 0:degree, "^")                # sums of every developer, so that one can be taken off at a time
  A <- rowsum(v * Z[, rep(seq_len(k), k)] * Z[, rep(seq_len(k), each = k)], own); R <- rowsum(v * Z * ly, own); A <- rep(colSums(A), each = G) - A; R <- rep(colSums(R), each = G) - R
  B <- vapply(seq_len(G), function(g) solve(matrix(A[g, ], k), R[g, ], tol = 1e-14), numeric(k)); e <- new - 100 * plogis(rowSums(Z * t(B)[own, , drop = FALSE]))
  w <- v / (G + 1); o <- order(abs(e)); k <- which(cumsum(w[o]) >= LEVEL - TOL)
  list(G = G, b = b, half = if (length(k)) abs(e)[o][k[1]] else Inf, neighbours = sqrt(mean(tapply(e^2, f, mean))) * qt((1 + LEVEL) / 2, G - 1), errors = e) }

binomial_half <- function(b, lx, nx, ny, px) {                                 # the usual interval: chance in the questions only, both sets
  q <- at(b, lx) / 100; g <- as.vector(outer(lx, seq_along(b[-1]) - 1, "^") %*% (b[-1] * seq_along(b[-1]))); s <- pmin(pmax(px, .5 / nx), 1 - .5 / nx)
  100 * qnorm((1 + LEVEL) / 2) * sqrt(q * (1 - q) / ny + (g * q * (1 - q) / (s * (1 - s)))^2 * s * (1 - s) / nx) }

goes_with <- function(X) { all <- colSums(X); apply(X, 1, function(m) { o <- all - m; if (sd(m) == 0 || sd(o) == 0) 0 else cor(m, o) }) }   # correlation with the number of right answers of all other models

# ---- convert the models in `old` with the models in `later`. S: x, nx, f, with (from goes_with), y, ny (y only of later models is used for lines and errors)
convert <- function(S, old, later, guess = NULL, degree = 1L) {
  px <- S$x / S$nx; lx <- logit_of(px, S$nx); new <- 100 * S$y / S$ny; ly <- logit_of(S$y / S$ny, S$ny)
  r <- rbindlist(lapply(unique(S$f[old]), function(d) {
    i <- old[S$f[old] == d]; j <- later[S$f[later] != d]; B <- bar_for(lx[j], ly[j], new[j], S$f[j], degree); if (length(j)) range <- range(px[j]) else range <- c(Inf, -Inf)
    if (is.null(B$b)) return(list(i = i, developers = B$G, middle = NA_real_, half = Inf, neighbours = NA_real_, binomial = NA_real_, reason = "too few developers"))
    reason <- rep("", length(i)); reason[S$with[i] < ODD] <- "odd answers"; if (!is.null(guess)) reason[100 * px[i] < guess + NEAR] <- "near guessing"        # the first reason of the rules stands, so it is written last
    reason[px[i] < range[1] | px[i] > range[2]] <- "outside the range"; if (B$G < LEAST_DEV) reason[] <- "too few developers"
    list(i = i, developers = B$G, middle = at(B$b, lx[i]), half = B$half, neighbours = B$neighbours, binomial = binomial_half(B$b, lx[i], S$nx, S$ny, px[i]), reason = reason) }))
  r[, developer := S$f[i]][, low := pmax(0, middle - half)][, high := pmin(100, middle + half)][]
  w <- unique(r[reason == "", .(developer, half)]); width <- if (nrow(w)) median(w$half) else Inf                                  # the whole link: middle over the developers with a model left
  list(rows = r[order(i)], width = width, wide = width > WIDE) }

alike <- function(z, f) if (length(z)) mean(tapply(as.numeric(z), f, mean)) else NA_real_                                            # developers count the same
inside <- function(real, middle, half) abs(real - middle) <= half + TOL

# ---- one split of one link, summed up. drop: models not counted as judged (the broken runs)
sum_up <- function(S, old, later, guess, degree = 1L, drop = integer(0), draws = DRAWS) {
  C <- convert(S, old, later, guess, degree); r <- copy(C$rows)[, real := 100 * S$y[i] / S$ny]; r <- r[!i %in% drop]
  r[, `:=`(refused = reason != "", inside = inside(real, middle, half), inside_neighbours = inside(real, middle, neighbours), inside_binomial = inside(real, middle, binomial))]
  r[!is.finite(half), inside := NA]; k <- r[refused == FALSE]; z <- r[refused == TRUE & is.finite(half)]; per <- k[, .(s = mean(inside)), by = developer]$s; pc <- function(v) 100 * v
  share <- function(why) pc(alike(r$reason == why, r$developer))
  range <- if (length(per) > 1 && draws > 0) { set.seed(SEED); 100 * quantile(replicate(draws, mean(per[sample.int(length(per), replace = TRUE)])), c(.05, .95), names = FALSE) } else c(NA_real_, NA_real_)
  list(rows = r, row = data.table(later_models = length(later), later_developers = uniqueN(S$f[later]), old_models = nrow(r), old_developers = uniqueN(r$developer), judged_models = nrow(k), judged_developers = uniqueN(k$developer),
    refused = pc(alike(r$refused, r$developer)), refused_by_model = pc(mean(r$refused)), few = share("too few developers"), outside = share("outside the range"), guessing = share("near guessing"), odd = share("odd answers"),
    half = C$width, half_min = min(r$half), half_max = max(r$half[is.finite(r$half)], -Inf), wide = C$wide,
    inside = pc(alike(k$inside, k$developer)), low = range[1], high = range[2], inside_by_model = pc(mean(k$inside)), inside_refused = pc(alike(z$inside, z$developer)), refused_with_interval = nrow(z),
    neighbours = pc(alike(k$inside_neighbours, k$developer)), neighbours_half = median(unique(k[, .(developer, neighbours)])$neighbours), binomial = pc(alike(k$inside_binomial, k$developer)), binomial_half = median(k$binomial),
    mean_error = alike(k$real - k$middle, k$developer))) }

# ---- what the rules say (section 5), read from the top; a row applies as soon as one of the two deciding links meets it
outcome <- function(rows) if (nrow(rows) < 2 || anyNA(rows$refused)) "cannot tell" else if (any(rows$refused > 50 | rows$wide)) "hardly ever usable" else if (any(rows$judged_developers < 16)) "cannot tell" else if (any(rows$inside < 80)) "no interval is offered" else "the command is offered"
because <- function(r) c(if (r$refused > 50) "more than half refused one by one", if (r$wide) "interval wider than 5 points", if (r$judged_developers < 16) "fewer than 16 judged developers", if (is.finite(r$inside) && r$inside < 80) "under 80% inside")

# ---- a random split with the sizes of the real one (rules, section 4)
random_split <- function(f, old, later) {
  u <- unique(f); both <- intersect(unique(f[old]), unique(f[later])); nb <- length(both); nl <- uniqueN(f[later]) - nb; n <- table(f); many <- names(n)[n >= 2]
  share <- vapply(both, function(d) sum(f[later] == d) / sum(f == d), 0); b <- if (nb) many[sample.int(length(many), nb)] else character(0); rest <- setdiff(u, b); l <- rest[sample.int(length(rest), nl)]
  new <- which(f %in% l); for (d in b) { i <- which(f == d); m <- min(max(round(share[sample.int(nb, 1)] * length(i)), 1), length(i) - 1); new <- c(new, i[sample.int(length(i), m)]) }
  list(later = sort(new), old = setdiff(seq_along(f), new)) }

state <- function(X, Y, f) list(x = rowSums(X), nx = ncol(X), y = rowSums(Y), ny = ncol(Y), f = as.character(f), with = goes_with(X))

# ---- your own data
from_tables <- function(old, new, w, guess = NULL) {                           # old, new: tables with model, question, correct; w: model, developer
  both <- sort(intersect(old$model, new$model)); ask <- sort(setdiff(old$model, new$model)); m <- c(both, ask); if (!length(ask)) stop("Every model of OLD stands in NEW as well: nothing to convert.")
  X <- as_matrix(old, m); Y <- as_matrix(new[model %in% both], both); if (anyNA(X)) stop("Not every model answered every old question, for example ", m[rowSums(is.na(X)) > 0][1], "."); if (anyNA(Y)) stop("Not every model answered every new question, for example ", both[rowSums(is.na(Y)) > 0][1], ".")
  lost <- setdiff(m, w[!is.na(developer) & developer != "", model]); if (length(lost)) stop("No developer for ", length(lost), " models, for example ", lost[1], "."); if (anyDuplicated(w$model)) stop("DEVELOPERS holds a model twice.")
  S <- state(X, rbind(Y, matrix(NA_integer_, length(ask), ncol(Y))), w$developer[match(m, w$model)]); C <- convert(S, length(both) + seq_along(ask), seq_along(both), guess)
  list(rows = C$rows[, .(model = m[i], developer, old = 100 * S$x[i] / S$nx, developers, middle, low, high, half, reason = fifelse(reason == "" & C$wide, "interval too wide", reason))], width = C$width, wide = C$wide, line = length(both), makers = uniqueN(S$f[seq_along(both)])) }
show_converted <- function(r, guess) { say <- function(...) cat(sprintf(...), sep = "")
  say("%d models of %d developers took both sets; %d models are to be converted.\n", r$line, r$makers, nrow(r$rows)); if (is.null(guess)) say("No share for guessing was given, so nobody is refused for being near it.\n")
  if (r$wide && is.finite(r$width)) say("The interval is plus or minus %.1f points in the middle, over the limit of %g: the whole link is refused.\n", r$width, WIDE); cat("\n")
  for (k in seq_len(nrow(r$rows))) { q <- r$rows[k]; if (q$reason == "") say("%-45s old %.1f: about %.0f, %.0f to %.0f\n", q$model, q$old, q$middle, q$low, q$high) else say("%-45s old %.1f: do not convert: %s%s\n", q$model, q$old, q$reason, if (q$reason == "too few developers") sprintf(" (%d without its own, %d needed)", q$developers, LEAST_DEV) else "") }
  cat("\nThe interval is meant to hold for 90 in 100 models, on average over developers, if the models to be converted are like those that took both sets.\nModels from another time may not be: see notes/results_convert.md.\n") }

# ---- the project's four links
real_links <- function() { source("R/convert_data.R"); four_links() }
KEPT <- c("mmbench", "hellaswag")                                              # only these two decide
cuts <- function(info, date) { all <- splits(info, date, 0)[order(cut)]; k <- match(splits(info, date)$cut[1], all$cut); if (is.na(k)) return(NULL)      # only months with models are possible cuts, so the next one always gives another split
  c(main = all$cut[k], before = if (k > 1) all$cut[k - 1] else NA_character_, after = if (k < nrow(all)) all$cut[k + 1] else NA_character_) }

run_links <- function() {
  L <- real_links(); links <- models <- random <- list()
  for (n in names(L)) { o <- L[[n]]
    for (rule in c("base", "page")) { d <- substr(if (rule == "base") o$info$base_date else o$info$page_date, 1, 7); if (rule == "page" && identical(o$info$base_date, o$info$page_date)) next
      if (is.null(cuts(o$info, d))) { links[[length(links) + 1]] <- data.table(link = n, date = rule, which = "main", line = "no month leaves 10 later developers", undated = sum(is.na(d))); next }
      i <- which(!is.na(d)); S <- state(o$X[i, ], o$Y[i, ], o$info$developer[i]); K <- cuts(o$info, d); g <- o$info$guess[1]; broken <- which(o$info$broken[i])
      for (w in names(K)[!is.na(K)]) { old <- which(d[i] < K[w]); later <- which(d[i] >= K[w])
        add <- function(row, what) links[[length(links) + 1]] <<- cbind(data.table(link = n, date = rule, cut = K[[w]], which = w, line = what, undated = sum(is.na(d)), broken_judged = sum(old %in% broken), broken_later = sum(later %in% broken)), row)
        r <- sum_up(S, old, later, g); add(r$row, "straight")
        if (any(old %in% broken)) add(sum_up(S, old, later, g, drop = broken)$row, "straight, without the broken runs")
        if (w == "main") { ok <- which(o$info$sure[i] == "yes"); if (rule == "base" && uniqueN(S$f[intersect(old, ok)]) > 0 && uniqueN(S$f[intersect(later, ok)]) > 2) add(sum_up(S, intersect(old, ok), intersect(later, ok), g)$row, "straight, sure dates only"); add(sum_up(S, old, later, g, degree = 2L)$row, "parabola")
          models[[length(models) + 1]] <- cbind(link = n, date = rule, cut = K[[w]], r$rows[, .(model = o$info$model[..i][i], developer, old = 100 * S$x[i] / S$nx, new = real, middle, low, high, half, neighbours, binomial, reason, inside, inside_neighbours, inside_binomial)])
          if (rule == "base") { set.seed(SEED); deals <- lapply(seq_len(SPLITS), function(k) random_split(S$f, old, later))
            random[[length(random) + 1]] <- rbindlist(parallel::mclapply(seq_along(deals), function(k) cbind(link = n, draw = k, sum_up(S, deals[[k]]$old, deals[[k]]$later, g, draws = 0L)$row), mc.cores = max(1L, min(10L, parallel::detectCores() - 4L)))) } } } } }
  list(links = rbindlist(links, fill = TRUE), models = rbindlist(models), random = rbindlist(random)) }

export_links <- function() { L <- real_links(); to <- "data/derived/second/convert"; dir.create(to, showWarnings = FALSE, recursive = TRUE)
  long <- function(M, m) data.table(model = rep(m, ncol(M)), question = rep(colnames(M), each = nrow(M)), correct = as.integer(M))
  for (n in names(L)) { o <- L[[n]]; for (s in c("X", "Y")) { M <- o[[s]]; if (is.null(colnames(M))) colnames(M) <- paste0("q", seq_len(ncol(M))); fwrite(long(M, o$info$model), file.path(to, sprintf("%s_%s.csv.gz", tolower(s), n))) }
    fwrite(o$info[, .(model, developer, base_date, page_date, guess, broken)], file.path(to, sprintf("info_%s.csv", n))) }; cat("written to", to, "\n") }

a <- if (sys.nframe() == 0L) commandArgs(TRUE) else character(0)
if (length(a) && a[1] == "selftest") source("R/convert_score_tests.R") else if (length(a) && a[1] == "export") export_links() else if (length(a) && a[1] == "links") {
  r <- run_links(); tidy <- function(t) t[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)]
  fwrite(tidy(r$links), "results/convert_links.csv"); fwrite(tidy(r$models), "results/convert_models.csv"); fwrite(tidy(r$random), "results/convert_random.csv")
  options(width = 200); print(r$links[, .(link, date, cut, which, line, later_developers, old_models, old_developers, judged_models, judged_developers, refused, half, wide, inside, low, high, neighbours, binomial)], nrows = 100, digits = 3)
  z <- r$links[link %in% KEPT & date == "base" & which == "main" & line == "straight"]; cat("\nOutcome by the rules:", outcome(z), "\n")
  for (n in z$link) { q <- z[link == n]; y <- r$random[link == n & is.finite(inside)]; cat(sprintf("%s: %.1f%% inside, half width %.2f; %.1f%% of %d random deals at or below that share; %s\n", n, q$inside, q$half, 100 * mean(y$inside <= q$inside), nrow(y), paste(c(because(q), "")[1], collapse = ""))) }
} else if (length(a) >= 3) {
  file <- a[1:3]; o <- a[-(1:3)]; source("R/check_one_model.R"); if (any(!grepl("^(guess|out)=.+", o))) stop("not understood: ", paste(o, collapse = " ")); get <- function(k) { v <- o[startsWith(o, paste0(k, "="))]; if (length(v)) sub("^[a-z]+=", "", v[1]) }
  guess <- get("guess"); if (!is.null(guess)) { guess <- suppressWarnings(as.numeric(guess)); if (is.na(guess)) stop("guess has to be a number.") }
  w <- fread(file[3], colClasses = "character"); if (!all(c("model", "developer") %in% names(w))) stop(file[3], ": columns model and developer are needed.")
  r <- from_tables(read_answers(file[1]), read_answers(file[2]), w, guess); show_converted(r, guess); if (!is.null(get("out"))) fwrite(r$rows[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], get("out"))
} else if (sys.nframe() == 0L) cat(sub("^# ?", "", readLines("R/convert_score.R")[1:16]), sep = "\n")
