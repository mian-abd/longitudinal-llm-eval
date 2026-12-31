# Tests of R/check_one_model.R, started from there:   Rscript R/check_one_model.R selftest | known
if (a[1] == "selftest") {
  # truth: every model has a skill, and from one set to the other it moves by a normal amount on logits that is worth about `true` points
  answers <- function(th, h, p) { m <- matrix(as.integer(runif(length(th) * length(h)) < plogis(outer(th, h, "-"))), length(th)); dimnames(m) <- list(sprintf("m%02d", seq_along(th)), paste0(p, seq_along(h))); m }
  world <- function(z, true, twice, n = 90, G = 30, nq = 1500) { set.seed(1000 * z + 10 * true + twice); f <- rep(sprintf("d%02d", 1:G), length.out = n); th <- rnorm(G, .4, .5)[match(f, unique(f))] + rnorm(n, 0, .4); hx <- rnorm(nq); hy <- if (twice) hx else rnorm(nq, .3)
    s <- true / 100 / mean(plogis(outer(th, hy, "-")) * (1 - plogis(outer(th, hy, "-")))); r <- check_one_model(answers(th, hx, "a"), answers(th + rnorm(n, 0, s), hy, if (twice) "a" else "b"), f, deals = 3, draws = 0)$table[1]; r[, `:=`(true = true, twice = twice)]; r }
  G <- CJ(z = 1:80, true = c(0, 2, 4), twice = c(FALSE, TRUE)); S <- rbindlist(mcmapply(world, G$z, G$true, G$twice, SIMPLIFY = FALSE, mc.cores = CORES))
  S <- S[, .(K = signed_root(mean(sign(K) * K^2)), interval_holds = mean(low <= true & high >= true), over_0 = mean(low > 0), coverage = mean(by_model)), .(twice, true)][order(twice, true)]; print(S, digits = 3)
  # without any true error K^2 comes out about 0.1 square points too high, so K itself is judged only where there is an error
  stopifnot(S[true == 0, abs(K^2)] < .2, S[true > 0, abs(K - true)] < .15, S[true == 0, over_0] < .1, S[true > 0, interval_holds] > .8, S[true == 0 & !twice, abs(coverage - 95)] < 2, S[true == 4 & !twice, coverage] < 65, is.na(S[(twice), coverage]))
  # files, switches and every refusal once (the logits add half a question, which is up to 50 / 120 points here)
  d <- file.path(tempdir(), "check"); dir.create(d, FALSE); p <- function(x) file.path(d, x); set.seed(2); th <- rnorm(20, .4, .6); long <- function(m) { z <- as.data.table(as.table(m)); setnames(z, c("model", "question", "correct")); z }
  g <- long(answers(th, rnorm(120), "q")); h <- long(answers(th, rnorm(120), "r")); w <- data.table(model = sprintf("m%02d", 1:20), developer = rep(letters[1:10], 2)); for (n in c("g", "h", "w")) fwrite(get(n), p(n))
  run <- function(x = "g", y = "h", z = "w", ...) from_files(p(x), p(y), if (z == "each") z else p(z), draws = 10, ...); refuses <- function(e, why) { e <- try(e, silent = TRUE); stopifnot(inherits(e, "try-error"), grepl(why, e)) }
  r <- run(limit = 1.5); stopifnot(r$shared == 0, r$from == 120, nrow(r$models) == 40, r$verdict %in% c("above", "below", "undecided"), nrow(r$control) == 10, !length(r$odd)); stopifnot(run("g", "g")$same, is.na(run("g", "g")$table$by_model), abs(run("g", "g")$table$K) < 50 / 120, run(z = "each")$developers == 20)
  fwrite(g[-1], p("gap")); refuses(run("gap"), "did not answer"); r <- run("gap", drop = "models"); stopifnot(r$n == 19); r <- run("gap", drop = "questions"); stopifnot(r$n == 20, r$from == 119); refuses(run("gap", drop = "all"), "models or questions")
  fwrite(rbind(g, g[1]), p("two")); refuses(run("two"), "twice"); fwrite(copy(g)[, correct := correct / 2], p("half")); refuses(run("half"), "0 or 1"); fwrite(g[, .(model, question)], p("bare")); refuses(run("bare"), "are needed"); fwrite(g[question %in% paste0("q", 1:30)], p("short")); refuses(run("short"), "too few")
  fwrite(w[-1], p("none")); refuses(run(z = "none"), "no developer"); fwrite(rbind(w, w[1]), p("double")); refuses(run(z = "double"), "twice"); fwrite(copy(w)[, developer := rep(letters[1:5], 4)], p("few")); refuses(run(z = "few"), "at least 8"); fwrite(data.table(question = c("q1", "q1"), unit = 1), p("units")); refuses(run(units = p("units")), "each question once")
  b <- copy(h); b[model == "m03", correct := sample(correct)]; fwrite(b, p("wrong")); m <- run("g", "wrong"); stopifnot("m03" %in% m$odd || sd(b[model == "m03", correct]) == 0); x <- run("g", "h", guess = 50); stopifnot(length(x$near) > 0); part <- rbind(g[question %in% paste0("q", 1:60)], h); fwrite(part, p("part")); stopifnot(run("g", "part")$shared == 60)
  cat("SELFTEST PASS\n")
} else {
  o <- fread("results/one_scale.csv"); name <- function(m, p) { colnames(m) <- paste0(p, seq_len(ncol(m))); m }
  job <- function(what, X, Y, f, units = NULL, line = "straight", everyone = FALSE) list(what = what, X = X, Y = Y, f = f, units = units, line = line, everyone = everyone)
  # HellaSwag, both directions
  Q <- fread("results/hellaswag_questions.csv"); w <- fread("results/hellaswag_models.csv", na.strings = NULL); z <- dcast(fread("data/derived/hellaswag/real.csv.gz"), model ~ id, value.var = "right"); M <- as.matrix(z[, -1]); rownames(M) <- z$model; M <- M[, as.character(Q$id)]; i <- Q$source == "activitynet"
  M <- M[rowMeans(M[, i]) >= .35, ]; f <- w$maker[match(rownames(M), w$model)]; u <- Q[, .(question = as.character(id), unit, category = paste(source, part))]; H <- list(X = M[, i], Y = M[, !i], f = f, units = u)
  J <- list(job("HellaSwag, one run: ActivityNet to WikiHow", H$X, H$Y, f, u), job("HellaSwag, one run: WikiHow to ActivityNet", H$Y, H$X, f, u))
  # MMBench: identical and added questions in the files of the new version; models as in R/mmbench.R. Published without the rule on the range
  Q <- fread("results/mmbench_questions.csv"); x <- readLines("R/mmbench.R"); mode <- "real"; e <- new.env(); assign("mode", mode, e); from <- grep("^Q <- fread", x); eval(parse(text = x[from:(grep("^# ---- groups of models against each other", x) - 1)]), e)
  E <- evalq({ d <- strong_enough(usable(), M$EN$new); list(X = pick(M$EN$new, d$model, ids("identical")), Y = pick(M$EN$new, d$model, ids("added")), f = d$maker) }, e); J <- c(J, list(job("MMBench, one run: common to added questions", E$X, E$Y, E$f, Q[, .(question = as.character(id), unit, category)], everyone = TRUE)))
  # MMLU at two evaluators, and the control; models as in R/two_places.R
  x <- readLines("R/two_places.R"); e <- new.env(); assign("mode", mode, e); for (k in c("^RULE <- ", "^broken <- ", "^unpack <- ")) eval(parse(text = grep(k, x, value = TRUE)), e); eval(parse(text = x[grep("^if \\(mode == \"try\"\\) source", x)]), e); k <- grep("^load_arm <- ", x); eval(parse(text = x[k:(k + 1)]), e)
  for (s in c(M = "M", R = "R")) { D <- e$load_arm(s); px <- rowMeans(D$X); keep <- !e$broken(px, rowMeans(D$Y), e$RULE[[s]]) & px >= e$RULE[[s]]$floor; X <- name(D$X, "q")[keep, ]; Y <- name(D$Y, "q")[keep, ]; rownames(X) <- rownames(Y) <- D$i$model[keep]; J <- c(J, list(job(c(M = "MMLU, two places", R = "MMLU, one place, run again")[[s]], X, Y, D$i$maker[keep]))) }
  # MMLU-Pro by source, and CIFAR-10.1 (published without the rule on the range)
  source("R/revision_measures.R"); g <- readLines("R/mmlu_groups.R"); eval(parse(text = g[grepl("^MAKER <- ", g)])); src <- fread("data/derived/mmlu_pro_sources.csv")
  for (s in c("open134", "chat142c")) { S <- load_set(s); l <- as.character(S$models$family); own <- startsWith(src$src[match(S$qn$id, src$id)], "ori_mmlu"); l <- ifelse(l %in% names(MAKER), MAKER[l], l); who <- c(open134 = "134 open models", chat142c = "140 chat models")[[s]]; t <- "MMLU-Pro, one run: questions from MMLU to questions of other sources, "
    J <- c(J, list(job(paste0(t, who), name(S$new[, own], "a"), name(S$new[, !own], "b"), l, everyone = TRUE), job(paste0(t, "with a parabola, ", who), name(S$new[, own], "a"), name(S$new[, !own], "b"), l, line = "parabola"))) }
  S <- load_set("cifar_v4"); J <- c(J, list(job("CIFAR-10 to CIFAR-10.1 (v4), image models", name(S$old, "a"), name(S$new, "b"), as.character(S$models$family), everyone = TRUE)))
  R <- rbindlist(mclapply(J, function(j) cbind(what = j$what, check_one_model(j$X, j$Y, j$f, j$units, draws = 0, deals = 60, everyone = j$everyone)$table[line == j$line]), mc.cores = CORES)); o <- o[match(R$what, what)]; stopifnot(!anyNA(o$K))
  out <- R[, .(what = substr(what, 1, 60), K, was = o$K, low, was_low = o$low, high, was_high = o$high, by_developer, was_dev = o$inside, by_model, was_model = o$inside_models)]; options(width = 220); print(out[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)])
  far <- out[, pmax(abs(K - was), abs(low - was_low), abs(high - was_high))]; cat("largest difference:", round(max(far), 3), "points;", round(out[, max(abs(by_developer - was_dev), abs(by_model - was_model), na.rm = TRUE)], 2), "in coverage\n")
  # 200 random halves of HellaSwag with the real threshold: it must hardly ever say "above"
  k <- check_one_model(H$X, H$Y, H$f, H$units, limit = 1.5, deals = 1, draws = 200)$control; cat("random halves of HellaSwag:", sum(k$low > 1.5), "of 200 above 1.5; K on average", round(signed_root(mean(sign(k$K) * k$K^2)), 2), "\n")
  stopifnot(far < .03, out[, max(abs(by_developer - was_dev), abs(by_model - was_model), na.rm = TRUE)] < .5, sum(k$low > 1.5) <= 10); cat("KNOWN PASS\n")
}
