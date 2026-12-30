# MMBench 1.0 to 1.1: how far is one model from where its result on the common questions puts it, on the questions that came in?
#   Rscript R/mmbench.R dry     made-up verdicts, to try the program
#   Rscript R/mmbench.R real    after python/mmbench_store.py real, once
# Rules: notes/rules_mmbench.md. Writes results/mmbench_{numbers,groups,control}.csv and results/mmbench_verdict.txt (dry: into data/derived/mmbench/dry).
source("R/single_model_miss.R"); library(parallel); DRAWS <- 200; CORES <- 12
mode <- commandArgs(TRUE); if (length(mode) != 1 || !mode %in% c("dry", "real")) stop("dry or real")
out <- if (mode == "real") "results" else "data/derived/mmbench/dry"; dir.create(out, FALSE, TRUE)
if (mode == "real" && file.exists("results/mmbench_numbers.csv")) stop("already opened")
if (mode == "real") { l <- grep("^\\| `[^`]+` \\| `[0-9a-f]{64}` \\|", readLines("notes/rules_mmbench.md"), value = TRUE); want <- sub("^\\| `[^`]+` \\| `([0-9a-f]{64})`.*$", "\\1", l); name <- sub("^\\| `([^`]+)`.*$", "\\1", l)
  if (!length(l) || any(sub(" .*$", "", system2("shasum", c("-a", "256", shQuote(name)), stdout = TRUE)) != want)) stop("not frozen, or changed since the freeze") }

Q <- fread("results/mmbench_questions.csv")
info <- merge(fread("results/mmbench_models.csv", na.strings = NULL), fread("results/mmbench_replies.csv"), by = "model")
store <- lapply(c(EN = "EN", CN = "CN"), function(l) fread(sprintf("data/derived/mmbench/%s_%s.csv.gz", mode, l)))

# models x questions, once per language, column and version
wide <- function(lang, column) lapply(c(old = "old", new = "new"), function(v) {
  d <- dcast(store[[lang]][version == v], model ~ id, value.var = column); m <- as.matrix(d[, -1]); rownames(m) <- d$model; m })
M <- list(EN = wide("EN", "right"), CN = wide("CN", "right")); LOST <- wide("EN", "lost")

# ---- models: blind rules (section 3), then near-chance models by the identical questions
usable <- function(lang = "EN", lost = .02) {
  d <- info[language == lang & equal >= .9 & pmax(lost_identical, lost_added, lost_removed) <= lost]
  d[!same_as %in% model] }
ident <- Q[part == "identical", as.character(id)]
strong_enough <- function(d, X) d[rowMeans(X[d$model, ident], na.rm = TRUE) >= .20]

pick <- function(m, models, ids) m[models, as.character(ids), drop = FALSE]
ids <- function(p, keep = TRUE) { q <- Q[part == p]; q$id[rep_len(eval(substitute(keep), q, parent.frame()), nrow(q))] }

# ---- groups of models against each other: line from one, signed miss of the other. No verdict.
signed <- function(X, Y, f, from) {
  one <- function(x, nx, y, ny, f, from) { lx <- logit_of(x / nx, nx); ly <- logit_of(y / ny, ny); w <- 1 / ave(seq_along(f), paste(f, from), FUN = length)
    k <- coef(lm(ly ~ lx, weights = w, subset = from)); d <- 100 * (plogis(k[1] + k[2] * lx) - y / ny); sum((w * d)[!from]) / sum(w[!from]) }
  q <- Q[match(c(colnames(X), colnames(Y)), id)]; b <- factor(deal(q), seq_len(BLOCKS)); A <- sums(X, b[seq_len(ncol(X))], rep(1, ncol(X))); B <- sums(Y, b[-seq_len(ncol(X))], rep(1, ncol(Y)))
  t <- lapply(list(A$right, A$n, B$right, B$n), rowSums); all <- one(t[[1]], t[[2]], t[[3]], t[[4]], f, from); jk <- function(z) (length(z) - 1) / length(z) * sum((z - mean(z))^2)
  mk <- unique(f); j <- sapply(mk, function(z) { i <- f != z; if (!any(from[i]) || all(from[i])) return(NA); one(t[[1]][i], t[[2]][i], t[[3]][i], t[[4]][i], f[i], from[i]) })
  qn <- sapply(seq_len(BLOCKS), function(k) one(t[[1]] - A$right[, k], t[[2]] - A$n[, k], t[[3]] - B$right[, k], t[[4]] - B$n[, k], f, from))
  g <- min(length(unique(f[from])), length(unique(f[!from]))); h <- qt(.95, g - 1) * sqrt(jk(j[!is.na(j)]) + jk(qn)); data.table(mean_miss = all, low = all - h, high = all + h, models = sum(!from), makers = length(unique(f[!from])), common = ncol(X), target = ncol(Y)) }

set.seed(20261230)
X <- M$EN$new; O <- M$EN$old; d <- strong_enough(usable(), X); f <- d$maker; near_chance <- nrow(usable()) - nrow(d)
A <- pick(X, d$model, ids("identical")); B <- pick(X, d$model, ids("added"))
main <- K_of(A, B, f, deals = 100); v <- verdict(main$row)
rows <- list(); add <- function(name, r, kind = "beside") rows[[length(rows) + 1]] <<- cbind(data.table(kind = kind, row = name), if (is.list(r) && !is.data.table(r)) r$row else r)
add("the test: added questions", main, "decides")

# guards: they choose the sentence when the verdict is "above"
worst <- names(which.max(tapply(main$e^2 - main$v, f, mean))); i <- f != worst; add(paste("without the maker that misses most:", worst), K_of(A[i, ], B[i, ], f[i]), "guard")
groups <- unique(Q$group)
for (g in groups) add(paste("without", g), K_of(pick(A, d$model, ids("identical", group != g)), pick(B, d$model, ids("added", group != g)), f), "guard")
weights_to <- function(target, by) { a <- Q[part == "identical"]; ka <- do.call(paste, a[, ..by]); t <- Q[id %in% target]; kt <- do.call(paste, t[, ..by]); w <- as.vector(table(factor(kt, unique(ka)))[ka] / table(ka)[ka]); w / mean(w) }
add("common questions weighted to the categories of the added", K_of(A, B, f, wx = weights_to(ids("added"), "category")), "guard")
low <- sapply(rows, `[[`, "low")[-1]; what <- c(paste("without", c(worst, groups)), "with the common questions weighted to the categories of the added ones"); falls <- what[low <= LIMIT]

# the control. "random": as many identical questions as were added, dealt out by unit without regard to category; it checks the method.
# "mix": the same with the categories of the added ones, as far as there are enough; it shows what the mix of categories does by itself.
need <- Q[part == "added", .N, category]; pool <- Q[part == "identical"]
some <- function(u, n) { size <- u[, .N, unit][sample.int(.N)]; u[unit %in% size[cumsum(N) <= n | seq_len(.N) == 1, unit], id] }
dealt <- list(random = function() some(pool, sum(need$N)), mix = function() unlist(lapply(seq_len(nrow(need)), function(k) { u <- pool[category == need$category[k]]; some(u, min(need$N[k], nrow(u) %/% 2)) })))
control <- rbindlist(lapply(names(dealt), function(h) rbindlist(mclapply(seq_len(DRAWS), function(s) { set.seed(s); t <- dealt[[h]]()
  r <- K_of(pick(X, d$model, setdiff(pool$id, t)), pick(X, d$model, t), f, deals = 2); data.table(how = h, draw = s, target = length(t), K2 = r$K2, verdict = verdict(r$row)) }, mc.cores = CORES))))
fwrite(control[, .(how, draw, target, K2 = round(K2, 3), verdict)], file.path(out, "mmbench_control.csv"))
random <- control[how == "random"]; faulty <- sum(random$verdict == "above") > DRAWS / 20 || abs(mean(random$K2)) > 1

# the removed questions, from the replies to the old version
no5 <- d$chose == 0; Ao <- pick(O, d$model, ids("identical")); R <- pick(O, d$model, ids("removed"))
add("removed questions, old version", K_of(Ao[no5, ], R[no5, ], f[no5]))
add("removed, without the school questions", K_of(pick(Ao, d$model[no5], ids("identical", school == 0)), pick(R, d$model[no5], ids("removed", school == 0)), f[no5]))
# whole scores, as a reader of the table sees them
whole <- function(m) m[d$model, , drop = FALSE]
add("whole old score to whole new score, line", K_of(whole(O), whole(X), f)); add("whole old score to whole new score, no link", K_of(whole(O), whole(X), f, link = "none"))
add("identical to added, no link", K_of(A, B, f, link = "none"))
# kinds of question
add("identical weighted to category and copies", K_of(A, B, f, wx = weights_to(ids("added"), c("category", "copies"))))
for (g in sort(unique(Q$category))) add(paste("without category", g), K_of(pick(A, d$model, ids("identical", category != g)), pick(B, d$model, ids("added", category != g)), f))
# form of the reply and choice of models
Z <- X; Z[LOST$new[rownames(X), colnames(X)] == 1] <- NA; add("lost questions left out", K_of(pick(Z, d$model, ids("identical")), pick(Z, d$model, ids("added")), f))
with <- function(name, d, X) { d <- strong_enough(d, X); add(name, K_of(pick(X, d$model, ids("identical")), pick(X, d$model, ids("added")), d$maker)) }
with("at most 1% lost", usable(lost = .01), X); with("at most 5% lost", usable(lost = .05), X); with("at most 10% lost", usable(lost = .10), X)
with("only models that answer with a letter", usable()[pmin(bare_identical, bare_added) >= .99], X)
with("only models with all replies equal", usable()[equal == 1], X); with("only models with some replies changed", usable()[equal < 1], X)
with("one reply per question, unrotated", usable(), wide("EN", "first")$new); with("letters read by the maintainers' rule", usable(), wide("EN", "official")$new)
u <- usable(); add("near-chance models kept", K_of(pick(X, u$model, ids("identical")), pick(X, u$model, ids("added")), u$maker))
for (s in c("dev", "test")) add(paste("only the split", s), K_of(pick(A, d$model, ids("identical", split == s)), pick(B, d$model, ids("added", split == s)), f))
add("blocks of the same wording", K_of(A, B, f, unit = "wording")); add("categories as blocks", K_of(A, B, f, unit = "category", as_blocks = TRUE, deals = 1))
for (z in names(which(table(f) >= 2))) add(paste("without maker", z), K_of(A[f != z, ], B[f != z, ], f[f != z]))
with("Chinese version", usable("CN"), M$CN$new)
# groups of models, without verdict
right <- rowMeans(A); half <- tapply(rowMeans(Ao), f, mean); add("stronger half of the makers, line from the weaker", signed(A, B, f, half[f] <= median(half)), "signed")
old <- d$released != "" & d$released <= "2024-04"; new <- d$released >= "2024-06"; i <- old | new; add("models up to April 2024, line from those after May", signed(A[i, ], B[i, ], f[i], new[i]), "signed")
top <- order(-right)[1:10]; add("ten strongest models, own maker not in the line", data.table(models = 10, makers = uniqueN(f[top]), common = ncol(A), target = ncol(B), miss = sqrt(mean(main$e[top]^2)), noise = sqrt(mean(main$v[top])), mean_miss = mean(main$e[top])), "signed")
rows <- rbindlist(rows, fill = TRUE); num <- names(which(sapply(rows, is.double))); rows[, (num) := lapply(.SD, round, 3), .SDcols = num]; fwrite(rows, file.path(out, "mmbench_numbers.csv"))

# by category and group: how the added questions of one kind lie against the line of all identical ones
one <- function(name, t) if (length(t) >= 2) { r <- K_of(A, pick(X, d$model, t), f, deals = 5)$row; data.table(kind = name, r) }
kinds <- rbind(rbindlist(lapply(groups, function(g) one(g, ids("added", group == g)))), rbindlist(lapply(sort(unique(Q$category)), function(g) one(g, ids("added", category == g)))))
num <- names(which(sapply(kinds, is.double))); kinds[, (num) := lapply(.SD, round, 3), .SDcols = num]; fwrite(kinds, file.path(out, "mmbench_groups.csv"))
ends <- sapply(c("identical", "added", "removed"), function(p) { m <- if (p == "removed") R else pick(X, d$model, ids(p)); s <- colMeans(m); sprintf("%s: %d questions, no model right %d, every model right %d, average share right %.1f", p, length(s), sum(s == 0), sum(s == 1), 100 * by_maker(rowMeans(m), f)) })

part <- length(ids("added")) / nrow(Q[part != "removed"]); r <- main$row
say <- c(below = sprintf("On the questions that came in with version 1.1, a model typically lies less than %g points above or below the place where its result on the common questions puts it: %s.", LIMIT, if (r$K > 0) sprintf("%.2f points (limits %.2f to %.2f)", r$K, max(r$low, 0), r$high) else sprintf("the miss is not above the noise of the questions (upper limit %.2f)", max(r$high, 0))),
         above = sprintf("On the questions that came in with version 1.1, a model typically lies %.2f points (limits %.2f to %.2f) above or below the place where its result on the common questions puts it. %s", r$K, r$low, r$high, if (length(falls)) paste0(toupper(substr(falls[1], 1, 1)), substring(paste(falls, collapse = ", or "), 2), " the lower limit is 2 points or less.") else "This also holds without the maker that misses most, without any of the six groups of categories, and with the common questions weighted to the categories of the added ones."),
         undecided = sprintf("The test did not decide: %.2f points (limits %.2f to %.2f), limit %g.", max(r$K, 0), max(r$low, 0), r$high, LIMIT))[[v]]
text <- c(if (mode == "dry") "MADE-UP VERDICTS, only to try the program", paste("verdict:", v), if (faulty) "NOT USED: the random control failed, so this test says nothing (rules, section 6.1)", say, sprintf("In the whole score, of which the added questions are %.0f%%, that is %.2f points.", 100 * part, part * r$K),
  sprintf("models %d of %d makers, %d left out near chance; typical miss before the noise of the questions is taken off %.2f, noise %.2f; spread of the models on the added questions %.1f", r$models, r$makers, near_chance, r$miss, r$noise, r$spread),
  sapply(names(dealt), function(h) { z <- control[how == h]; sprintf("control %s, %d draws of %d to %d identical questions as the target: K2 mean %.2f, 95%% of draws up to %.2f, largest %.2f; the test's K2 %.2f; draws at or above it %d; verdicts below/above/undecided %d/%d/%d", h, DRAWS, min(z$target), max(z$target), mean(z$K2), quantile(z$K2, .95), max(z$K2), main$K2, sum(z$K2 >= main$K2), sum(z$verdict == "below"), sum(z$verdict == "above"), sum(z$verdict == "undecided")) }), ends)
writeLines(text, file.path(out, "mmbench_verdict.txt")); cat(text, sep = "\n")
