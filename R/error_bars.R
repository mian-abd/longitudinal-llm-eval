# Do error bars hold? A model's result on some questions, and the line of all other makers, foretell its result on other questions.
# How often does the real result lie inside the 95% bar? Exploratory, on revisions that were opened before (MMBench: after its test).
#   textbook:   the usual formula for a share of right answers, for both sets of questions (Miller 2024; "generalized accuracy" in NIST AI 800-3 without repeated runs)
#   questions:  leaving out blocks of questions (R/single_model_miss.R); knows that hard questions are hard for all models, and the error of the line
#   kinds:      the same, leaving out whole kinds of question, where the files name them
#   neighbours: how far the models of all OTHER makers lie from the line, on the same questions
#   Rscript R/error_bars.R       a minute. Writes results/error_bars.csv (one row per comparison), results/error_bars_models.csv (one per model)
source("R/revision_measures.R"); source("R/single_model_miss.R"); suppressPackageStartupMessages(library(parallel)); RNGkind("L'Ecuyer-CMRG"); set.seed(20261230)

bars <- function(set, setup, what, X, Y, f, model, q, kind = NULL) {
  colnames(X) <- paste0("x", seq_len(ncol(X))); colnames(Y) <- paste0("y", seq_len(ncol(Y))); q <- copy(q); q[, id := c(colnames(X), colnames(Y))]; r <- K_of(X, Y, f, questions = q)
  G <- uniqueN(f); w <- 1 / ave(seq_along(f), f, FUN = length); w <- w / sum(w); nx <- ncol(X); ny <- ncol(Y); px <- rowMeans(X); py <- rowMeans(Y); lx <- logit_of(px, nx); ly <- logit_of(py, ny)
  b <- coef(lm(ly ~ lx, weights = w))[2]; pf <- py + r$e / 100; vp <- function(p, n) pmax(p * (1 - p), .25 / n) / n
  half <- list(textbook = qnorm(.975) * 100 * sqrt(vp(pf, ny) + (b * pf * (1 - pf) / pmax(px * (1 - px), .25 / nx))^2 * vp(px, nx)), questions = qt(.975, BLOCKS - 1) * sqrt(r$v))
  if (!is.null(kind)) { q[, kind := kind]; k <- K_of(X, Y, f, questions = q, unit = "kind", as_blocks = TRUE, deals = 1); half$kinds <- qt(.975, uniqueN(kind) - 1) * sqrt(k$v) }
  half$neighbours <- qt(.975, G - 2) * sapply(seq_along(f), function(i) { o <- f != f[i]; sqrt(mean(tapply(r$e[o]^2, f[o], mean))) })
  v <- (half$textbook / qnorm(.975))^2; mk <- unique(f); ratio <- function(i) sqrt(by_maker(r$e[i]^2, f[i]) / by_maker(v[i], f[i])); R0 <- ratio(rep(TRUE, length(f)))      # typical miss over what the textbook formula expects
  top <- mk[which.max(sapply(mk, function(z) mean(r$e[f == z]^2)))]; without <- ratio(f != top)                                    # without the maker that misses most
  j <- log(sapply(mk, function(z) ratio(f != z))); s <- qt(.95, G - 1) * sqrt((G - 1) / G * sum((j - mean(j))^2))
  one <- data.table(set, setup, what, model, maker = f, foretold = 100 * pf, real = 100 * py, miss = r$e, as.data.table(half))
  row <- data.table(set, setup, what, models = length(f), makers = G, from = nx, to = ny, kinds = if (is.null(kind)) NA_integer_ else uniqueN(kind), typical_miss = r$row$miss, expected = sqrt(by_maker(v, f)), ratio = R0, ratio_low = R0 * exp(-s), ratio_high = R0 * exp(s), ratio_without = without, K = r$row$K, noise_questions = r$row$noise, ratio_questions = r$row$miss / r$row$noise)   # the last two: noise that knows which questions are shared
  for (h in names(half)) row[, paste0(c("holds_", "width_"), h) := .(100 * sum(w * (abs(r$e) <= half[[h]])), sum(w * half[[h]]))]
  list(row = row, one = one) }

# control: the questions of one version dealt into two halves at random, 50 times; limits: 5% and 95% of the draws
dealt <- function(s, X, f, draws = 50) { h <- ncol(X) %/% 2; r <- sapply(seq_len(draws), function(i) { z <- sample(ncol(X)); A <- X[, z[1:h]]; B <- X[, z[(h + 1):(2 * h)]]; e <- misses(rowSums(A), h, rowSums(B), h, f); p <- rowMeans(X); v <- 2 * 100^2 * p * (1 - p) / h
    c(by_maker(e^2, f), by_maker(v, f)) }); q <- sqrt(r[1, ] / r[2, ]); list(row = data.table(set = s, setup = "one run", what = "control: dealt at random", models = length(f), makers = uniqueN(f), from = h, to = h, typical_miss = sqrt(mean(r[1, ])), expected = sqrt(mean(r[2, ])),
    ratio = sqrt(mean(r[1, ]) / mean(r[2, ])), ratio_low = quantile(q, .05), ratio_high = quantile(q, .95)), one = NULL) }

RUN <- "one run"      # old and new questions answered in the same run: a change of set-up between the versions plays no part
one <- function(s) {
  S <- load_set(s); f <- as.character(S$models$family); p <- S$qn$partner; kept <- !is.na(p); how <- label(S); O <- S$old; N <- S$new; m <- as.character(S$models[[1]])
  co <- clus(S$qo); cn <- clus(S$qn); if (is.null(S$qn$cluster)) cn <- paste0("new", cn); cn[kept] <- co[p[kept]]; all <- unique(c(co, cn))
  qo <- data.table(id = "", part = "old", category = as.character(S$qo$subject), unit = match(co, all)); qn <- data.table(id = "", part = "new", category = as.character(S$qn$subject), unit = match(cn, all))
  same <- which(kept & how == "untouched"); added <- which(!kept); changed <- which(kept & how != "untouched"); removed <- setdiff(seq_len(ncol(O)), p); same_old <- p[same]
  go <- function(what, X, Y, a, b, ...) if (min(ncol(X), ncol(Y)) >= 50 && !identical(unname(X), unname(Y))) list(bars(s, if (what %in% c("same questions", "whole score")) S$setup else RUN, what, X, Y, f, m, rbind(a, b), ...))
  month <- function(i) if (s == "livecodebench") as.character(S$qn$month[i])
  given <- function(L) lapply(L, function(l) { l$row[, answers := if (what %in% c("same questions", "whole score")) S$answers else "one run"]; l })
  given(c(go("added questions", N[, same, drop = FALSE], N[, added, drop = FALSE], qn[same], qn[added], kind = if (s == "livecodebench") month(c(same, added))),
    go("removed questions", O[, same_old, drop = FALSE], O[, removed, drop = FALSE], qo[same_old], qo[removed]),
    go("changed questions", N[, same, drop = FALSE], N[, changed, drop = FALSE], qn[same], qn[changed]), if (S$answers == "rerun") go("same questions", O[, same_old, drop = FALSE], N[, same, drop = FALSE], qo[same_old], qn[same]), go("whole score", O, N, qo, qn),
    if (s %in% c("open134", "chat142c")) { src <- fread("data/derived/mmlu_pro_sources.csv"); src <- src$src[match(S$qn$id, src$id)]; stopifnot(!anyNA(src)); a <- which(startsWith(src, "ori_mmlu")); b <- which(!startsWith(src, "ori_mmlu"))
      c(go("other sources, same run", N[, a], N[, b], qn[a], qn[b], kind = src[c(a, b)]), list(dealt(s, N[, a], f))) })) }
sets <- c("open134", "chat142c", "hosted42", "redux134", "livebench", "livecodebench", "swebench_verified", "swebench_lite", "cifar_v4", "cifar_v6", "gsm_direct", "gsm_steps", paste0("bfcl_", c("b0", "b1", "b2", "b2_control", "b3", "b4", "b4_control", "b5", "b6")))
R <- unlist(mclapply(sets, one, mc.cores = 10, mc.set.seed = TRUE), recursive = FALSE)

# MMBench, English, the models of the test
Q <- fread("results/mmbench_questions.csv"); info <- merge(fread("results/mmbench_models.csv", na.strings = NULL), fread("results/mmbench_replies.csv"), by = "model"); D <- fread("data/derived/mmbench/real_EN.csv.gz")
wide <- function(v) { d <- dcast(D[version == v], model ~ id, value.var = "right"); m <- as.matrix(d[, -1]); rownames(m) <- d$model; m }; X <- wide("new"); O <- wide("old"); id <- function(p) as.character(Q[part %in% p, id])
d <- info[language == "EN" & equal >= .9 & pmax(lost_identical, lost_added, lost_removed) <= .02]; d <- d[!same_as %in% model]; d <- d[rowMeans(X[model, id("identical")]) >= .2]
mm <- function(what, X, Y, a, b, ...) list(bars("mmbench", if (what == "whole score") "same" else RUN, what, X[d$model, a], Y[d$model, b], d$maker, d$model, rbind(Q[match(a, id), .(id = "", part, category, unit)], Q[match(b, id), .(id = "", part, category, unit)]), ...)); i <- id("identical"); a <- id("added"); g <- id("removed")
R <- c(R, list(dealt("mmbench", X[d$model, i], d$maker)), mm("added questions", X, X, i, a, kind = Q[match(c(i, a), id), category]), mm("removed questions", O, O, i, g, kind = Q[match(c(i, g), id), category]), mm("whole score", O, X, c(i, g), c(i, a), kind = Q[match(c(i, g, i, a), id), category]))
# the same questions under other examples (HELM Classic) or another prompt (Dash 2026), loaded as in R/single_models_prompts.R
for (x in as.list(parse("R/helm_kinds.R"))) if (is.call(x) && identical(x[[1]], as.name("<-")) && identical(x[[2]], as.name("maker_of"))) eval(x)
for (x in as.list(parse("R/single_models_prompts.R"))) if (is.call(x) && identical(x[[1]], as.name("<-")) && as.character(x[[2]])[1] %in% c("wide", "helm", "dash")) eval(x)
P <- list(); pair <- function(D, a, b, f, unit, category, name, what) { P[[length(P) + 1]] <<- bars(paste0(name, ": ", a, " to ", b), "changed", "same questions", D[[a]], D[[b]], f, rownames(D[[a]]), data.table(id = "", part = rep(c("a", "b"), each = ncol(D[[a]])), category = rep(category, 2), unit = rep(unit, 2))); NULL }
for (s in c("babi", "bbq", "lsat", "truthfulqa")) helm(s); for (g in c("strict", "lenient")) dash(g); R <- c(R, P)
rows <- rbindlist(lapply(R, `[[`, "row"), fill = TRUE); each <- rbindlist(lapply(R, `[[`, "one"), fill = TRUE); num <- function(d) { n <- names(which(sapply(d, is.double))); d[, (n) := lapply(.SD, round, 2), .SDcols = n] }
rows[set == "mmbench", answers := fifelse(what == "whole score", "mostly the same", "one run")]; rows[is.na(answers), answers := "rerun"]
# the function-calling leaderboard: models that met the change against models of the same update that did not
two <- function(a, b) { x <- rows[set == a & what == "whole score"]; y <- rows[set == b & what == "whole score"]; s <- sqrt((log(x$ratio_high / x$ratio_low) / 2)^2 + (log(y$ratio_high / y$ratio_low) / 2)^2); r <- x$ratio / y$ratio; data.table(met = a, control = b, ratio_met = x$ratio, ratio_control = y$ratio, times = r, low = r * exp(-s), high = r * exp(s)) }
fwrite(num(rbind(two("bfcl_b2", "bfcl_b2_control"), two("bfcl_b4", "bfcl_b4_control"))), "results/error_bars_controls.csv")
fwrite(num(rows), "results/error_bars.csv"); fwrite(num(each), "results/error_bars_models.csv"); options(width = 230)
print(rows[order(what, set), .(set, setup, what, makers, from, to, miss = typical_miss, K, expected, ratio, ratio_low, ratio_high, holds_textbook, holds_questions, holds_kinds, holds_neighbours, width_textbook, width_neighbours)], nrows = 100)
