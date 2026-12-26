# Figures for plan v3, used in the README. Reads results/ only; charts whose results do not exist yet are skipped.
suppressPackageStartupMessages({ library(data.table); library(ggplot2) })
ink <- "#191919"; soft <- "#666666"; blue <- "#257de0"; orange <- "#f47230"; aqua <- "#00b894"
base <- theme_minimal(base_size = 12) + theme(text = element_text(colour = ink), axis.text = element_text(colour = soft), panel.grid.minor = element_blank(), panel.grid.major = element_line(colour = "#e9e9e9", linewidth = .3),
  plot.title.position = "plot", plot.title = element_text(face = "bold", size = 13), plot.subtitle = element_text(colour = soft), plot.caption = element_text(colour = soft, hjust = 0), plot.caption.position = "plot",
  legend.position = "top", legend.justification = "left", legend.title = element_blank(), strip.text = element_text(hjust = 0, face = "bold", colour = ink), panel.spacing = unit(1.2, "lines"), plot.background = element_rect(fill = "white", colour = NA))
save <- function(p, f, w, h) { ggsave(file.path("figures", f), p, width = w, height = h, dpi = 200); cat("wrote", f, "\n") }

# 1. Error of three ways to link, on the models used to choose the recipe and on data never used for that.
sets <- c(dev = "Development: 134 models", template = "Unseen answers: 142 chat models", modern = "Unseen answers: 42 hosted models, with working")
d <- rbindlist(lapply(names(sets), function(s) { f <- sprintf("results/confirm_%s.csv", s); if (file.exists(f)) fread(f)[, set := sets[[s]]] }))
way <- c("anchors: all kept" = "All kept questions", "anchors: unchanged only" = "Unchanged questions only", "points: equipercentile" = "Rerun 10 older models")
d <- d[method %in% names(way) & k %in% c(0, 10)][, `:=`(way = factor(way[method], rev(way)), set = factor(set, sets), split = factor(split, c("date", "family"), c("Older against newer models", "Different model families")))]
p <- ggplot(d, aes(group_rmse, way, colour = split)) + geom_vline(xintercept = 2.5, colour = soft, linewidth = .4, linetype = "22") + geom_point(size = 3.2, position = position_dodge(width = .7)) +
  geom_text(aes(label = sprintf("%.1f", group_rmse), group = split), colour = ink, size = 3.3, hjust = -.6, position = position_dodge(width = .7), show.legend = FALSE) + facet_wrap(~set, ncol = 1) +
  scale_colour_manual(values = c(blue, orange)) + scale_x_continuous(limits = c(0, 1.08 * max(d$group_rmse)), expand = c(0, .2)) +
  labs(title = "Changed questions break the link; rerunning 10 older models holds", subtitle = "Typical error of a group average, in points on the old version", x = NULL, y = NULL,
    caption = "Each rerun model answers 300 questions of the new version. Dashed line: the limit of 2.5 points\nset before the unseen data were opened. Most kept questions had changed: 94% in the first two sets,\n66% in the third.") + base
save(p, "v3_link_error.png", 7.4, 2 + 1.5 * uniqueN(d$set))

# 2. How many changed anchors can each screen take?
a <- fread("results/anchor_grid.csv")[type == "O" & n == 300 & split == "family" & method %in% c("all anchors", "drop outliers", "trimmed 20%")]
a[, m := factor(method, c("all anchors", "trimmed 20%", "drop outliers"), c("Use all", "Trim the 20% most extreme", "Drop outliers, strict and repeated"))]
p <- ggplot(a, aes(share, rmse, colour = m)) + annotate("rect", xmin = -Inf, xmax = Inf, ymin = 0, ymax = .1, fill = "#f0f0f0") + annotate("text", x = 1, y = .05, label = "error under 0.10", colour = soft, size = 3.2, hjust = 1) +
  geom_line(linewidth = .8) + geom_point(size = 2.4) + scale_colour_manual(values = c(blue, orange, aqua)) + scale_x_continuous(labels = function(v) paste0(100 * v, "%")) + scale_y_continuous(limits = c(0, NA), expand = expansion(c(0, .05))) +
  labs(title = "The error from changed questions grows with their share", subtitle = "Extra link error in logits, by share of the 300 kept questions that went from 4 to 10 options", x = "Share of kept questions that changed", y = NULL,
    caption = "134 models, 100 random divisions of model families. Measured against a link through unchanged questions only,\nwhich is itself off by about 2 points.") + base
save(p, "v3_changed_share.png", 7.4, 4.4)

# 3. Size of the bridge.
b <- fread("results/bridge_grid_mmlu.csv")[method == "points: equipercentile" & pick == "families" & k %in% c(5, 10, 15)][, .(err = max(group_rmse)), by = .(k, q)][, m := factor(k, c(5, 10, 15), paste(c(5, 10, 15), "older models"))]
p <- ggplot(b, aes(q, err, colour = m)) + geom_hline(yintercept = 2.5, colour = soft, linewidth = .4, linetype = "22") + geom_line(linewidth = .8) + geom_point(size = 2.6) + scale_colour_manual(values = c(aqua, blue, orange)) +
  scale_x_log10(breaks = sort(unique(b$q)), labels = function(v) format(v, big.mark = ",", trim = TRUE)) + scale_y_continuous(limits = c(0, NA), expand = expansion(c(0, .05))) +
  labs(title = "Ten older models on 300 questions get well under the limit", subtitle = "Typical error of a group average in points, the worse of the two ways to divide the models", x = "Questions each rerun model answers", y = NULL, caption = "Development data, MMLU to MMLU-Pro. Dashed line: 2.5 points.") + base
save(p, "v3_bridge_size.png", 7.4, 4.4); print(dcast(b, k ~ q, value.var = "err"))

# 4. A light revision against no revision at all.
z <- rbind(fread("results/redux_links.csv")[, .(method, err = family_points_rmse, what = "MMLU to MMLU-Redux (2% of keys corrected)")], fread("results/redux_control.csv")[what == "nothing changed" & extremes == "left out", .(method, err = family_points_rmse, what = "Nothing changed")])
z <- z[method %in% c("all kept", "outliers dropped", "trimmed 20%")][, m := factor(method, c("outliers dropped", "trimmed 20%", "all kept"), c("Drop outliers, strict\nand repeated", "Trim the 20% most extreme", "Use all kept questions"))]
p <- ggplot(z, aes(err, m, colour = what)) + geom_point(size = 3.2, position = position_dodge(width = .7)) + geom_text(aes(label = sprintf("%.1f", err), group = what), colour = ink, size = 3.3, hjust = -.6, position = position_dodge(width = .7), show.legend = FALSE) +
  scale_colour_manual(values = c(blue, orange)) + scale_x_continuous(limits = c(0, 7), expand = c(0, .1)) + labs(title = "A strict outlier screen hurts even when no question changed", subtitle = "Typical error of a group average in points, 100 divisions of model families", x = NULL, y = NULL,
    caption = "134 models, stored answers graded with the old and the corrected keys.") + base
save(p, "v3_light_revision.png", 7.4, 3.4)

# 5. Study D: the same questions with 4 and 10 options, one point per model.
if (file.exists("results/modern_accuracy.csv")) {
  m <- fread("results/modern_accuracy.csv")[used == TRUE]; m <- rbind(m[, .(model, x = 100 * O_4_options, y = 100 * O_10_options, g = "Changed, 4 to 10 options")], m[, .(model, x = 100 * U_first, y = 100 * U_again, g = "Unchanged, asked twice")]); m[, g := factor(g, unique(g))]
  p <- ggplot(m, aes(x, y, colour = g)) + geom_abline(colour = soft, linewidth = .4) + geom_point(size = 2.4) + facet_wrap(~g) + scale_colour_manual(values = c(orange, blue), guide = "none") + coord_equal() +
    scale_x_continuous(labels = function(v) paste0(v, "%")) + scale_y_continuous(labels = function(v) paste0(v, "%")) +
    labs(title = "All 42 hosted models lose points when options are added", subtitle = "Share correct, one point per model, all showing their working", x = "First form", y = "Second form", caption = "On the line: no change between the two forms.") + base
  save(p, "v3_modern_models.png", 7.4, 4.6)
}

# 6. Why unchanged questions fail: the error split in two, averaged over 100 divisions of model families.
if (file.exists("results/why_unchanged.csv")) {
  w <- melt(fread("results/why_unchanged.csv")[split == "family" & what == "average"], id.vars = "set", measure.vars = c("set_up", "questions"), variable.name = "part", value.name = "v")
  w[, part := factor(part, c("set_up", "questions"), c("Same questions, answered differently in the new run", "Unchanged questions not typical of the test"))]
  w[, set := factor(set, rev(c("134 development", "142 chat", "42 hosted, one set-up")), rev(c("134 models,\ntwo set-ups", "142 chat models,\ntwo set-ups", "42 hosted models,\none set-up")))]
  p <- ggplot(w, aes(v, set, colour = part)) + geom_vline(xintercept = 0, colour = soft, linewidth = .4) + geom_point(size = 3.4, position = position_dodge(width = .5)) +
    geom_text(aes(label = sprintf("%+.2f", v), group = part), colour = ink, size = 3.3, vjust = -1, position = position_dodge(width = .5), show.legend = FALSE) + scale_colour_manual(values = c(orange, blue)) + scale_x_continuous(limits = c(-.36, .12)) +
    guides(colour = guide_legend(ncol = 1)) + labs(title = "Unchanged questions fail when the two runs are set up differently", subtitle = "Error in the new models' level, in logits, when read from unchanged questions", x = NULL, y = NULL,
      caption = "Average over 100 divisions of model families. Below zero: the new models look worse than they are.") + base
  save(p, "v3_why_unchanged.png", 7.4, 4.2)
}

# 7. LiveBench: the kept questions predict questions of their own kind, not those of another.
if (file.exists("results/livebench_why.csv")) {
  l <- fread("results/livebench_why.csv")[method == "kept questions" & check %in% c("as frozen", "target: half of the kept questions, linked through the other half")]
  l[, `:=`(m = factor(check, unique(check), c("The removed questions:\nother skills", "More questions of\nthe kept kind")), split = factor(split, c("date", "family"), c("Older against newer models", "Different model families")))]
  p <- ggplot(l, aes(group_rmse, m, colour = split)) + geom_vline(xintercept = 4, colour = soft, linewidth = .4, linetype = "22") + geom_point(size = 3.4, position = position_dodge(width = .6)) + geom_text(aes(label = sprintf("%.1f", group_rmse), group = split), colour = ink, size = 3.3, hjust = -.6, position = position_dodge(width = .6), show.legend = FALSE) +
    scale_colour_manual(values = c(blue, orange)) + scale_x_continuous(limits = c(0, 6), expand = c(0, .1)) + labs(title = "Kept questions only speak for questions of their own kind", subtitle = "LiveBench, 38 models: typical error of a group average, in points, by what is predicted", x = NULL, y = NULL,
      caption = "Dashed line: the limit of 4 points set before the scores were read. The second row is exploratory.") + base
  save(p, "v3_livebench.png", 7.4, 3.4)
}
