# Answers for python/update_check.py: function calling (written by hand, sent in by users) and coding problems (LeetCode, AtCoder). Writes data/derived/profile/ (not in git).
library(data.table)
give <- function(name, X, Y, m) { stopifnot(!anyNA(X), !anyNA(Y)); for (z in c("x", "y")) { con <- gzfile(sprintf("data/derived/profile/%s_%s.csv.gz", name, z), "w"); write.table(unname(if (z == "x") X else Y) * 1, con, sep = ",", row.names = FALSE, col.names = FALSE); close(con) }
  fwrite(data.table(model = m), sprintf("data/derived/profile/%s_models.csv", name)); cat(name, dim(X), ncol(Y), "\n") }
for (s in c("bfcl_b3", "bfcl_b5", "bfcl_b6")) { S <- readRDS(sprintf("data/store/%s.rds", s)); k <- as.character(S$qn$subject); N <- S$new; ok <- !is.na(colSums(N)); cat(s, "questions without an answer of every model:", sum(!ok), "\n")
  give(s, N[, ok & k %in% c("simple", "simple_python", "multiple")], N[, ok & k %in% c("live_simple", "live_multiple")], as.character(S$models[[1]])) }
S <- readRDS("data/store/livecodebench.rds"); i <- as.character(S$qn$id); give("lcb", S$new[, grepl("^[0-9]+$", i)], S$new[, grepl("^(abc|arc|agc)", i)], as.character(S$models[[1]]))
