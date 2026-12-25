# Figures for the MMLU to MMLU-Pro results. Reads results/ only.
suppressPackageStartupMessages({ library(data.table); library(ggplot2) })
ink <- "#191919"; soft <- "#666666"; blue <- "#257de0"; orange <- "#f47230"
base <- theme_minimal(base_size = 12) + theme(text = element_text(colour = ink), axis.text = element_text(colour = soft),
  panel.grid.minor = element_blank(), panel.grid.major = element_line(colour = "#e9e9e9", linewidth = .3), plot.title.position = "plot",
  plot.title = element_text(face = "bold", size = 13), plot.subtitle = element_text(colour = soft), plot.caption = element_text(colour = soft, hjust = 0),
  plot.caption.position = "plot", legend.position = "top", legend.justification = "left", legend.title = element_blank(), plot.background = element_rect(fill = "white", colour = NA))

# 1. Accuracy on the same questions, three ways of scoring.
s <- fread("results/link_rescored_questions.csv")[group %in% c("O", "U")]
z <- melt(s, id.vars = c("group", "questions"), measure.vars = c("mmlu", "pro", "pro_among_original_four"))
z[, x := factor(variable, labels = c("MMLU", "MMLU-Pro", "MMLU-Pro, counting only\nthe original 4 options"))]
z[, g := factor(group, c("O", "U"), sprintf("%s (%s questions)", c("Changed, 4 to 10 options", "Unchanged"), format(s[match(c("O", "U"), group), questions], big.mark = ",", trim = TRUE)))]
z[, dy := fifelse((group == "O") == (variable == "mmlu"), 1.5, -1.5)]
z[, hj := fifelse(group == "O" & variable == "pro_among_original_four", 0, .5)]   # clear of its own line
p <- ggplot(z, aes(x, value, colour = g, group = g)) + geom_line(linewidth = .8) + geom_point(size = 3.2) +
  geom_text(aes(y = value + dy, hjust = hj, label = sprintf("%.1f%%", value)), colour = ink, size = 3.6, show.legend = FALSE) +
  scale_colour_manual(values = c(orange, blue)) + scale_y_continuous(limits = c(20, 50), labels = function(v) paste0(v, "%")) +
  labs(title = "Without the added options, the changed questions look like the unchanged ones", subtitle = "Average share correct, 134 models, the same questions in both tests",
    caption = "Last column: the model's favourite among the original 4 options, from stored option scores. Nothing was rerun.", x = NULL, y = NULL) + base
ggsave("figures/anchor_shift_accuracy.png", p, width = 7.2, height = 4.4, dpi = 200)

# 2. Error of each linking method on the date split.
e <- fread("results/link_error_main_date.csv"); if (file.exists("results/link_error_main_floor.csv")) e <- rbind(e, fread("results/link_error_main_floor.csv"), fill = TRUE)
lab <- c("M1 all kept questions" = "All kept questions", "M2 drop outliers" = "Drop outliers", "M3 fit audit, broad" = "Fit audit, 0.5 to 1.5",
  "M3 fit audit, strict" = "Fit audit, 0.8 to 1.2", "M6 guessing floor" = "Correct for guessing", "M9 exploratory: original options only" = "Original options only (exploratory)",
  "M5 unchanged questions only" = "Unchanged questions only", "M8 rerun 10 models" = "Rerun 10 models")
e <- e[method %in% names(lab)]
v <- fread("results/link_robust_rerun.csv"); e[method %like% "M8", `:=`(error = v[method == "M8 rerun 10 models", centre], low = v[method == "M8 rerun 10 models", low], high = v[method == "M8 rerun 10 models", high])]
e[, m := factor(lab[method], rev(lab))]
p <- ggplot(e, aes(y = m)) + annotate("rect", xmin = -.1, xmax = .1, ymin = -Inf, ymax = Inf, fill = "#e9e9e9") +
  geom_vline(xintercept = 0, colour = soft, linewidth = .3) + geom_linerange(aes(xmin = low, xmax = high), colour = blue, linewidth = .9) +
  geom_point(aes(x = error), colour = blue, size = 3, na.rm = TRUE) +
  labs(title = "Screening does not rescue the link", x = "Error in the gap between older and newer models (logits)", y = NULL,
    subtitle = "Linking MMLU to MMLU-Pro, 67 older and 67 newer models",
    caption = "Lines: 95% intervals, resampling model families (and, for reruns, which 10 models).\nGrey band: errors under 0.10. Negative: newer models look worse than they are.") + base
ggsave("figures/link_error_methods.png", p, width = 8, height = 4.6, dpi = 200)
