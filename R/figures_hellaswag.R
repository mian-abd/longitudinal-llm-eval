# HellaSwag: the deciding miss beside the others, and the miss against the number of questions. Reads results/hellaswag_{numbers,control,curve}.csv.
#   Rscript R/figures_hellaswag.R      Output: figures/hellaswag_pools.png, figures/hellaswag_curve.png
x <- readLines("R/figures_v3.R"); eval(parse(text = x[2:grep("^save <- function", x)]))
d <- fread("results/hellaswag_numbers.csv")[line == "straight"]; control <- fread("results/hellaswag_control.csv")

ROWS <- c("O: ActivityNet to WikiHow" = "ActivityNet to WikiHow\n(the test)", "WikiHow to ActivityNet" = "WikiHow to ActivityNet", "inside WikiHow, things to people" = "Inside WikiHow:\nthings to people", "inside WikiHow, people to things" = "Inside WikiHow:\npeople to things",
  "official split inside wikihow" = "Inside WikiHow:\nthe benchmark's two groups of topics", "S: inside ActivityNet, some activities to others" = "Inside ActivityNet:\nsome activities to others")
k <- d[row %in% names(ROWS), .(row, K, low, high)]; stopifnot(nrow(k) == length(ROWS))
z <- sqrt(pmax(control$K2_straight, 0)); k <- rbind(k, data.table(row = "random", K = sqrt(max(mean(control$K2_straight), 0)), low = 0, high = sqrt(quantile(control$K2_straight, .95))))
ROWS <- c(ROWS, random = "Random halves of all questions\n(200 draws)"); k[, `:=`(name = factor(ROWS[row], rev(ROWS)), test = row == "O: ActivityNet to WikiHow", low = pmax(low, 0), high = pmax(high, 0), K = pmax(K, 0))]
f <- ggplot(k, aes(K, name, colour = test)) + geom_vline(xintercept = 1.5, colour = ink, linewidth = .5, linetype = "22") + geom_linerange(aes(xmin = low, xmax = high), linewidth = .9, alpha = .45) + geom_point(size = 3.2) + geom_text(aes(label = sprintf("%.1f", K)), vjust = -1, size = 3.3, colour = ink) +
  annotate("text", x = 1.53, y = .55, label = "limit of the test", hjust = 0, size = 3.1, colour = soft) + scale_colour_manual(values = c(`FALSE` = blue, `TRUE` = orange), guide = "none") + scale_x_continuous(limits = c(0, 2.6), breaks = seq(0, 2.5, .5)) +
  labs(title = "HellaSwag: from ActivityNet to WikiHow, single models miss their forecast by 1.9 points", subtitle = "Typical miss of one model beyond the noise of the questions, in points (355 models of 44 makers)", x = NULL, y = NULL,
    caption = "Orange: the frozen test, the only row with a verdict (above the limit). Blue: exploratory, shown beside. Lines: limits over makers (lower 95%, upper 97.5%);\nfor random halves the 95% point of the draws. The forecast is a line through the models of all other makers, so what moves all models alike is taken out first.") + base + theme(panel.grid.major.y = element_blank())
save(f, "hellaswag_pools.png", 10, 5.2)

cv <- fread("results/hellaswag_curve.csv"); m <- melt(cv, "n", c("other_source", "random", "other_topics"))[!is.na(value)]; NAMES <- c(other_source = "WikiHow, from ActivityNet", other_topics = "other activities, from ActivityNet", random = "random halves"); m[, name := NAMES[as.character(variable)]]
ends <- m[, .SD[which.max(n)], variable]
f <- ggplot(m, aes(n, value, colour = variable)) + geom_line(linewidth = .9) + geom_point(size = 2.2) + geom_text(data = ends[variable != "other_topics"], aes(label = name), hjust = 0, nudge_x = .03, size = 3.4, colour = ink) + geom_text(data = ends[variable == "other_topics"], aes(label = name), hjust = 0, vjust = -.9, nudge_x = -.02, size = 3.4, colour = ink) +
  scale_colour_manual(values = c(other_source = orange, random = blue, other_topics = aqua), guide = "none") + scale_x_log10(breaks = cv$n, limits = c(100, 9000)) + scale_y_continuous(limits = c(0, NA)) +
  labs(title = "More questions do not close the gap to the other pool", subtitle = "Typical miss of one model, noise included, in points, by the number of questions on each side", x = "Questions on each side", y = NULL, caption = "200 draws for each point, straight line. Exploratory, no verdict.") + base
save(f, "hellaswag_curve.png", 9, 4.8)
