# Stores for the two held-out cases of the function-calling leaderboard (tables from python/bfcl_sets.py). Prints counts only, never a score.  Rscript R/build_bfcl.R
suppressPackageStartupMessages(library(data.table)); D <- "data/derived/bfcl"
one <- function(case, setup) {
  q <- fread(sprintf("%s/%s_questions.csv", D, case)); m <- fread(sprintf("%s/%s_models.csv", D, case))[is.na(left_out) | left_out == ""][setup, on = "setup"]
  g <- function(w) { x <- fread(sprintf("%s/%s_%s.csv.gz", D, case, w), header = TRUE); X <- as.matrix(x[match(m$model, model), -1]); storage.mode(X) <- "integer"; stopifnot(!anyNA(X), X %in% 0:1); X }
  old <- g("old"); new <- g("new"); qo <- q[match(colnames(old), id), .(id, subject = category, cluster)]; qn <- q[match(colnames(new), id), .(id, subject = category, cluster, partner = ifelse(change == "added", NA, match(id, colnames(old))), change = ifelse(change == "identical", "none", change))]
  qn[change == "added", change := NA]; stopifnot(!anyNA(qo$id), !anyNA(qn$id)); S <- list(name = paste0("bfcl_", tolower(case), if (case == "B2" && setup == "same") "_control"), old = unname(old), new = unname(new), qo = qo, qn = qn, models = m[, .(model, family)], answers = "rerun", setup = setup, chance = mean(qo$subject %in% c("irrelevance", "live_irrelevance")))
  saveRDS(S, sprintf("data/store/%s.rds", S$name)); cat(S$name, nrow(old), "models,", uniqueN(m$family), "families;", ncol(old), "old and", ncol(new), "new questions,", sum(qn$change == "none", na.rm = TRUE), "identical; never calling a function is right on", round(100 * S$chance), "percent\n") }
one("B1", "same"); one("B2", "changed"); one("B2", "same")
