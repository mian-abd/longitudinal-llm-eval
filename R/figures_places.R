# The same questions at two places: the typical miss of one model in each comparison, and the miss of every single model. Reads results/places_{arms,numbers,models_out}.csv.
#   Rscript R/figures_places.R [FOLDER]      Output: figures/places_miss.png, figures/places_models.png   (FOLDER: trial results instead of results/, charts go there too)
x <- readLines("R/figures_v3.R"); eval(parse(text = x[2:grep("^save <- function", x)]))
at <- commandArgs(TRUE); trial <- length(at) > 0; at <- if (trial) at else "results"
if (trial) save <- function(p, f, w, h) ggsave(file.path(at, f), p + labs(tag = "MADE UP"), width = w, height = h, dpi = 120)
NAMES <- c(M = "MMLU, HELM to the leaderboard\n(the test)", G = "GSM8K, HELM to the leaderboard\n(known fault, weak evidence)", R = "MMLU, repeated on the leaderboard,\nsame version of the program (control)")
LIMIT <- 1.5
arms <- fread(file.path(at, "places_arms.csv")); d <- fread(file.path(at, "places_numbers.csv"))[row == "decides" & line == "straight"]
d <- arms[, .(arm, verdict)][d, on = "arm"]; d[, `:=`(name = factor(NAMES[arm], rev(NAMES)), test = arm == "M")]
f <- ggplot(d, aes(K, name, colour = test)) + geom_vline(xintercept = LIMIT, colour = ink, linewidth = .5, linetype = "22") + geom_linerange(aes(xmin = low, xmax = high), linewidth = .9, alpha = .45) + geom_point(size = 3.2) +
  geom_text(aes(label = sprintf("%.1f, %s", K, verdict), hjust = ifelse(test, .25, .5)), vjust = -1, size = 3.3, colour = ink) + annotate("text", x = LIMIT, y = .5, label = " limit of the test", hjust = 0, size = 3.1, colour = soft) +
  scale_colour_manual(values = c(`FALSE` = blue, `TRUE` = orange), guide = "none") + scale_x_log10(breaks = c(.25, .5, 1, 2.5, 5, 10, 20), labels = function(v) sub("\\.?0+$", "", sprintf("%.2f", v)), expand = expansion(c(.04, .06))) +
  labs(title = "The same questions at two places: undecided on MMLU", subtitle = "Typical miss of the forecast for one model beyond the noise of the questions, in points (log scale)", x = NULL, y = NULL,
    caption = "Lines: limits over makers (lower 95%, upper 97.5%). The forecast is a line through the models of all other makers,\nso what moves all models alike is taken out first.") + base + theme(panel.grid.major.y = element_blank())
save(f, "places_miss.png", 9.6, 4.6)

m <- fread(file.path(at, "places_models_out.csv"))[scored == TRUE & arm %in% c("M", "R")]; m[, `:=`(gap = -miss_straight, name = factor(NAMES[arm], rev(NAMES[c("M", "R")])))]
far <- m[abs(gap) > 1.5 & arm == "M"][, short := fcase(grepl("plus", model), "Command R+", grepl("command", model), "Command R", default = "OLMo 1.7 7B")]
f <- ggplot(m, aes(gap, name, colour = arm == "M")) + geom_vline(xintercept = 0, colour = soft, linewidth = .4) +
  geom_point(size = 2.6, alpha = .75, position = position_jitter(width = 0, height = .1, seed = 3)) + geom_text(data = far, aes(label = short), vjust = -1.9, size = 3.1, colour = ink) + scale_colour_manual(values = c(`FALSE` = blue, `TRUE` = orange), guide = "none") +
  annotate("text", x = 1.6, y = 1.27, label = "gemma-7b, zephyr-7b-gemma,\nLlama-3-8B-Gradient", hjust = 0, size = 3.1, colour = ink, lineheight = .95) +
  scale_x_continuous(breaks = seq(-2, 6, 2), expand = expansion(c(.09, .09))) +
  labs(title = "Where single models land against their forecast on MMLU", subtitle = "Second result less forecast, in points; every dot is one model", x = NULL, y = NULL, caption = "Noise of the questions included. Seen after the opening, no verdict of its own: two models of one maker cannot say how common such cases are.\nCohere's two models pull the line up, so most others land a little below it.") + base + theme(panel.grid.major.y = element_blank())
save(f, "places_models.png", 9.6, 4)
