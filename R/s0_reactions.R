# S0, exploratory: why do old and new models react differently to the revision in the 134 open models? One number per model: how many logits it loses on the kept questions, new form against old form.
# Rscript R/s0_reactions.R     Output: results/s0_reactions.csv
source("R/predict_correct.R"); out <- list()
for (n in c("open134", "chat142", "hosted42", "gsm_direct")) { s <- readRDS(sprintf("data/store/%s.rds", n)); k <- which(!is.na(s$qn$partner) & s$qn$change != "none"); p <- s$qn$partner[k]; u <- unique(p); A <- rasch(s$old, edge = TRUE); N <- rasch(s$new, edge = TRUE)
  a1 <- ability(s$old[, u], A$b[u]); a2 <- ability(s$new[, k], N$b[k]); d <- a2 - mean(a2) - (a1 - mean(a1))                                          # + : loses less than the others
  out[[n]] <- data.table(set = n, model = s$models$model, family = s$models$family, date = s$models$date, old_right = 100 * rowMeans(s$old[, u]), new_right = 100 * rowMeans(s$new[, k]), relative = d) }
R <- rbindlist(out); fwrite(R[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)], "results/s0_reactions.csv"); options(width = 170)
print(R[, { f <- lm(relative ~ old_right); v <- anova(lm(relative ~ family)); .(models = .N, sd_logits = sd(relative), slope_per_10_points = 10 * coef(f)[2], explained_by_score = summary(f)$r.squared, explained_by_family = summary(lm(relative ~ family))$r.squared, after_score_by_family = summary(lm(resid(f) ~ family))$r.squared) }, by = set], digits = 2)
print(R[set == "open134", .(models = .N, old_right = mean(old_right), relative = mean(relative), sd = sd(relative)), by = family][order(relative)], digits = 2)
print(R[set == "open134"][order(relative)][c(1:8, .N - 7:0), .(model, family, old_right, new_right, relative)], digits = 3)
