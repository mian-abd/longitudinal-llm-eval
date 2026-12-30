# HellaSwag: does the forecast for one model fail when the questions come from the other source, and hold for other topics of the same sources?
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
  v <- rowMeans(sapply(seq_len(deals), function(d) { b <- factor(deal(q, q$unit), seq_len(BLOCKS)); full <- function(z) { m <- matrix(0, nrow(z), BLOCKS); m[, as.integer(colnames(z))] <- z; m }
    A <- lapply(sums(X, b[ix], wx), full); B <- lapply(sums(Y, b[-ix], rep(1, ncol(Y))), full)
    t <- sapply(seq_len(BLOCKS), function(k) off(a[[1]] - A$right[, k], a[[2]] - A$n[, k], a[[3]] - B$right[, k], a[[4]] - B$n[, k], f, line, logits)); (BLOCKS - 1) / BLOCKS * rowSums((t - rowMeans(t))^2) }))
  j <- sapply(unique(f), function(z) { i <- f != z; k <- inside(lx[i], f[i]); r <- off(a[[1]][i], a[[2]][i], a[[3]][i], a[[4]][i], f[i], line, logits); mean_of(r^2 - v[i], f[i], k) })
  list(M = mean_of(e^2, f, ok), N = mean_of(v, f, ok), j = j, e = e, v = v, ok = ok, makers = uniqueN(f[ok]), common = ncol(X), target = ncol(Y), spread = sd(100 * rowMeans(Y)[ok])) }
limits <- function(p) { G <- length(p$j); s <- sqrt((G - 1) / G * sum((p$j - mean(p$j))^2)); root <- function(z) sign(z) * sqrt(abs(z))
  data.table(models = sum(p$ok), not_scored = sum(!p$ok), makers = p$makers, common = p$common, target = p$target, miss = sqrt(p$M), noise = sqrt(p$N), K = root(p$M - p$N), low = root(p$M * exp(-qt(.95, G - 1) * s / p$M) - p$N), high = root(p$M * exp(qt(.975, G - 1) * s / p$M) - p$N), spread = p$spread) }
average <- function(L) { m <- function(k) mean(sapply(L, `[[`, k)); list(M = m("M"), N = m("N"), j = rowMeans(sapply(L, `[[`, "j")), ok = rowMeans(sapply(L, `[[`, "ok")) > .5, makers = L[[1]]$makers, common = round(m("common")), target = round(m("target")), spread = m("spread")) }
both <- function(X, Y, f, ...) rbindlist(lapply(LINES, function(l) cbind(line = l, limits(pieces(X, Y, f, l, ...)))))
judge <- function(r) if (all(r$low > LIMIT)) "above" else if (all(r$high < LIMIT)) "below" else "undecided"

# ---- data
if (mode == "try") {
  n <- 10042; act <- 180; how <- 20; Q <- data.table(id = as.character(seq_len(n)), source = rep(c("activitynet", "wikihow"), c(3243, 6799))); Q[, topic := ifelse(source == "activitynet", sample(act, .N, TRUE), act + sample(how, .N, TRUE))]; Q[, part := ifelse(topic %% 2 == 0, "indomain", "zeroshot")]
  Q[, unit := paste(source, topic, sample(ceiling(.N / 2), .N, TRUE)), topic]; Q[, words := round(pmax(3, rnorm(.N, ifelse(source == "wikihow", 25, 12), 5)))]; mk <- paste("maker", 1:46); info <- data.table(model = paste0("m", 1:360)); info[, `:=`(maker = sample(rep(mk, times = pmax(1, round(360 * prop.table(1 / seq_along(mk)))))[1:360]), kind = sample(c("base", "fine-tuned"), 360, TRUE), merged = sample(c("", "yes"), 360, TRUE, c(.9, .1)), quantised_run_listed = "")]; info[is.na(maker), maker := "maker 1"]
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

# ---- which form arm S takes: by counts alone (rules, section 2)
effective <- function(topic, w = rep(1, length(topic))) { s <- tapply(w, topic, sum); 1 / sum((s / sum(s))^2) }
ind <- Q[part == "indomain", id]; zero <- Q[part == "zeroshot", id]; src <- function(i) Q$source[match(i, Q$id)]; top <- function(i) Q$topic[match(i, Q$id)]
wx <- as.vector((prop.table(table(factor(src(zero), c("activitynet", "wikihow")))) / prop.table(table(factor(src(ind), c("activitynet", "wikihow")))))[src(ind)]); wx <- wx / mean(wx)
halves <- function(d) { set.seed(d); t <- sample(unique(top(from_a))); size <- table(top(from_a))[as.character(t)]; a <- t[cumsum(size) <= length(from_a) / 2]; list(a = from_a[top(from_a) %in% a], b = from_a[!top(from_a) %in% a]) }
topics <- c(from = effective(top(ind), wx), to = effective(top(zero))); inner <- median(sapply(1:200, function(d) { h <- halves(d); min(effective(top(h$a)), effective(top(h$b))) }))
smallest <- min(table(Q$source, Q$part)); form <- if (all(topics >= 50) && smallest >= 500) "official split" else if (inner >= 30) "ActivityNet halves" else "none"

# ---- the two arms
O <- lapply(setNames(LINES, LINES), function(l) pieces(pick(from_a), pick(to_w), f, l, deals = 100)); o <- rbindlist(lapply(LINES, function(l) cbind(line = l, limits(O[[l]]))))
S <- switch(form, "official split" = lapply(setNames(LINES, LINES), function(l) pieces(pick(ind), pick(zero), f, l, wx = wx, deals = 100)),
  "ActivityNet halves" = lapply(setNames(LINES, LINES), function(l) average(mclapply(1:200, function(d) { h <- halves(d); pieces(pick(h$a), pick(h$b), f, l, deals = 2) }, mc.cores = CORES))), none = NULL)
s <- if (!is.null(S)) rbindlist(lapply(LINES, function(l) cbind(line = l, limits(S[[l]])))); vo <- judge(o); vs <- if (is.null(s)) "not held" else judge(s)
rows <- list(); add <- function(name, r, kind = "beside") rows[[length(rows) + 1]] <<- cbind(kind = kind, row = name, r)
add("O: ActivityNet to WikiHow", o, "decides"); if (!is.null(s)) add(paste("S:", form), s, "decides")
# difference of the squares, both arms without the same maker
if (!is.null(S)) for (l in LINES) { k <- names(O[[l]]$j); g <- length(k); z <- O[[l]]$j[k] - S[[l]]$j[k]; h <- qt(.95, g - 1) * sqrt((g - 1) / g * sum((z - mean(z))^2)); D <- (O[[l]]$M - O[[l]]$N) - (S[[l]]$M - S[[l]]$N); add("K squared of O minus K squared of S", data.table(line = l, K = D, low = D - h, high = D + h)) }

# ---- the stop rule: random halves
some <- function(u, n) { t <- u[, .N, unit][sample.int(.N)]; u[unit %in% t[cumsum(N) <= n, unit], id] }; size <- min(length(from_a), length(to_w))
control <- rbindlist(mclapply(seq_len(DRAWS), function(d) { set.seed(d); a <- some(Q, size); b <- some(Q[!id %in% a], size); r <- both(pick(a), pick(b), f, deals = 2); data.table(draw = d, common = length(a), target = length(b), K2_straight = r$K[1] * abs(r$K[1]), K2_parabola = r$K[2] * abs(r$K[2]), verdict = judge(r)) }, mc.cores = CORES))
fwrite(control[, .(draw, common, target, K2_straight = round(K2_straight, 3), K2_parabola = round(K2_parabola, 3), verdict)], file.path(out, "hellaswag_control.csv")); faulty <- sum(control$verdict == "above") > DRAWS / 20 || abs(mean(control$K2_straight)) > 1 || abs(mean(control$K2_parabola)) > 1

# ---- shown beside, without a verdict (rules, section 8)
arms <- function(name, m = rep(TRUE, nrow(R)), M = R) { if (uniqueN(f[m]) < 5) return(invisible()); add(paste0("O, ", name), both(pick(from_a, M, m), pick(to_w, M, m), f[m])); if (form == "official split") add(paste0("S, ", name), both(pick(ind, M, m), pick(zero, M, m), f[m], wx = wx)) }
rare <- Q$id[colMeans(R) <= .1]; keep <- function(i) setdiff(i, rare); add(sprintf("O, without %d questions that at most a tenth of the models get right (not blind)", length(rare)), both(pick(keep(from_a)), pick(keep(to_w)), f))
arms("without division by length (acc)", M = PLAIN)
matched <- { w <- Q[, .(id, source, bin = pmin(floor(words / 3), 15))]; k <- w[, .(a = sum(source == "activitynet"), b = sum(source == "wikihow")), bin][, n := pmin(a, b)]; set.seed(1); lapply(c("activitynet", "wikihow"), function(z) unlist(lapply(seq_len(nrow(k)), function(i) { t <- w[source == z & bin == k$bin[i], id]; t[sample.int(length(t), k$n[i])] }))) }
if (length(matched[[1]]) >= 300) add("O, answers of matched length", both(pick(matched[[1]]), pick(matched[[2]]), f))
for (l in LINES) add("O, in logits times 100", cbind(line = l, limits(pieces(pick(from_a), pick(to_w), f, l, logits = TRUE))[, `:=`(miss = 100 * miss, noise = 100 * noise, K = 100 * K, low = 100 * low, high = 100 * high)]))
worst <- names(which.max(tapply((O$straight$e^2 - O$straight$v)[O$straight$ok], f[O$straight$ok], mean))); arms(paste("without the maker that misses most:", worst), f != worst); for (z in names(which(table(f) >= 5))) if (z != worst) arms(paste("without", z), f != z)
arms("base models", info$kind == "base"); arms("fine-tuned models", info$kind != "base"); arms("without merged models", info$merged != "yes"); arms("without models with a second, quantised run", info$quantised_run_listed != "yes"); if ("pool" %in% names(info)) arms("only the models used for MMLU", info$pool != "added")
add("WikiHow to ActivityNet", both(pick(to_w), pick(from_a), f)); for (z in c("activitynet", "wikihow")) { a <- ind[src(ind) == z]; b <- zero[src(zero) == z]; if (min(length(a), length(b)) >= 300) add(paste("official split inside", z), both(pick(a), pick(b), f)) }
if ("group" %in% names(Q)) { g <- setdiff(unique(Q$group), ""); for (a in g) for (b in setdiff(g, a)) add(sprintf("inside WikiHow, %s to %s", a, b), both(pick(Q[group == a, id]), pick(Q[group == b, id]), f)) }

# the usual error bar beside K: ratio of the miss to the textbook error, and models inside their 95% bar (straight line)
bar <- function(X, Y, p) { nx <- ncol(X); ny <- ncol(Y); px <- rowMeans(X); py <- rowMeans(Y); w <- 1 / ave(seq_along(f), f, FUN = length); b <- coef(lm(logit_of(py, ny) ~ logit_of(px, nx), weights = w))[2]; pf <- py + p$e / 100; v <- 1e4 * (pf * (1 - pf) / ny + (b * pf * (1 - pf) / (px * (1 - px)))^2 * px * (1 - px) / nx); ok <- p$ok; r <- function(i) sqrt(by_maker(p$e[i]^2, f[i]) / by_maker(v[i], f[i])); u <- unique(f[ok]); g <- length(u)
  j <- log(sapply(u, function(z) r(ok & f != z))); h <- qt(.95, g - 1) * sqrt((g - 1) / g * sum((j - mean(j))^2)); c(ratio = r(ok), low = r(ok) * exp(-h), high = r(ok) * exp(h), inside = sum(abs(p$e[ok]) <= qnorm(.975) * sqrt(v[ok])), of = sum(ok)) }
bo <- bar(pick(from_a), pick(to_w), O$straight); bs <- if (form == "official split") bar(pick(ind), pick(zero), S$straight)
set.seed(20261230); at <- c(100, 200, 500, 1000, 2000, size); curve <- rbindlist(lapply(at, function(n) { g <- function(A, B, same) { m <- unlist(mclapply(1:200, function(i) { a <- sample(A, n); b <- sample(if (same) setdiff(B, a) else B, n); e <- off(rowSums(pick(a)), rep(n, nrow(R)), rowSums(pick(b)), rep(n, nrow(R)), f, "straight"); mean_of(e^2, f, O$straight$ok) }, mc.cores = CORES)); sqrt(mean(m)) }; data.table(n, other_source = g(from_a, to_w, FALSE), random = g(Q$id, Q$id, TRUE), other_topics = if (n <= min(length(ind), length(zero))) g(ind, zero, FALSE) else NA) }))
fwrite(curve[, lapply(.SD, round, 3)], file.path(out, "hellaswag_curve.csv")); rows <- rbindlist(rows, fill = TRUE); num <- names(which(sapply(rows, is.double))); rows[, (num) := lapply(.SD, round, 3), .SDcols = num]; fwrite(rows, file.path(out, "hellaswag_numbers.csv"))

say <- function(r) paste(sprintf("%s line %.2f points (%.2f to %.2f)", r$line, r$K, r$low, r$high), collapse = ", ")
means <- if (faulty) "NOT USED: the random control failed, so this test says nothing (rules, section 7)." else if (vo == "undecided") "Not settled." else if (vo == "below") "Condition 3 fails here: another source did not matter for one model." else switch(vs,
  below = if (form == "official split") "The forecast for one model fails from one source to the other and holds for a broad mix of other topics of the same two sources." else "The forecast for one model fails from one source to the other and holds inside ActivityNet, from some activities to others; WikiHow was not tested this way.",
  above = "Other questions move single models here even within the same sources. What the source adds is not settled.", undecided = "The forecast fails for the other source; whether the source is the reason stays open.", "not held" = "The forecast fails from ActivityNet to WikiHow; random halves do not show it. Condition 3 is not settled.")
text <- c(if (mode != "real") "MADE-UP VERDICTS, only to try the program", sprintf("arm O (other source): %s; %s", vo, say(o)), if (is.null(s)) "arm S: not held, too few topics" else sprintf("arm S (%s): %s; %s", form, vs, say(s)), means,
  sprintf("models %d of %d makers, %d left out near chance; not scored because outside the range of the other makers: O %d", nrow(R), uniqueN(f), sum(near_chance), o$not_scored[1]), sprintf("effective topics: official split %.0f and %.0f, ActivityNet halves %.0f", topics[1], topics[2], inner),
  sprintf("miss over the textbook error, arm O: %.2f (%.2f to %.2f); %d of %d models inside their 95%% bar", bo[1], bo[2], bo[3], as.integer(bo[4]), as.integer(bo[5])), if (!is.null(bs)) sprintf("the same, arm S: %.2f (%.2f to %.2f); %d of %d", bs[1], bs[2], bs[3], as.integer(bs[4]), as.integer(bs[5])),
  sprintf("random halves, %d draws: K squared %.2f (straight) and %.2f (parabola) on average; above %d, below %d, undecided %d", DRAWS, mean(control$K2_straight), mean(control$K2_parabola), sum(control$verdict == "above"), sum(control$verdict == "below"), sum(control$verdict == "undecided")))
writeLines(text, file.path(out, "hellaswag_verdict.txt")); cat(text, sep = "\n")
