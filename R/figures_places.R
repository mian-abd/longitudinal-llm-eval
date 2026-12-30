# The same questions at two places: the typical miss of one model in each comparison, and the miss of every single model. Reads results/places_{arms,numbers,models_out}.csv.
#   Rscript R/figures_places.R [FOLDER]      Output: figures/places_miss.png, figures/places_models.png   (FOLDER: trial results instead of results/, charts go there too)
x <- readLines("R/figures_v3.R"); eval(parse(text = x[2:grep("^save <- function", x)]))
at <- commandArgs(TRUE); trial <- length(at) > 0; at <- if (trial) at else "results"
if (trial) save <- function(p, f, w, h) ggsave(file.path(at, f), p + labs(tag = "MADE UP"), width = w, height = h, dpi = 120)
NAMES <- c(M = "MMLU, HELM to the leaderboard\n(the test)", G = "GSM8K, HELM to the leaderboard\n(second verdict, weak)", R = "MMLU, repeated on the leaderboard,\nsame version of the program (control)", C = "MMLU, repeated on the leaderboard,\nother version of the program (no verdict)")
LIMIT <- 1.5
arms <- fread(file.path(at, "places_arms.csv")); d <- fread(file.path(at, "places_numbers.csv"))[row %in% c("decides", "beside") & line == "straight"]
d <- arms[, .(arm, verdict)][d, on = "arm"]; d[, `:=`(name = factor(NAMES[arm], rev(NAMES)), K = pmax(K, 0), low = pmax(low, 0), high = pmax(high, 0), test = arm == "M")]
f <- ggplot(d, aes(K, name, colour = test)) + geom_vline(xintercept = LIMIT, colour = ink, linewidth = .5, linetype = "22") + geom_linerange(aes(xmin = low, xmax = high), linewidth = .9, alpha = .45) + geom_point(size = 3.2) +
  geom_text(aes(label = sprintf("%.1f  %s", K, ifelse(verdict %in% c("above", "below", "undecided"), verdict, ""))), vjust = -1, size = 3.3, colour = ink) + annotate("text", x = LIMIT, y = .5, label = " limit of the test", hjust = 0, size = 3.1, colour = soft) +
  scale_colour_manual(values = c(`FALSE` = blue, `TRUE` = orange), guide = "none") + scale_x_continuous(limits = c(0, NA), expand = expansion(c(.02, .06))) +
  labs(title = "The same questions, asked and graded at two places", subtitle = "Typical miss of the forecast for one model, beyond the noise of the questions, in points", x = NULL, y = NULL,
    caption = "Lines: limits over makers (lower 95%, upper 97.5%). The forecast is a line through the models of all other makers,\nso what moves all models alike is taken out first.") + base + theme(panel.grid.major.y = element_blank())
save(f, "places_miss.png", 9.6, 4.6)

m <- fread(file.path(at, "places_models_out.csv"))[scored == TRUE & arm != "C"]; m[, name := factor(NAMES[arm], rev(NAMES[c("M", "G", "R")]))]; set.seed(1)
far <- m[arm != "G", .SD[order(-abs(miss_straight))][seq_len(min(3, .N))], arm]
f <- ggplot(m, aes(miss_straight, name, colour = arm == "M")) + annotate("rect", xmin = -LIMIT, xmax = LIMIT, ymin = -Inf, ymax = Inf, fill = "#f0f0f0") + geom_vline(xintercept = 0, colour = soft, linewidth = .4) +
  geom_point(size = 2.6, alpha = .75, position = position_jitter(width = 0, height = .13, seed = 3)) + scale_colour_manual(values = c(`FALSE` = blue, `TRUE` = orange), guide = "none") +
  labs(title = "How far each model lands from its forecast", subtitle = "Real result less forecast, in points; every dot is one model", x = NULL, y = NULL, caption = "Grey: within 1.5 points. Noise of the questions included.") + base + theme(panel.grid.major.y = element_blank())
save(f, "places_models.png", 9.6, 4)
