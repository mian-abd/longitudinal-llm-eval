# S0: every owned pair of versions in one format. Rules: notes/s0_rules.md.
#   Rscript R/build_store.R      Output: data/store/SET.rds, SET_questions.csv, SET_models.csv, SET_answers.csv.gz (local only, no question text)
# A set holds: old, new (models x questions, 0 to 1), again (kept questions asked a second time in the new set-up but unchanged form, if any),
# target (old questions that make up the wanted score), qo, qn (one row per question: id, subject, partner in the other version, change), models (name, family, date).
suppressPackageStartupMessages(library(data.table)); dir.create("data/store", showWarnings = FALSE)
long <- function(X, v) data.table(m = rep(seq_len(nrow(X)), ncol(X)), v = v, q = rep(seq_len(ncol(X)), each = nrow(X)), y = as.vector(X))[!is.na(y)]
save_set <- function(name, old, new, target, qo, qn, models) {
  stopifnot(nrow(old) == nrow(new), nrow(old) == nrow(models), ncol(old) == nrow(qo), ncol(new) == nrow(qn), !anyNA(models), old >= 0, old <= 1, new >= 0, new <= 1)
  k <- which(!is.na(qn$partner)); stopifnot(qn$partner[k] <= ncol(old))
  S <- list(name = name, old = unname(old), new = unname(new), target = target, qo = qo, qn = qn, models = models); saveRDS(S, sprintf("data/store/%s.rds", name), compress = FALSE)
  fwrite(qo, sprintf("data/store/%s_questions_old.csv", name)); fwrite(qn, sprintf("data/store/%s_questions_new.csv", name)); fwrite(models, sprintf("data/store/%s_models.csv", name))
  fwrite(rbind(long(S$old, "old"), long(S$new, "new")), sprintf("data/store/%s_answers.csv.gz", name))
  data.table(set = name, models = nrow(old), families = uniqueN(models$family), old_questions = ncol(old), target = length(target), new_questions = ncol(new), kept = uniqueN(qn$partner[k]), unchanged = sum(qn$change == "none", na.rm = TRUE), old_right = 100 * mean(old[, target]), new_right = 100 * mean(new))
}
md <- function(m, f, d) data.table(model = m, family = f, date = as.character(d))
out <- list()

# MMLU to MMLU-Pro. A subject of MMLU is given the MMLU-Pro category that most of its reused questions went to.
for (s in c("open134", "chat142")) {
  D <- readRDS(if (s == "open134") "data/derived/pair.rds" else "data/derived/template.rds"); k <- if (s == "open134") which(D$models$main_set) else seq_len(nrow(D$models)); map <- D$map
  major <- map[, .N, by = .(src_subject, category)][order(-N)][, .(category = category[1]), by = src_subject]
  major <- rbind(major, data.table(src_subject = "moral_scenarios", category = "philosophy"))            # no question of it was reused; same field as moral_disputes
  stopifnot(all(D$subject %in% major$src_subject))
  qo <- data.table(id = seq_len(ncol(D$X1)), subject = major$category[match(D$subject, major$src_subject)])
  qn <- data.table(id = D$pro$question_id, subject = D$pro$category, partner = NA_integer_, change = NA_character_); qn[map$i2, `:=`(partner = map$i1, change = c(U = "none", O = "options", P = "other")[map$group])]
  out[[s]] <- save_set(s, D$X1[k, ], D$X2[k, ], seq_len(ncol(D$X1)), qo, qn, md(D$models$model[k], D$models$family[k], D$models$hub_date[k]))
}
D <- readRDS("data/derived/modern.rds"); Q <- D$questions; J <- nrow(Q)
out$hosted42 <- save_set("hosted42", D$X1, D$X2, seq_len(J), data.table(id = Q$mmlu_row, subject = Q$category), data.table(id = as.integer(Q$pro_id), subject = Q$category, partner = seq_len(J), change = ifelse(Q$group == "U", "none", "options")), md(D$models$model, D$models$family, D$models$listed))

# LiveBench: kept questions have one shared answer, so they count for both versions but are not part of the target.
M <- fread("results/livebench_models.csv"); J <- fread("data/livebench/judgments.csv"); Q <- unique(fread("data/livebench/questions.csv")[, .(question_id, released = substr(as.character(livebench_release_date), 1, 10))], by = "question_id")
J <- J[Q, on = "question_id", nomatch = NULL][model %in% M$model][order(tstamp)][, .SD[.N], by = .(model, question_id)]
J[, part := fcase(task %in% c("LCB_generation", "coding_completion", "plot_unscrambling", "typos"), "kept", task %in% c("connections", "story_generation") & released < "2024-11-01", "removed", task %in% c("connections", "paraphrase") & released > "2024-11-01", "added")]
J <- J[!is.na(part)][, n := .N, by = question_id][n == nrow(M)]; g <- function(p) { m <- as.matrix(dcast(J[part == p], model ~ question_id, value.var = "score"), rownames = "model")[M$model, ]; stopifnot(!anyNA(m)); m }
K <- g("kept"); R <- g("removed"); A <- g("added"); tk <- unique(J[, .(question_id, task, category)]); sb <- function(X) tk$category[match(colnames(X), tk$question_id)]; nk <- ncol(K); id <- function(X) colnames(X)
out$livebench <- save_set("livebench", cbind(K, R), cbind(K, A), nk + seq_len(ncol(R)), data.table(id = c(id(K), id(R)), subject = c(sb(K), sb(R))), data.table(id = c(id(K), id(A)), subject = c(sb(K), sb(A)), partner = c(seq_len(nk), rep(NA_integer_, ncol(A))), change = c(rep("same answers", nk), rep(NA, ncol(A)))), md(M$model, M$family, M$released))

# GSM8K to GSM-Symbolic: five changed copies of each problem; original2 is the original asked again.
for (a in c("direct", "steps")) {
  d <- fread(sprintf("data/runs/pair2/%s.csv", a)); ac <- d[, .(replies = .N, no_number = mean(is.na(number)), original = mean(correct[id %like% "original1"])), by = model]; M <- fread("results/pair2_models.csv")
  u <- ac[replies == 700 & no_number <= .2 & original >= .1 & (a == "steps" | original <= .9), model]                     # with working shown, models above 90% stay in: that is the point
  d <- d[model %in% u]; d[, c("problem", "form") := tstrsplit(id, ":", fixed = TRUE)]; pr <- sort(unique(d$problem)); d[form %like% "copy", k := frank(form, ties.method = "dense"), by = .(model, problem)]
  g <- function(x) { m <- as.matrix(dcast(x, model ~ problem, value.var = "correct"), rownames = "model")[u, ]; stopifnot(!anyNA(m), colnames(m) == pr); m }
  O1 <- g(d[form == "original1"]); O2 <- g(d[form == "original2"]); C <- do.call(cbind, lapply(1:5, function(j) g(d[k == j]))); i <- match(u, M$model); np <- length(pr)
  s <- paste0("gsm_", a); out[[s]] <- save_set(s, O1, C, seq_len(np), data.table(id = pr, subject = "maths"), data.table(id = paste0(rep(pr, 5), ":copy", rep(1:5, each = np)), subject = "maths", partner = rep(seq_len(np), 5), change = "numbers"), md(u, M$family[i], M$listed[i]))
  S <- readRDS(sprintf("data/store/%s.rds", s)); S$again <- unname(O2); saveRDS(S, sprintf("data/store/%s.rds", s), compress = FALSE)
}
o <- rbindlist(out); fwrite(o[, lapply(.SD, function(v) if (is.double(v)) round(v, 1) else v)], "results/s0_sets.csv"); print(o, digits = 3)
