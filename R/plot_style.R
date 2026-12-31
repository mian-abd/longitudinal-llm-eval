# One look for all figures: drawn at the size they are printed (text width 5.5 inches), a serif face like the text, a full frame, thin lines, two colours that differ in grey and in shape.
suppressPackageStartupMessages({ library(data.table); library(ggplot2); library(grid) })
WIDTH <- 5.5; FACE <- Sys.getenv("FIGURE_FACE", "Times New Roman"); FOLDER <- Sys.getenv("FIGURE_FOLDER", "figures"); HIGH <- as.numeric(Sys.getenv("FIGURE_HIGH", "1")); BIG <- if (FACE == "Palatino") 7.8 else 8.5; BLUE <- "#2166AC"; RED <- "#B2182B"; GREY <- "grey45"; PT <- 1 / ggplot2::.pt
paper <- theme_bw(base_size = BIG, base_family = FACE) + theme(text = element_text(colour = "black"), axis.text = element_text(colour = "black", size = 7.5), axis.title = element_text(size = BIG), axis.ticks = element_line(colour = "black", linewidth = .25), axis.ticks.length = unit(2, "pt"),
  panel.border = element_rect(colour = "black", fill = NA, linewidth = .45), panel.grid.major = element_line(colour = "grey90", linewidth = .25), panel.grid.minor = element_blank(), strip.background = element_blank(), strip.text = element_text(size = BIG, margin = margin(0, 0, 3, 0)),
  plot.title = element_text(size = BIG, hjust = .5, margin = margin(0, 0, 3, 0)), legend.text = element_text(size = 7.5), legend.title = element_blank(), legend.key.height = unit(9, "pt"), legend.key.width = unit(18, "pt"), legend.background = element_blank(), legend.margin = margin(0, 0, 0, 0), legend.box.spacing = unit(4, "pt"), plot.margin = margin(2, 4, 2, 2))
note <- function(x, y, label, ...) annotate("text", x = x, y = y, label = label, family = FACE, size = 7.5 * PT, ...)
draw <- function(p) if (inherits(p, "ggplot")) print(p) else grid.draw(p)
# a vector file for the paper and a picture for the front page, both from the same drawing
invisible(quartz(type = "png", file = tempfile(fileext = ".png"), width = 6, height = 6))      # an open device with this font, so that text is measured with the right widths while a figure is put together
put <- function(p, name, height, width = WIDTH) { height <- height * HIGH; dir.create(FOLDER, showWarnings = FALSE); png(sprintf("%s/%s.png", FOLDER, name), width, height, units = "in", res = 400, type = "quartz"); draw(p); invisible(dev.off())
  quartz(type = "pdf", file = sprintf("%s/%s.pdf", FOLDER, name), width = width, height = height, family = FACE); draw(p); invisible(dev.off()); cat("wrote", name, "\n") }
stack_rows <- function(...) do.call(rbind, c(list(...), size = "first")); side_by_side <- function(...) do.call(cbind, c(list(...), size = "first"))
