# HellaSwag: does the forecast for one model fail when the questions come from the other source, and hold inside one source from some topics to others?
#   Rscript R/hellaswag.R try     questions, models and verdicts all made up, to try the program before the data are here
#   Rscript R/hellaswag.R dry     the real questions and models, made-up verdicts (python/hellaswag_store.py dry)
#   Rscript R/hellaswag.R real    once, after python/hellaswag_store.py real
# Rules: notes/rules_hellaswag.md. Writes results/hellaswag_{numbers,control,curve}.csv and results/hellaswag_verdict.txt (try, dry: into data/derived/hellaswag/).
source("R/single_model_miss.R"); library(parallel); RNGkind("L'Ecuyer-CMRG"); LIMIT <- 1.5; DRAWS <- 200; CORES <- 12; LINES <- c("straight", "parabola")
mode <- commandArgs(TRUE); if (length(mode) != 1 || !mode %in% c("try", "dry", "real")) stop("try, dry or real")
out <- if (mode == "real") "results" else file.path("data/derived/hellaswag", mode); dir.create(out, FALSE, TRUE)
if (mode == "real" && file.exists("results/hellaswag_numbers.csv")) stop("already opened")
if (mode == "real") { l <- grep("^\\| `[^`]+` \\| `[0-9a-f]{64}` \\|", readLines("notes/rules_hellaswag.md"), value = TRUE); want <- sub("^\\| `[^`]+` \\| `([0-9a-f]{64})`.*$", "\\1", l); name <- sub("^\\| `([^`]+)`.*$", "\\1", l)
  if (!length(l) || any(sub(" .*$", "", system2("shasum", c("-a", "256", shQuote(name)), stdout = TRUE)) != want)) stop("not frozen, or changed since the freeze") }
set.seed(20261230)

# ---- the measure: R/single_model_miss.R with a second line, and without models that lie outside the range of all other makers
inside <- function(lx, f) { u <- unique(f); r <- sapply(u, function(m) range(lx[f != m])); i <- match(f, u); lx >= r[1, i] & lx <= r[2, i] }
off <- function(x, nx, y, ny, f, line, logits = FALSE) {                   # forecast minus real result, in points (or logits); the own maker is not in the line
  px <- x / nx; py <- y / ny; lx <- logit_of(px, nx); ly <- logit_of(py, ny); w <- 1 / ave(seq_along(f), f, FUN = length); lx <- lx - sum(w * lx) / sum(w)
  Z <- if (line == "straight") cbind(1, lx) else cbind(1, lx, lx^2); p <- ncol(Z); k <- which(upper.tri(diag(p), TRUE), arr.ind = TRUE)
  P <- cbind(w * Z[, k[, 1]] * Z[, k[, 2]], w * Z * ly); u <- unique(f); S <- matrix(colSums(P), length(u), ncol(P), byrow = TRUE) - rowsum(P, f)[u, , drop = FALSE]
  B <- t(sapply(seq_along(u), function(i) { A <- matrix(0, p, p); A[k] <- S[i, seq_len(nrow(k))]; A[lower.tri(A)] <- t(A)[lower.tri(A)]; solve(A, S[i, nrow(k) + seq_len(p)], tol = 1e-14) }))
  fit <- rowSums(Z * B[match(f, u), , drop = FALSE]); if (logits) fit - ly else 100 * (plogis(fit) - py) }
mean_of <- function(z, f, i) by_maker(z[i], f[i])

# M, N and M - N without each maker, for one pair of question sets
pieces <- function(X, Y, f, line, wx = rep(1, ncol(X)), deals = DEALS, logits = FALSE) {
  a <- list(rowSums(X * rep(wx, each = nrow(X))), rep(sum(wx), nrow(X)), rowSums(Y), rep(ncol(Y), nrow(Y))); lx <- logit_of(a[[1]] / a[[2]], a[[2]]); ok <- inside(lx, f); q <- Q[match(c(colnames(X), colnames(Y)), id)]; ix <- seq_len(ncol(X))
  e <- off(a[[1]], a[[2]], a[[3]], a[[4]], f, line, logits)
  tX <- t(X) * wx; tY <- t(Y); by_block <- function(tZ, w, b) { right <- matrix(0, ncol(tZ), BLOCKS); z <- rowsum(tZ, b); right[, as.integer(rownames(z))] <- t(z); list(right = right, n = matrix(tapply(w, factor(b, seq_len(BLOCKS)), sum, default = 0), ncol(tZ), BLOCKS, byrow = TRUE)) }      # no answer is missing here
  v <- rowMeans(sapply(seq_len(deals), function(d) { b <- deal(q, q$unit); A <- by_block(tX, wx, b[ix]); B <- by_block(tY, rep(1, ncol(Y)), b[-ix])
    t <- sapply(seq_len(BLOCKS), function(k) off(a[[1]] - A$right[, k], a[[2]] - A$n[, k], a[[3]] - B$right[, k], a[[4]] - B$n[, k], f, line, logits)); (BLOCKS - 1) / BLOCKS * rowSums((t - rowMeans(t))^2) }))
  j <- sapply(unique(f), function(z) { i <- f != z; k <- inside(lx[i], f[i]); r <- off(a[[1]][i], a[[2]][i], a[[3]][i], a[[4]][i], f[i], line, logits); mean_of(r^2 - v[i], f[i], k) })
  list(M = mean_of(e^2, f, ok), N = mean_of(v, f, ok), j = j, e = e, v = v, ok = ok, makers = uniqueN(f[ok]), common = ncol(X), target = ncol(Y), spread = sd(100 * rowMeans(Y)[ok]), spread_from = sd(100 * (a[[1]] / a[[2]])[ok])) }
limits <- function(p) { G <- length(p$j); s <- sqrt((G - 1) / G * sum((p$j - mean(p$j))^2)); root <- function(z) sign(z) * sqrt(abs(z))
  data.table(models = sum(p$ok), not_scored = sum(!p$ok), makers = p$makers, common = p$common, target = p$target, miss = sqrt(p$M), noise = sqrt(p$N), K = root(p$M - p$N), low = root(p$M * exp(-qt(.95, G - 1) * s / p$M) - p$N), high = root(p$M * exp(qt(.975, G - 1) * s / p$M) - p$N), spread = p$spread, spread_from = p$spread_from) }
average <- function(L) { m <- function(k) mean(sapply(L, `[[`, k)); list(M = m("M"), N = m("N"), j = rowMeans(sapply(L, `[[`, "j")), ok = rowMeans(sapply(L, `[[`, "ok")) > .5, makers = L[[1]]$makers, common = round(m("common")), target = round(m("target")), spread = m("spread"), spread_from = m("spread_from")) }
both <- function(X, Y, f, ...) rbindlist(lapply(LINES, function(l) cbind(line = l, limits(pieces(X, Y, f, l, ...)))))
judge <- function(r) if (all(r$low > LIMIT)) "above" else if (all(r$high < LIMIT)) "below" else "undecided"

# ---- data
if (mode == "try") {
  n <- 10042; act <- 180; how <- 20; Q <- data.table(id = as.character(seq_len(n)), source = rep(c("activitynet", "wikihow"), c(3243, 6799))); Q[, topic := ifelse(source == "activitynet", sample(act, .N, TRUE), act + sample(how, .N, TRUE))]; Q[, part := ifelse(topic %% 2 == 0, "indomain", "zeroshot")]
  Q[, unit := paste(source, topic, sample(ceiling(.N / 2), .N, TRUE)), topic]; Q[, group := fifelse(source == "wikihow" & topic <= act + 6, "things", fifelse(source == "wikihow" & topic <= act + 12, "people", ""))]; Q[, words := round(pmax(3, rnorm(.N, ifelse(source == "wikihow", 25, 12), 5)))]; mk <- paste("maker", 1:46); info <- data.table(model = paste0("m", 1:360)); info[, `:=`(maker = sample(rep(mk, times = pmax(1, round(360 * prop.table(1 / seq_along(mk)))))[1:360]), kind = sample(c("base", "fine-tuned"), 360, TRUE), merged = sample(c("", "yes"), 360, TRUE, c(.9, .1)), quantised_run_listed = "")]; info[is.na(maker), maker := "maker 1"]
  hard <- rnorm(n, ifelse(Q$source == "wikihow", .6, 0), 1.1); lean <- rnorm(46, 0, .1); names(lean) <- mk; at <- rnorm(46, 1.3, .7); names(at) <- mk
  R <- t(sapply(seq_len(360), function(i) { z <- at[info$maker[i]] + rnorm(1, 0, .35) + (lean[info$maker[i]] + rnorm(1, 0, .05)) * ifelse(Q$source == "wikihow", 1, -1) - hard; as.integer(runif(n) < .25 + .75 * plogis(z)) })); dimnames(R) <- list(info$model, Q$id); PLAIN <- R
} else {
  Q <- fread("results/hellaswag_questions.csv"); Q[, `:=`(id = as.character(id), category = NULL)]; info <- fread("results/hellaswag_models.csv", na.strings = NULL); d <- fread(sprintf("data/derived/hellaswag/%s.csv.gz", mode))
  wide <- function(v) { z <- dcast(d, model ~ id, value.var = v); m <- as.matrix(z[, -1]); rownames(m) <- z$model; m[, Q$id] }; R <- wide("right"); PLAIN <- wide("plain"); info <- info[match(rownames(R), model)] }
Q[, category := paste(source, part)]                                         # blocks are spread evenly over source and part
from_a <- Q[source == "activitynet", id]; to_w <- Q[source == "wikihow", id]
near_chance <- rowMeans(R[, from_a]) < .35; info <- info[!near_chance]; R <- R[!near_chance, ]; PLAIN <- PLAIN[!near_chance, ]; f <- info$maker
if (uniqueN(f) < 25) { writeLines("The test is not held: fewer than 25 makers.", file.path(out, "hellaswag_verdict.txt")); stop("fewer than 25 makers") }
pick <- function(i, M = R, m = rep(TRUE, nrow(M))) M[m, i, drop = FALSE]

# ---- arm S: the activities of ActivityNet dealt into two halves; it has a verdict only if they are enough, else it is shown beside (rules, section 2)
effective <- function(topic) { s <- table(topic); 1 / sum((s / sum(s))^2) }; top <- function(i) Q$topic[match(i, Q$id)]; src <- function(i) Q$source[match(i, Q$id)]
by_topic <- split(from_a, top(from_a))
halves <- function(d, cap = Inf) { set.seed(d); z <- lapply(by_topic, function(x) if (length(x) > cap) x[sample.int(length(x), cap)] else x)[sample.int(length(by_topic))]; first <- cumsum(lengths(z)) <= sum(lengths(z)) / 2; list(a = unlist(z[first], use.names = FALSE), b = unlist(z[!first], use.names = FALSE)) }
inner <- median(sapply(1:200, function(d) { h <- halves(d); min(effective(top(h$a)), effective(top(h$b))) })); held <- inner >= 30
arm_S <- function(M = R, m = rep(TRUE, nrow(M)), draws = 200, logits = FALSE, cap = Inf) lapply(setNames(LINES, LINES), function(l) average(mclapply(seq_len(draws), function(d) { h <- halves(d, cap); pieces(pick(h$a, M, m), pick(h$b, M, m), f[m], l, deals = 2, logits = logits) }, mc.cores = CORES)))
show <- function(P) rbindlist(lapply(LINES, function(l) cbind(line = l, limits(P[[l]]))))

# ---- the two arms
O <- lapply(setNames(LINES, LINES), function(l) pieces(pick(from_a), pick(to_w), f, l, deals = 100)); o <- show(O); S <- arm_S(); s <- show(S); vo <- judge(o); vs <- if (held) judge(s) else "not held"
rows <- list(); add <- function(name, r, kind = "beside") rows[[length(rows) + 1]] <<- cbind(kind = kind, row = name, r)
add("O: ActivityNet to WikiHow", o, "decides"); add("S: inside ActivityNet, some activities to others", s, if (held) "decides" else "beside")
# difference of the squares, both arms without the same maker
for (l in LINES) { k <- names(O[[l]]$j); g <- length(k); z <- O[[l]]$j[k] - S[[l]]$j[k]; h <- qt(.95, g - 1) * sqrt((g - 1) / g * sum((z - mean(z))^2)); D <- (O[[l]]$M - O[[l]]$N) - (S[[l]]$M - S[[l]]$N); add("K squared of O minus K squared of S", data.table(line = l, K = D, low = D - h, high = D + h)) }

# ---- the stop rule: random halves
some <- function(u, n) { t <- u[, .N, unit][sample.int(.N)]; u[unit %in% t[cumsum(N) <= n, unit], id] }; size <- min(length(from_a), length(to_w))
control <- rbindlist(mclapply(seq_len(DRAWS), function(d) { set.seed(d); a <- some(Q, size); b <- some(Q[!id %in% a], size); r <- both(pick(a), pick(b), f, deals = 2); data.table(draw = d, common = length(a), target = length(b), K2_straight = r$K[1] * abs(r$K[1]), K2_parabola = r$K[2] * abs(r$K[2]), verdict = judge(r)) }, mc.cores = CORES))
fwrite(control[, .(draw, common, target, K2_straight = round(K2_straight, 3), K2_parabola = round(K2_parabola, 3), verdict)], file.path(out, "hellaswag_control.csv")); faulty <- sum(control$verdict == "above") > DRAWS / 20 || abs(mean(control$K2_straight)) > 1 || abs(mean(control$K2_parabola)) > 1

# ---- shown beside, without a verdict (rules, section 8)
arms <- function(name, m = rep(TRUE, nrow(R)), M = R) { if (uniqueN(f[m]) < 5) return(invisible()); add(paste0("O, ", name), both(pick(from_a, M, m), pick(to_w, M, m), f[m], deals = 5)); add(paste0("S, ", name), show(arm_S(M, m, 40))) }
rare <- Q$id[colMeans(R) <= .1]; keep <- function(i) setdiff(i, rare); add(sprintf("O, without %d questions that at most a tenth of the models get right (not blind)", length(rare)), both(pick(keep(from_a)), pick(keep(to_w)), f))
arms("without division by length (acc)", M = PLAIN)
matched <- { w <- Q[, .(id, source, bin = pmin(floor(words / 3), 15))]; k <- w[, .(a = sum(source == "activitynet"), b = sum(source == "wikihow")), bin][, n := pmin(a, b)]; set.seed(1); lapply(c("activitynet", "wikihow"), function(z) unlist(lapply(seq_len(nrow(k)), function(i) { t <- w[source == z & bin == k$bin[i], id]; t[sample.int(length(t), k$n[i])] }))) }
if (length(matched[[1]]) >= 300) add("O, answers of matched length", both(pick(matched[[1]]), pick(matched[[2]]), f))
hundred <- function(r) { r[, `:=`(miss = 100 * miss, noise = 100 * noise, K = 100 * K, low = 100 * low, high = 100 * high)]; r }; add("O, in logits times 100", hundred(both(pick(from_a), pick(to_w), f, logits = TRUE))); add("S, in logits times 100", hundred(show(arm_S(draws = 40, logits = TRUE))))
worst <- names(which.max(tapply((O$straight$e^2 - O$straight$v)[O$straight$ok], f[O$straight$ok], mean))); arms(paste("without the maker that misses most:", worst), f != worst); for (z in names(which(table(f) >= 5))) if (z != worst) arms(paste("without", z), f != z)
arms("base models", info$kind == "base"); arms("fine-tuned models", info$kind != "base"); arms("without merged models", info$merged != "yes"); arms("without models with a second, quantised run", info$quantised_run_listed != "yes"); if ("pool" %in% names(info)) arms("only the models used for MMLU", info$pool != "added")
add("S, at most 50 questions of an activity (thought of after the topics were counted)", show(arm_S(cap = 50)))
some_of <- { set.seed(1); unlist(lapply(split(to_w, top(to_w)), function(x) if (length(x) > 250) x[sample.int(length(x), 250)] else x), use.names = FALSE) }; add("O, at most 250 questions of a WikiHow label", both(pick(from_a), pick(some_of), f))
add("WikiHow to ActivityNet", both(pick(to_w), pick(from_a), f)); ind <- Q[part == "indomain", id]; zero <- Q[part == "zeroshot", id]
wx <- as.vector((prop.table(table(factor(src(zero), c("activitynet", "wikihow")))) / prop.table(table(factor(src(ind), c("activitynet", "wikihow")))))[src(ind)]); wx <- wx / mean(wx); add("official split, in-domain to zero-shot topics, sources weighted alike", both(pick(ind), pick(zero), f, wx = wx))
for (z in c("activitynet", "wikihow")) { a <- ind[src(ind) == z]; b <- zero[src(zero) == z]; if (min(length(a), length(b)) >= 300) add(paste("official split inside", z), both(pick(a), pick(b), f)) }
if ("group" %in% names(Q)) { g <- setdiff(unique(Q[!is.na(group), group]), ""); for (a in g) for (b in setdiff(g, a)) add(sprintf("inside WikiHow, %s to %s", a, b), both(pick(Q[group == a, id]), pick(Q[group == b, id]), f)) }

# the usual error bar beside K: ratio of the miss to the textbook error, and share of the models inside their 95% bar (straight line; arm S: mean over the deals)
textbook <- function(X, Y, p) { nx <- ncol(X); ny <- ncol(Y); px <- pmin(pmax(rowMeans(X), .5 / nx), 1 - .5 / nx); py <- rowMeans(Y); w <- 1 / ave(seq_along(f), f, FUN = length); b <- coef(lm(logit_of(py, ny) ~ logit_of(px, nx), weights = w))[2]; pf <- py + p$e / 100; v <- 1e4 * (pf * (1 - pf) / ny + (b * pf * (1 - pf) / (px * (1 - px)))^2 * px * (1 - px) / nx); list(e2 = p$e^2, v = v, ok = p$ok) }
bar <- function(L) { r <- function(i) sqrt(mean(sapply(L, function(t) by_maker(t$e2[i & t$ok], f[i & t$ok]))) / mean(sapply(L, function(t) by_maker(t$v[i & t$ok], f[i & t$ok])))); u <- unique(f); g <- length(u); all <- rep(TRUE, length(f)); j <- log(sapply(u, function(z) r(f != z))); h <- qt(.95, g - 1) * sqrt((g - 1) / g * sum((j - mean(j))^2))
  c(r(all), r(all) * exp(-h), r(all) * exp(h), 100 * mean(sapply(L, function(t) by_maker(as.numeric(t$e2 <= qnorm(.975)^2 * t$v)[t$ok], f[t$ok])))) }
bo <- bar(list(textbook(pick(from_a), pick(to_w), O$straight))); bs <- bar(mclapply(1:40, function(d) { h <- halves(d); textbook(pick(h$a), pick(h$b), pieces(pick(h$a), pick(h$b), f, "straight", deals = 1)) }, mc.cores = CORES))
set.seed(20261230); at <- c(100, 200, 500, 1000, 2000, size)
at_size <- function(n, draw) { m <- mclapply(1:200, function(i) { z <- draw(i, n); if (is.null(z)) return(NULL); X <- pick(z[[1]]); Y <- pick(z[[2]]); e <- off(rowSums(X), rep(n, nrow(R)), rowSums(Y), rep(n, nrow(R)), f, "straight"); k <- O$straight$ok; c(mean_of(e^2, f, k), mean_of(textbook(X, Y, list(e = e, ok = k))$v, f, k)) }, mc.cores = CORES); sqrt(rowMeans(do.call(cbind, m))) }
curve <- rbindlist(lapply(at, function(n) { a <- at_size(n, function(i, n) list(sample(from_a, n), sample(to_w, n))); b <- at_size(n, function(i, n) { x <- sample(Q$id, n); list(x, sample(setdiff(Q$id, x), n)) })
  z <- if (n <= 1500) at_size(n, function(i, n) { h <- halves(i); if (min(lengths(h)) < n) NULL else list(sample(h$a, n), sample(h$b, n)) }) else c(NA_real_, NA_real_)
  data.table(n, other_source = a[1], random = b[1], other_topics = z[1], textbook_other_source = a[2], textbook_random = b[2], textbook_other_topics = z[2]) }))
fwrite(curve[, lapply(.SD, round, 3)], file.path(out, "hellaswag_curve.csv")); rows <- rbindlist(rows, fill = TRUE); num <- names(which(sapply(rows, is.double))); rows[, (num) := lapply(.SD, round, 3), .SDcols = num]; fwrite(rows, file.path(out, "hellaswag_numbers.csv"))

say <- function(r) paste(sprintf("%s line %.2f points (%.2f to %.2f)", r$line, r$K, r$low, r$high), collapse = ", ")
means <- if (faulty) "NOT USED: the random control failed, so this test says nothing (rules, section 7)." else if (vo == "undecided") "Not settled." else if (vo == "below") "Condition 3 was not needed here: from ActivityNet to WikiHow the typical miss for one model is under 1.5 points." else switch(vs,
  below = "The forecast for one model fails from ActivityNet to WikiHow and holds inside ActivityNet, from some activities to others. WikiHow was not tested this way. This does not separate the source from what its texts are about or how long they are.",
  above = "Other questions move single models here even inside ActivityNet. What the source adds is not settled.", undecided = "The forecast fails for the other source; whether the source is the reason stays open.", "not held" = sprintf("The forecast for one model fails from ActivityNet to WikiHow; random halves do not show it. Condition 3 is not settled: WikiHow has only %.1f effective labels, so few topics alone can do this, and so can what its texts are about and how long they are.", effective(top(to_w))))
text <- c(if (mode != "real") "MADE-UP VERDICTS, only to try the program", sprintf("arm O (other source): %s; %s", vo, say(o)), sprintf("arm S (inside ActivityNet, other activities): %s; %s", if (held) vs else "not held, too few topics; beside, without a verdict", say(s)), means,
  sprintf("models %d of %d makers, %d left out near chance; not scored because outside the range of the other makers: O %d, S %d", nrow(R), uniqueN(f), sum(near_chance), o$not_scored[1], s$not_scored[1]), sprintf("effective topics in the poorer half of ActivityNet: %.1f (30 needed)", inner),
  sprintf("miss over the textbook error, arm O: %.2f (%.2f to %.2f); %.0f%% of the models inside their 95%% bar, makers counted alike", bo[1], bo[2], bo[3], bo[4]), sprintf("the same, arm S: %.2f (%.2f to %.2f); %.0f%%", bs[1], bs[2], bs[3], bs[4]),
  sprintf("random halves, %d draws: K squared %.2f (straight) and %.2f (parabola) on average; above %d, below %d, undecided %d", DRAWS, mean(control$K2_straight), mean(control$K2_parabola), sum(control$verdict == "above"), sum(control$verdict == "below"), sum(control$verdict == "undecided")))
writeLines(text, file.path(out, "hellaswag_verdict.txt")); cat(text, sep = "\n")
