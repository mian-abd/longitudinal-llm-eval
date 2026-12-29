# Development chart for the test on reading replies (notes/rules_format_frozen.md, section 8). No result: these numbers made the prediction.   Rscript R/figures_format.R
#   Reads data/derived/fmt/dev_tests.csv (Rscript R/fmt_test.R dev) and results/fmt_b2.csv (python/fmt_b2.py); writes results/fmt_development.csv and figures/v6_format_dev.png
l <- readLines("R/figures_v3.R"); eval(parse(text = l[seq_len(grep("^save <- function", l))]))
f <- "results/fmt_development.csv"
if (file.exists("data/derived/fmt/dev_tests.csv")) {
  d <- fread("data/derived/fmt/dev_tests.csv")[scope %in% c("all", "within") & what %in% c("official", "left", "control") & reader %in% c("A", "B")]
  d <- rbind(d[what == "official" & reader == "B", .(models, scope, kind = "official", movement = estimate)], d[what == "left", .(models, scope, kind = reader, movement = estimate)], d[what == "control" & reader == "B", .(models, scope, kind = "control", movement = estimate)])
  b <- fread("results/fmt_b2.csv")[models == "new prompt"]; b <- rbind(b[, .(models = "B2", scope = "update", kind = reader, movement)], b[reader == "B", .(models = "B2", scope = "update", kind = "control", movement = control)]); d <- rbind(d, b)[, movement := round(movement, 3)]; fwrite(d, f) }
d <- fread(f); name <- c("all all" = "26 prompts, all 9 models", "can write every form all" = "26 prompts, the 5 models that\ncan write every form", "all within" = "Prompts for the same form,\nall 9 models", "can write every form within" = "Prompts for the same form,\nthe same 5 models", "B2 update" = "A real update (B2),\n38 models")
what <- c(official = "Maintainers' reader", A = "Ours, every call as written (A)", B = "Ours, missing types filled in (B)", control = "Control: as many verdicts changed, at random")
d[, `:=`(row = factor(name[paste(models, scope)], rev(name)), kind = factor(what[kind], what))]; stopifnot(!anyNA(d$row), !anyNA(d$kind))
d[, text := sprintf("%.1f", movement)]; e <- d[kind != what["control"]]; same <- e[, .(n = uniqueN(text)), by = row]; e <- e[!(kind == what["A"] & row == name["B2 update"])]; e <- e[!(row == name["can write every form all"] & kind == what["A"])]
p <- ggplot(d, aes(movement, row)) + geom_line(aes(group = row), data = d[kind != what["control"]], colour = "#d6d6d6", linewidth = 1.1) + geom_point(aes(colour = kind, shape = kind), size = 3.6, stroke = 1) +
  geom_text(data = e, aes(label = text), nudge_y = .27, size = 3.3, colour = ink) + scale_colour_manual(values = setNames(c(ink, orange, blue, soft), what)) + scale_shape_manual(values = setNames(c(16, 17, 15, 5), what)) +
  scale_x_continuous(limits = c(0, 18.5), breaks = seq(0, 15, 5), expand = expansion(mult = c(.01, .02))) + guides(colour = guide_legend(nrow = 2), shape = guide_legend(nrow = 2)) + theme(panel.grid.major.y = element_blank()) + base + theme(panel.grid.major.y = element_blank()) +
  labs(title = "Development data: how far models move depends on who reads their replies", subtitle = "Typical movement of one model between prompts, in points. Development data, no result:\nour reader after its repair of 29 December, which used these replies", x = "Points", y = NULL, caption = "Movement is relative to the other models in the same row. The five models among themselves move much less than inside the nine.")
save(p, "v6_format_dev.png", 8.8, 5.2)
