# Study C of plan v3: answer tables of the unseen chat-template models, each checked against both published
# scores. Same questions and matching as the development set. Output: data/derived/template.rds (not in Git).
suppressPackageStartupMessages(library(data.table)); setDTthreads(8)
D <- readRDS("data/derived/pair.rds")
M <- merge(fread("results/template_models.csv", colClasses = list(character = c("mmlu_run", "pro_run")))[state == "match"], fread("results/template_families.csv")[, .(model, family)], by = "model")
path <- function(t, m, r) sprintf("data/runs/%s/%s__%s.csv.gz", t, gsub("/", "__", m), r)
# The MMLU fetch keeps whichever run reproduces the published score, so its file name is looked up.
one1 <- function(m) { p <- Sys.glob(path("mmlu", m, "*")); if (length(p)) p[length(p)] else NA }
M[, `:=`(file1 = vapply(model, one1, ""), file2 = path("mmlu_pro", model, pro_run))]
gone <- M[is.na(file1) | !file.exists(file2)]; if (nrow(gone)) { cat("missing files:\n"); print(gone$model) }
M <- M[!model %in% gone$model]; stopifnot(!any(M$model %in% D$models$model)); set <- setdiff
X1 <- matrix(0L, nrow(M), 14042); X2 <- matrix(0L, nrow(M), 12032); ties <- numeric(nrow(M))
for (i in seq_len(nrow(M))) {
  a <- fread(M$file1[i], select = c("row_idx", "subject", "correct")); b <- fread(M$file2[i], select = c("question_id", "correct", "tied"))
  stopifnot(a$row_idx == 0:14041, b$question_id == D$pro$question_id, abs(100 * a[, mean(correct), by = subject][, mean(V1)] - M$mmlu[i]) < .011, abs(100 * mean(b$correct) - M$mmlu_pro[i]) < .011)
  X1[i, ] <- a$correct; X2[i, ] <- b$correct; ties[i] <- 100 * mean(b$tied)
}
M[, `:=`(ties = ties, release = vapply(sub("csv.gz$", "json", file2), function(p) jsonlite::fromJSON(p)$release, ""))]
saveRDS(list(models = M[, !c("file1", "file2")], X1 = X1, X2 = X2, map = D$map, subject = D$subject, pro = D$pro), "data/derived/template.rds")
cat("PASS:", nrow(M), "unseen models reproduce both scores;", uniqueN(M$family), "families; releases:\n"); print(M[, .N, by = release])
