# HellaSwag, looked at after the opening (exploratory): who misses, base against fine-tuned models, order of close pairs, short against long questions, one maker left out at a time.
#   Rscript R/hellaswag_after.R      Output: results/hellaswag_after.csv
suppressMessages(library(parallel)); source("R/single_model_miss.R"); DEALS <- 20; LINES <- c("straight", "parabola")
x <- readLines("R/hellaswag.R"); eval(parse(text = x[grep("^inside <- function", x):(grep("^judge <- function", x) - 1)]))
Q <- fread("results/hellaswag_questions.csv"); Q[, `:=`(id = as.character(id), category = paste(source, part))]; info <- fread("results/hellaswag_models.csv", na.strings = NULL); d <- fread("data/derived/hellaswag/real.csv.gz")
z <- dcast(d, model ~ id, value.var = "right"); R <- as.matrix(z[, -1]); rownames(R) <- z$model; R <- R[, Q$id]; info <- info[match(rownames(R), model)]
A <- Q[source == "activitynet", id]; W <- Q[source == "wikihow", id]; keep <- rowMeans(R[, A]) >= .35; R <- R[keep, ]; info <- info[keep]; f <- info$maker; out <- list(); add <- function(what, value, note = "") { out[[length(out) + 1]] <<- data.table(what, value = round(value, 3), note); cat(sprintf("%-75s %8.3f  %s\n", what, value, note)) }
set.seed(1); p <- pieces(R[, A], R[, W], f, "straight"); add("K", limits(p)$K)

# who misses: forecast minus result, so a positive number is a model that does worse on WikiHow than foretold
info[, miss := p$e]; info[, ok := p$ok]; s <- info[ok == TRUE][order(-abs(miss))]; for (i in 1:10) add(paste("largest misses", i, s$model[i]), s$miss[i], paste(s$maker[i], s$kind[i], sep = ", "))
i <- !rownames(R) %in% s$model[1:10]; add("K without the ten largest misses", limits(pieces(R[i, A], R[i, W], f[i], "straight"))$K)
g <- info[ok == TRUE, .(m = mean(miss), n = .N), .(maker, kind)]; g <- dcast(g, maker ~ kind, value.var = "m"); names(g) <- make.names(names(g)); g <- g[!is.na(base) & !is.na(fine.tuned)][, diff := fine.tuned - base]
add("makers with both base and fine-tuned models", nrow(g)); add("of these: fine-tuned models lie lower on WikiHow, against the forecast, than base", sum(g$diff > 0)); add("mean difference, points, makers alike", mean(g$diff)); add("its standard error over makers", sd(g$diff) / sqrt(nrow(g)))
e2 <- p$e - ave(p$e * p$ok, info$kind, FUN = function(v) mean(v)); add("K after taking out one shift for base and one for fine-tuned models", { m <- by_maker((e2^2)[p$ok], f[p$ok]) - p$N; sign(m) * sqrt(abs(m)) })

# close pairs of models of different makers: does the order hold?
flips <- function(a, b) { x <- 100 * rowMeans(R[, a]); y <- 100 * rowMeans(R[, b]); k <- which(upper.tri(diag(nrow(R))), arr.ind = TRUE); k <- k[f[k[, 1]] != f[k[, 2]], ]; dx <- x[k[, 1]] - x[k[, 2]]; dy <- y[k[, 1]] - y[k[, 2]]
  w <- 1 / (table(f)[f[k[, 1]]] * table(f)[f[k[, 2]]]); sapply(list(c(1, 2), c(2, 3), c(3, 5)), function(r) { i <- abs(dx) >= r[1] & abs(dx) < r[2]; c(n = sum(i), share = 100 * mean(dx[i] * dy[i] < 0), alike = 100 * sum((dx * dy < 0)[i] * w[i]) / sum(w[i])) }) }
r <- flips(A, W); set.seed(2); h <- mclapply(1:40, function(i) { a <- sample(Q$id, length(A)); flips(a, setdiff(Q$id, a)) }, mc.cores = 12); h <- Reduce(`+`, h) / 40
for (j in 1:3) { b <- c("1 to 2", "2 to 3", "3 to 5")[j]; add(paste("pairs", b, "points apart on ActivityNet that change order on WikiHow, %"), r["share", j], paste(r["n", j], "pairs")); add(paste("  pairs of makers alike, %"), r["alike", j]); add(paste("  random parts of the same sizes, %"), h["share", j]); add("  random parts, pairs of makers alike, %", h["alike", j]) }

# short against long questions inside one source
for (z in c("activitynet", "wikihow")) { q <- Q[source == z]; m <- median(q$words); a <- q[words <= m, id]; b <- q[words > m, id]; add(paste("inside", z, "short to long, K"), limits(pieces(R[, a], R[, b], f, "straight"))$K, sprintf("%d to %d questions, %.0f and %.0f words", length(a), length(b), q[words <= m, mean(words)], q[words > m, mean(words)])); add(paste("inside", z, "long to short, K"), limits(pieces(R[, b], R[, a], f, "straight"))$K) }
k <- Q[, .(source, bin = pmin(floor(words / 3), 15))][, .(a = sum(source == "activitynet"), b = sum(source == "wikihow")), bin][, sum(pmin(a, b))]; add("questions of matched length on each side (300 needed for the planned row)", k)
# leave out one maker at a time: does the lower limit stay over 1.5?
for (l in LINES) { low <- unlist(mclapply(unique(f), function(m) { i <- f != m; set.seed(3); limits(pieces(R[i, A], R[i, W], f[i], l))$low }, mc.cores = 12)); w <- unique(f)[low < 1.5]; add(sprintf("makers without any one of which the lower limit is under 1.5, %s line", l), length(w), paste(w, collapse = ", ")); add(sprintf("  lowest of these limits, %s line", l), min(low)) }
fwrite(rbindlist(out), "results/hellaswag_after.csv")
