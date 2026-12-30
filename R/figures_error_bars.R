# How far does one model lie from its forecast, compared with the textbook error? Reads results/error_bars.csv, writes two charts.
#   Rscript R/figures_error_bars.R      Output: figures/error_bars_updates.png (one leaderboard), figures/error_bars.png (all comparisons)
x <- readLines("R/figures_v3.R"); eval(parse(text = x[2:grep("^save <- function", x)]))
d <- fread("results/error_bars.csv")

# 1. Seven updates of one leaderboard: every model answered nearly the same questions again
U <- c(bfcl_b0 = "August 2024: temperature,\nsome words of the prompt", bfcl_b2 = "December 2024: two passages\nof the prompt", bfcl_b4 = "August 2025: form of the\ntool descriptions", bfcl_b2_control = "December 2024: models that\ndid not meet the change", bfcl_b4_control = "August 2025: models that\ndid not meet the change",
  bfcl_b1 = "October 2024: other questions", bfcl_b3 = "December 2024: other questions", bfcl_b5 = "November 2025: 150 prompts put right", bfcl_b6 = "December 2025: nothing changed")
u <- d[what == "whole score" & set %in% names(U)]; stopifnot(nrow(u) == length(U)); u[, `:=`(row = factor(sprintf("%s (%d models)", U[set], models), rev(sprintf("%s (%d models)", U, models[match(names(U), set)]))), panel = factor(setup, c("changed", "same"), c("Prompt or\nsettings\nchanged", "Not\nchanged")))]
f <- ggplot(u, aes(ratio, row, colour = setup)) + geom_vline(xintercept = 1, colour = ink, linewidth = .5) + geom_linerange(aes(xmin = ratio_low, xmax = ratio_high), linewidth = .9, alpha = .45) + geom_point(size = 3.2) + geom_point(aes(x = ratio_without), shape = 21, fill = "white", size = 2.3, stroke = .9) +
  facet_grid(panel ~ ., scales = "free_y", space = "free_y") + scale_colour_manual(values = c(same = blue, changed = orange), guide = "none") + scale_x_log10(breaks = c(.25, .5, 1, 2, 4, 8), labels = c("a quarter", "half", "as expected", "twice", "4 times", "8 times")) +
  labs(title = "After three changes of prompt or settings, single models moved further than expected", subtitle = "Typical miss of one model's whole score, divided by what the textbook error expects", x = NULL, y = NULL,
    caption = "Function-calling leaderboard, answers given anew (three categories of one December 2024 update were copied). Full dot: all makers, with 90% limits.\nOpen dot: without the maker that misses most. What moves all models alike is taken out first. The textbook error counts repeated\nquestions as new ones, so unchanged updates should lie left of the line. Exploratory: the data had been opened before.") +
  base + theme(panel.grid.major.y = element_blank(), strip.text.y = element_text(angle = 0, hjust = 0))
save(f, "error_bars_updates.png", 10, 5.6)

# 2. All comparisons
d[what == "other sources, same run", what := "added questions"]
KIND <- c("control: dealt at random same" = "Control: one set of questions,\ndealt at random", "same questions same" = "Same questions, asked again", "whole score same" = "Whole score", "removed questions same" = "Only the questions\nthat were taken out",
  "added questions same" = "Only the questions\nthat were added", "changed questions same" = "Only the questions that\nwere corrected or reworded", "same questions changed" = "Same questions ", "whole score changed" = "Whole score ")
d[, `:=`(side = fifelse(setup == "changed", "changed", "same"), given = factor(fifelse(answers %in% c("rerun", "one run"), "Answers given anew, or one run", "Old answers used again"), c("Answers given anew, or one run", "Old answers used again")))]; d[, kind := factor(KIND[paste(what, side)], rev(KIND))]; stopifnot(!anyNA(d$kind))
d[, panel := factor(side, c("same", "changed"), c("Prompt and settings\nstayed, or one run", "Prompt, examples or\nsettings changed"))]
f <- ggplot(d, aes(ratio, kind, colour = side, shape = given)) + geom_vline(xintercept = 1, colour = ink, linewidth = .5) + geom_vline(xintercept = 2, colour = soft, linewidth = .4, linetype = "22") +
  geom_point(size = 2.7, alpha = .7, stroke = .9, position = position_jitter(height = .16, width = 0, seed = 4)) + facet_grid(panel ~ ., scales = "free_y", space = "free_y") + scale_colour_manual(values = c(same = blue, changed = orange), guide = "none") + scale_shape_manual(values = c(16, 1)) +
  scale_x_log10(breaks = c(.25, .5, 1, 2, 4, 8), labels = c("a quarter", "half", "as expected", "twice", "4 times", "8 times"), limits = c(.17, 14)) +
  labs(title = "How far one model lies from its forecast, 83 comparisons", subtitle = "Typical miss, divided by what the textbook error expects", x = NULL, y = NULL,
    caption = "One dot: one comparison. The forecast is a line through the models of all other makers, so what moves all models alike is already taken out.\nDashed line: the real misses are twice as large. Questions that stayed with their old answers cannot move at all.\nExploratory: all data had been opened before.") +
  base + theme(panel.grid.major.y = element_blank(), strip.text.y = element_text(angle = 0, hjust = 0))
save(f, "error_bars.png", 10, 6.2)
