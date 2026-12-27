# Study of revisions: the building sets (images, code, agents) in the same format as R/build_store.R, with two extra fields.
#   .venv/bin/python -I python/prep_building.py data/ext data/derived/building ; Rscript R/build_revisions.R
# Extra: qo$cluster, qn$cluster (questions that belong together and are never separated when questions are divided), change = "none" for kept questions nobody touched.
suppressPackageStartupMessages(library(data.table))
rd <- function(n) fread(sprintf("data/derived/building/%s.csv.gz", n))
save_rev <- function(name, old, new, qo, qn, models) {
  stopifnot(nrow(old) == nrow(new), nrow(old) == nrow(models), ncol(old) == nrow(qo), ncol(new) == nrow(qn), !anyNA(models$family), !anyNA(old), !anyNA(new), old >= 0, old <= 1, new >= 0, new <= 1)
  k <- which(!is.na(qn$partner)); stopifnot(!anyDuplicated(qo$id), !anyDuplicated(qn$id), qo$cluster[qn$partner[k]] == qn$cluster[k])
  S <- list(name = name, old = unname(old), new = unname(new), target = seq_len(ncol(old)), qo = qo, qn = qn, models = models); saveRDS(S, sprintf("data/store/%s.rds", name), compress = FALSE)
  data.table(set = name, models = nrow(old), families = uniqueN(models$family), old_questions = ncol(old), new_questions = ncol(new), kept = length(k), clusters = uniqueN(c(qo$cluster, qn$cluster)), old_right = 100 * mean(old), new_right = 100 * mean(new))
}
out <- list()

# CIFAR-10 to CIFAR-10.1: new pictures, none kept. Families are network designs.
O <- rd("cifar_original"); m <- setdiff(names(O), "label")
fam <- fcase(m %like% "^random_features", "random features", m %like% "^shake", "shake", m %like% "^pyramid", "pyramidnet", m %like% "^resnext", "resnext", m %like% "^resnet", "resnet", m %like% "^(wrn|wide)", "wide resnet", m %like% "^vgg", "vgg", rep(TRUE, length(m)), m)
for (v in c("v4", "v6")) { N <- rd(paste0("cifar_", v)); stopifnot(setdiff(names(N), "label") == m)
  q <- function(D, p) { id <- paste0(p, seq_len(nrow(D))); data.table(id, subject = as.character(D$label), cluster = id) }
  qn <- q(N, "new"); qn[, `:=`(partner = NA_integer_, change = NA_character_)]
  out[[v]] <- save_rev(paste0("cifar_", v), t(as.matrix(O[, ..m])), t(as.matrix(N[, ..m])), q(O, "old"), qn, data.table(model = m, family = fam, date = NA_character_)) }

# LiveCodeBench: release v5 (880 problems) to v6 (the same and 175 later ones). Families are makers. A contest is a cluster where the ID shows it.
D <- rd("livecodebench_v6"); w <- dcast(D, model ~ question_id, value.var = "share"); X <- as.matrix(w, rownames = "model"); Q <- unique(D[, .(id = question_id, kept, month, difficulty, platform)])[match(colnames(X), id)]
mk <- rownames(X); fam <- fcase(mk %like% "^Claude", "anthropic", mk %like% "^(GPT|O[1-4])", "openai", mk %like% "^Gemini", "google", mk %like% "^DeepSeek", "deepseek", mk %like% "Nemotron", "nvidia", mk %like% "^Qwen", "qwen", mk %like% "^Grok", "xai", rep(TRUE, length(mk)), mk)
Q[, cluster := fifelse(platform == "leetcode", id, sub("_[a-z0-9]+$", "", id))]
k <- which(Q$kept); a <- which(!Q$kept); qo <- Q[k, .(id, subject = difficulty, cluster, month)]; qn <- Q[c(k, a), .(id, subject = difficulty, cluster, month)]; qn[, `:=`(partner = c(seq_along(k), rep(NA_integer_, length(a))), change = c(rep("none", length(k)), rep(NA, length(a))))]
out$lcb <- save_rev("livecodebench", X[, k], X[, c(k, a)], qo, qn, data.table(model = mk, family = fam, date = NA_character_))

# SWE-bench: the full test part to Verified (500, checked by people) and to Lite (300). All new tasks are kept ones. Clusters are repositories.
D <- rd("swebench_full"); m <- setdiff(names(D), c("instance_id", "repo", "verified", "lite")); X <- t(as.matrix(D[, ..m]))
s <- sub("^[0-9]+_", "", m); fam <- fcase(s %like% "^rag", "retrieval only", s %like% "^sweagent", "swe-agent", s %like% "^amazon", "amazon", s %like% "^autocoderover", "autocoderover", rep(TRUE, length(s)), tolower(sub("[-_].*$", "", s)))
qo <- D[, .(id = instance_id, subject = repo, cluster = repo)]
for (v in c("verified", "lite")) { k <- which(as.logical(D[[v]])); qn <- qo[k]; qn[, `:=`(partner = k, change = "none")]
  out[[v]] <- save_rev(paste0("swebench_", v), X, X[, k], qo, qn, data.table(model = m, family = fam, date = substr(m, 1, 8))) }
o <- rbindlist(out); print(o, digits = 3); fwrite(o[, lapply(.SD, function(v) if (is.double(v)) round(v, 1) else v)], "results/rev_building_sets.csv")

# MMLU to MMLU-Redux, 134 open models: the stored choices graded with both keys (see R/redux_analysis.R). No new answers: "rescored".
D <- readRDS("data/derived/pair.rds"); r <- which(D$models$main_set); M <- D$models[r]; map <- fread("results/redux_map.csv"); X1 <- D$X1[r, map$row_idx + 1L]; keep <- which(map$use != ""); X2 <- X1[, keep]; re <- which(map$use[keep] == "rekeyed")
for (i in seq_along(r)) { a <- fread(sprintf("data/runs/mmlu/%s__%s.csv.gz", gsub("/", "__", M$model[i]), M$run1[i]), select = c("correct", "pred"))[map$row_idx[keep] + 1L]; stopifnot(a$correct == X2[i, ]); X2[i, re] <- as.integer(a$pred[re] == map$redux_key[keep][re]) }
qo <- data.table(id = map$row_idx, subject = as.character(D$subject[map$row_idx + 1L]), cluster = as.character(map$row_idx)); qn <- qo[keep]; qn[, `:=`(partner = keep, change = ifelse(map$use[keep] == "same", "none", "key"))]
print(save_rev("redux134", X1, X2, qo, qn, M[, .(model, family, date = as.character(hub_date))]))

# How the new answers came about, and whether anything but the questions differed between the versions.
how <- list(open134 = c("rerun", "changed"), chat142 = c("rerun", "changed"), hosted42 = c("rerun", "same"), redux134 = c("rescored", "same"), gsm_direct = c("rerun", "same"), gsm_steps = c("rerun", "same"), livebench = c("copied", "same"), livecodebench = c("copied", "same"), swebench_verified = c("copied", "same"), swebench_lite = c("copied", "same"), cifar_v4 = c("rerun", "same"), cifar_v6 = c("rerun", "same"))
for (s in names(how)) { S <- readRDS(sprintf("data/store/%s.rds", s)); S$answers <- how[[s]][1]; S$setup <- how[[s]][2]; if (s == "livebench") S$qn$change[!is.na(S$qn$partner)] <- "none"; saveRDS(S, sprintf("data/store/%s.rds", s), compress = FALSE) }
