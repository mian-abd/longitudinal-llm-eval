# Figure on the pilot of our own runs: which replies hit the token limit, and what became of them.  Rscript R/figure_pilot.R
l <- readLines("R/figures_v3.R"); eval(parse(text = l[seq_len(grep("^save <- function", l))]))
d <- fread("results/own_pilot_cut.csv"); w <- c(ended_by_16384 = "Asked again: ended within 16,384 tokens", rest = "Did not, or could not be asked again")
d[, rest := cut_off - ended_by_16384][, row := paste0(c(bird = "BIRD", agieval = "AGIEval sciences")[benchmark], ", ", c(A = "old prompt", B = "new prompt")[prompt])]
m <- melt(d, id.vars = c("row", "cut_off", "replies"), measure.vars = names(w), variable.name = "what", value.name = "n"); m[, `:=`(what = factor(w[as.character(what)], rev(w)), row = factor(row, rev(d$row)))]
p <- ggplot(m, aes(n, row, fill = what)) + geom_col(width = .55, colour = "white", linewidth = .6) + geom_text(data = unique(m[, .(row, cut_off, replies)]), aes(cut_off, row, label = sprintf("%d of %d", cut_off, replies)), inherit.aes = FALSE, hjust = -.15, colour = ink, size = 3.2) +
  scale_fill_manual(values = setNames(c(blue, soft), w)) + scale_x_continuous(limits = c(0, 40), expand = c(0, .2)) + guides(fill = guide_legend(ncol = 1, reverse = TRUE)) +
  labs(title = "A limit of 8,192 tokens cut off 77 of 1,600 pilot replies", subtitle = "The two prompts were given different questions, so the rows do not compare the prompts", x = "Replies cut off", y = NULL)
save(p + base, "v6_pilot.png", 8.2, 3.9)
