# bAbI after the opening. Exploratory: the groups were chosen after the result was seen, nothing here bears on the verdicts.
#   .venv/bin/python -I python/helm_lenient.py && Rscript R/helm_after.R        Output: results/helm_after.csv, results/helm_after_gain.csv, figures/helm_kinds.png
source("R/helm_kinds.R")
d <- read.csv("data/derived/helm/babi.csv"); own <- own_examples(); PERSON <- c(1, 11, 12, 13)     # "Where is (person)?"; examples of 12 and 13 stand in draws 1 and 2 only
never <- as.integer(rownames(own)[rowSums(own) == 0]); FLOOR <- c(7, 15, 19)                         # under 10% right
out <- NULL
for (r in c("official", "lenient")) {
  w <- wide(if (r == "official") d else read.csv("data/derived/helm/babi_lenient.csv")); one <- w; one$kind <- ifelse(w$kind %in% PERSON, "person", w$kind)
  add <- function(what, o) out <<- rbind(out, data.frame(reading = r, what = what, kinds = o$kinds, K = o$K[[1]], low = o$K[[2]], high = o$K[[3]]))
  add("all kinds", measure(w)); add("the four that ask where a person is, as one kind", measure(one)); add("without the four", measure(w, !w$kind %in% PERSON)); add("without the four and kind 4", measure(w, !w$kind %in% c(PERSON, 4)))
  add("never an example of their own", measure(w, w$kind %in% never)); add("of these, without 11", measure(w, w$kind %in% setdiff(never, 11)))
  add("of these, without 1 and 11", measure(w, w$kind %in% setdiff(never, c(1, 11)))); add("of these, without 1, 11 and the three near zero", measure(w, w$kind %in% setdiff(never, c(1, 11, FLOOR))))
}
out[4:6] <- round(out[4:6], 2); print(out, row.names = FALSE); write.csv(out, "results/helm_after.csv", row.names = FALSE)

w <- wide(d); o <- measure(w); M <- o$means; p <- rownames(M) %in% PERSON
cat("\nshare of the squares, the four:", round(sum(o$share[p]), 2), "| with kind 4:", round(sum(o$share[p | rownames(M) == "4"]), 2), "\n")
for (t in pairs_of(3)) cat("draws", name_of(t), ": the four", round(mean(M[p, t[2]] - M[p, t[1]]), 1), "| other 16", round(mean(M[!p, t[2]] - M[!p, t[1]]), 1), "| all", round(mean(M[, t[2]] - M[, t[1]]), 1), "\n")
r <- sweep(M, 2, colMeans(M)); h <- own[rownames(M), ] > 0; k <- which(rowSums(h) > 0 & rowSums(!h) > 0)
gain <- data.frame(kind = rownames(M)[k], gain = round(sapply(k, function(i) mean(r[i, h[i, ]]) - mean(r[i, !h[i, ]])), 1)); print(gain, row.names = FALSE); write.csv(gain, "results/helm_after_gain.csv", row.names = FALSE)
A <- 100 * tapply(d$right, list(d$model, d$kind, d$draw), mean); D <- A[, , 3] - (A[, , 1] + A[, , 2]) / 2; q <- colnames(D) %in% PERSON; x <- rowMeans(D[, q]) - rowMeans(D[, !q])
cat("\nthe four less the other 16, draw 3 less the mean of 1 and 2: falls in", sum(x < 0), "of", length(x), "models, in", sum(tapply(x, maker_of(names(x)), mean) < 0), "of 11 makers; average", round(mean(x), 1), "\n")

l <- readLines("R/figures_v3.R"); eval(parse(text = l[seq_len(grep("^save <- function", l))]))
TASKS <- strsplit("one fact|two facts|three facts|two-way relations|three-way relations|yes or no|counting|lists|negation|not certain|he and she|and|they|before and after|deduction|induction|position|size|path|reasons", "|", fixed = TRUE)[[1]]
g <- data.table(kind = as.integer(rownames(M)), change = M[, 3] - M[, 1]); g[, `:=`(name = factor(TASKS[kind], TASKS[kind][order(change)]), who = ifelse(kind %in% PERSON, "Asks where a person is: such examples in sets 1 and 2, none in set 3", "Other kinds"))]
a <- mean(g$change)
f <- ggplot(g, aes(change, name, colour = who)) + geom_vline(xintercept = 0, colour = "#bbbbbb", linewidth = .4) + geom_vline(xintercept = a, colour = ink, linetype = 2, linewidth = .4) + geom_segment(aes(x = 0, xend = change, yend = name), linewidth = .9) + geom_point(size = 3) +
  geom_text(aes(x = ifelse(change < 0 & change > -5, 0, change), label = sub("-", "\u2212", sprintf("%+.1f", change)), hjust = ifelse(change < -5, 1.35, -.35)), colour = ink, size = 3, show.legend = FALSE) + annotate("text", x = a - .4, y = 19.4, label = "average of all kinds, \u22123.5", hjust = 1, size = 3, colour = ink) +
  scale_colour_manual(values = setNames(c(blue, "#8a8a8a"), sort(unique(g$who)))) + scale_x_continuous(limits = c(-27, 15), breaks = seq(-20, 10, 10), labels = function(v) sub("-", "\u2212", v)) + guides(colour = guide_legend(ncol = 1)) +
  labs(title = "Other examples in the prompt: four kinds of question fell, most stood still", subtitle = "Change in points from the first to the third set of five examples, average of 38 models, 2020 to 2023", x = "Points", y = NULL, caption = "bAbI in HELM Classic, 1,000 questions, the same in all sets. The four kinds were grouped after the result was seen.")
save(f + base + theme(panel.grid.major.y = element_blank()), "helm_kinds.png", 8.2, 6.6)
