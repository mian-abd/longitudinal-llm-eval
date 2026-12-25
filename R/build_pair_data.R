# Assemble the MMLU and MMLU-Pro answer tables for all usable models, checking every
# model against its published scores. Output: data/derived/pair.rds (not in Git).
suppressPackageStartupMessages(library(data.table))
setDTthreads(8)
fam <- fread("results/model_families_v2.csv")
r1 <- fread("results/shared_models_mmlu_runs.csv", colClasses = list(character = "run"))
r2 <- fread("results/shared_models_runs.csv", colClasses = list(character = "run"))
w <- fread("results/shared_models_weights.csv")
map <- fread("results/mmlu_pro_item_map.csv")
M <- merge(merge(fam, r1[, .(model, run1 = run)], by = "model"),
           r2[, .(model, run2 = run, pro = published, dtype2 = dtype)], by = "model")
M <- merge(M, w[, .(model, dtype1 = v1_precision)], by = "model")
path <- function(t, m, r) sprintf("data/runs/%s/%s__%s.csv.gz", t, gsub("/", "__", m), r)
X1 <- matrix(0L, nrow(M), 14042); X2 <- matrix(0L, nrow(M), 12032)
T2 <- matrix(FALSE, nrow(M), 12032)
for (i in seq_len(nrow(M))) {
  a <- fread(path("mmlu", M$model[i], M$run1[i]), select = c("row_idx", "subject", "correct"))
  b <- fread(path("mmlu_pro", M$model[i], M$run2[i]),
             select = c("question_id", "category", "n_options", "correct", "tied"))
  if (i == 1) { subject <- a$subject; Q <- b[, .(question_id, category, n_options)] }
  stopifnot(a$row_idx == 0:14041, a$subject == subject, b$question_id == Q$question_id,
            abs(100 * a[, mean(correct), by = subject][, mean(V1)] - M$mmlu[i]) < .011,
            abs(100 * mean(b$correct) - M$pro[i]) < .011)
  X1[i, ] <- a$correct; X2[i, ] <- b$correct; T2[i, ] <- b$tied == 1
}
M[, ties := 100 * rowMeans(T2)]

# Matched questions: clean ones, one copy each by a seeded draw.
map <- map[tier == "exact" & unique == TRUE & subject_agrees == TRUE & edited_during == FALSE]
set.seed(20261225)
map <- map[sample(.N)][!duplicated(mmlu_id)][order(pro_id)]
map[, `:=`(i1 = as.integer(sub("test:", "", mmlu_id)) + 1L, i2 = match(pro_id, Q$question_id))]
grp <- fread("results/mmlu_pro_groups.csv")
map <- merge(map, grp, by = "pro_id")
stopifnot(!anyNA(map$i2), map$category == Q$category[map$i2], !anyDuplicated(map$i1))
dir.create("data/derived", showWarnings = FALSE)
saveRDS(list(models = M, X1 = X1, X2 = X2, tied = T2, map = map, subject = subject, pro = Q),
        "data/derived/pair.rds")
cat("PASS:", nrow(M), "models reproduce both scores;", sum(M$main_set), "in the main set\n")
print(map[, .N, by = group])
print(dcast(map, category ~ group, value.var = "pro_id", fun.aggregate = length))
