# The typical miss for one model (R/single_model_miss.R) when the questions stay and only the prompt changes. Exploratory: all of these data had been opened before.
#   Rscript R/single_models_prompts.R       Writes results/single_models_prompts.csv
# HELM Classic: other examples in the prompt (three draws). Dash (2026): other wording or form of the prompt, graded strictly and leniently by that author.
source("R/single_model_miss.R"); suppressPackageStartupMessages(library(parallel)); RNGkind("L'Ecuyer-CMRG"); set.seed(20261230)
for (x in as.list(parse("R/helm_kinds.R"))) if (is.call(x) && identical(x[[1]], as.name("<-")) && identical(x[[2]], as.name("maker_of"))) eval(x)
wide <- function(d, ids, value) { w <- dcast(d, model ~ question, value.var = value); m <- as.matrix(w[, -1]); rownames(m) <- w$model; m[, ids] }
pair <- function(D, a, b, f, unit, category, name, what) {
  X <- D[[a]]; Y <- D[[b]]; q <- rbind(data.table(id = paste0("a", colnames(X)), part = "a", category, unit), data.table(id = paste0("b", colnames(Y)), part = "b", category, unit))
  colnames(X) <- paste0("a", colnames(X)); colnames(Y) <- paste0("b", colnames(Y)); cbind(data.table(set = name, change = what, from_to = paste(a, "to", b)), K_of(X, Y, f, questions = q)$row) }
helm <- function(s) { d <- fread(sprintf("data/derived/helm/%s.csv", s)); q <- unique(d[, .(question, kind = as.character(kind), story)], by = "question"); D <- lapply(setNames(1:3, paste("draw", 1:3)), function(k) wide(d[draw == k], q$question, "right"))
  rbindlist(lapply(list(1:2, c(1, 3), 2:3), function(p) pair(D, names(D)[p[1]], names(D)[p[2]], maker_of(rownames(D[[1]])), match(q$story, unique(q$story)), q$kind, paste0("helm_", s), "other examples"))) }
dash <- function(r) { d <- fread("data/store/dash_real.csv"); setnames(d, "question_id", "question"); q <- unique(d[, .(question, benchmark)]); D <- lapply(setNames(nm = unique(d$condition)), function(k) wide(d[condition == k], q$question, r)); m <- rownames(D[[1]])
  rbindlist(lapply(setdiff(names(D), "baseline"), function(k) pair(D, "baseline", k, d$family[match(m, d$model)], seq_len(nrow(q)), q$benchmark, paste0("dash_", r), "other prompt"))) }
R <- rbindlist(mclapply(list(\() helm("babi"), \() helm("bbq"), \() helm("lsat"), \() helm("truthfulqa"), \() dash("strict"), \() dash("lenient")), function(g) g(), mc.cores = 6, mc.set.seed = TRUE))
R[, verdict := sapply(seq_len(.N), function(i) if (noise[i] >= miss[i]) "not above noise" else verdict(R[i]))]
num <- names(which(sapply(R, is.double))); R[, (num) := lapply(.SD, round, 2), .SDcols = num]; fwrite(R, "results/single_models_prompts.csv"); options(width = 200); print(R[, !c("mean_miss")], nrows = 50)
