# Does the miss for one model go on falling when more questions are asked? Exploratory, on revisions that were opened before.
# For n questions of each kind, drawn without replacement: typical distance between a model's real result and where the line of all other makers puts it.
#   later:   from n old questions to n later ones      control: from n old questions to n other old ones, never the same question      textbook: what the usual formula expects
#   Rscript R/floor.R       2 minutes. Writes results/floor.csv, figures/floor.png
source("R/revision_measures.R"); source("R/single_model_miss.R"); suppressPackageStartupMessages(library(parallel)); RNGkind("L'Ecuyer-CMRG"); set.seed(20261230)
SIZES <- c(50, 100, 200, 350, 500, 700, 1000, 1500, 2000, 3000, 5000); DRAWS <- 200
at <- function(X, Y, f, n, same = FALSE, pair = NULL) { v <- unlist(mclapply(seq_len(DRAWS), function(i) { if (same) { z <- sample(ncol(X), 2 * n); a <- z[1:n]; b <- z[-(1:n)]; Y <- X } else { a <- sample(ncol(X), n); b <- sample(ncol(Y), n) }
    by_maker(misses(rowSums(X[, a]), n, rowSums(Y[, b]), n, f)^2, f) }, mc.cores = 12)); c(sqrt(mean(v)), sqrt(quantile(v, c(.05, .95)))) }
expected <- function(X, Y, f, n) { nx <- ncol(X); ny <- ncol(Y); px <- rowMeans(X); py <- rowMeans(Y); w <- 1 / ave(seq_along(f), f, FUN = length); lx <- logit_of(px, nx); ly <- logit_of(py, ny); b <- coef(lm(ly ~ lx, weights = w))[2]      # as in R/error_bars.R: the error of the old score counts with the slope of the line
  pf <- py + misses(rowSums(X), nx, rowSums(Y), ny, f) / 100; 100 * sqrt(by_maker(pf * (1 - pf) + (b * pf * (1 - pf) / pmax(px * (1 - px), .25 / nx))^2 * px * (1 - px), f) / n) }
curve <- function(name, X, Y, f) {
  top <- min(ncol(X), ncol(Y)); s <- unique(c(SIZES[SIZES < .95 * top], top))
  a <- rbindlist(lapply(s, function(n) { r <- at(X, Y, f, n); data.table(what = "later", n, miss = r[1], low = r[2], high = r[3]) })); b <- rbindlist(lapply(s[2 * s <= ncol(X)], function(n) { r <- at(X, X, f, n, same = TRUE); data.table(what = "control", n, miss = r[1], low = r[2], high = r[3]) }))
  data.table(set = name, models = length(f), makers = uniqueN(f), rbind(a, b, data.table(what = "textbook", n = s, miss = expected(X, Y, f, s)), fill = TRUE)) }
src <- fread("data/derived/mmlu_pro_sources.csv"); out <- list()
for (s in c("open134", "chat142c")) { S <- load_set(s); f <- as.character(S$models$family); old <- startsWith(src$src[match(S$qn$id, src$id)], "ori_mmlu")
  out[[s]] <- curve(c(open134 = "MMLU-Pro, 134 open models: questions of new sources", chat142c = "MMLU-Pro, 140 chat models: questions of new sources")[[s]], S$new[, old], S$new[, !old], f)
  out[[paste(s, "w")]] <- curve(c(open134 = "MMLU to MMLU-Pro, 134 open models: prompt changed too", chat142c = "MMLU to MMLU-Pro, 140 chat models: prompt changed too")[[s]], S$old, S$new, f) }
S <- load_set("cifar_v4"); out$cifar <- curve("CIFAR-10 to 10.1, 30 image models: made like the old", S$old, S$new, as.character(S$models$family))
Q <- fread("results/mmbench_questions.csv"); info <- merge(fread("results/mmbench_models.csv", na.strings = NULL), fread("results/mmbench_replies.csv"), by = "model"); D <- fread("data/derived/mmbench/real_EN.csv.gz")[version == "new"]
d <- dcast(D, model ~ id, value.var = "right"); X <- as.matrix(d[, -1]); rownames(X) <- d$model; m <- info[language == "EN" & equal >= .9 & pmax(lost_identical, lost_added, lost_removed) <= .02]; m <- m[!same_as %in% model]; id <- function(p) as.character(Q[part == p, id]); m <- m[rowMeans(X[model, id("identical")]) >= .2]
out$mmbench <- curve("MMBench 1.0 to 1.1, 134 models: added questions", X[m$model, id("identical")], X[m$model, id("added")], m$maker)
R <- rbindlist(out); num <- c("miss", "low", "high"); R[, (num) := lapply(.SD, round, 3), .SDcols = num]; fwrite(R, "results/floor.csv"); print(dcast(R, set + what ~ n, value.var = "miss"), digits = 2)

# ---- chart
x <- readLines("R/figures_v3.R"); eval(parse(text = x[2:grep("^save <- function", x)]))
R[, `:=`(title = sub(": ", ":\n", set), what = factor(what, c("later", "textbook", "control"), c("Questions that came in later", "What the textbook formula expects", "Other questions of the old version")))]
ord <- c("MMLU-Pro, 134", "MMLU to MMLU-Pro, 134", "MMBench", "MMLU-Pro, 140", "MMLU to MMLU-Pro, 140", "CIFAR"); R[, title := factor(title, unique(title)[sapply(ord, function(o) which(startsWith(unique(title), o)))])]
p <- ggplot(R, aes(n, miss, colour = what, linetype = what)) + geom_line(linewidth = 1) + geom_point(data = R[what != "What the textbook formula expects"], size = 1.8, show.legend = FALSE) + facet_wrap(~ title, ncol = 3) +
  scale_x_log10(breaks = c(50, 200, 1000, 5000), labels = c("50", "200", "1,000", "5,000")) + scale_y_continuous(limits = c(0, NA), breaks = seq(0, 8, 2)) + scale_colour_manual(values = c(orange, soft, blue)) + scale_linetype_manual(values = c("solid", "22", "solid")) +
  labs(title = "When questions come from another source, asking more of the same kind stops helping", subtitle = "Typical distance of one model, in points, from where its result on n old questions puts it on n others", x = "Number of questions, n (each side)", y = NULL, colour = NULL, linetype = NULL,
    caption = "Average of 200 draws. The line that foretells comes from the models of all other makers. Exploratory: all sets had been opened before.") + base + theme(legend.position = "top", panel.spacing = unit(18, "pt"), strip.text = element_text(hjust = 0), legend.key.width = unit(26, "pt"))
save(p, "floor.png", 10, 6.4)
