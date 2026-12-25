# Exploratory (not in the frozen rules): what would each model have picked in MMLU-Pro if
# only the four original options counted? Uses the stored score of every option; nothing
# is rerun. Assumes the added options do not change the order of the others.
# Output: data/derived/rescored.rds, results/link_rescored_questions.csv
suppressPackageStartupMessages(library(data.table)); setDTthreads(8)
D <- readRDS("data/derived/pair.rds"); M <- D$models; mp <- D$map
pos <- fread("results/mmlu_pro_option_positions.csv")
k <- which(mp$pro_id %in% pos$pro_id); P <- as.matrix(pos[match(mp$pro_id[k], pro_id), .(p1, p2, p3, p4)])
Z <- matrix(NA_integer_, nrow(M), length(k)); K <- matrix(NA, nrow(M), length(k))
idx <- function(p) cbind(rep(mp$i2[k], 4), as.vector(p))
for (m in seq_len(nrow(M))) {
  b <- fread(sprintf("data/runs/mmlu_pro/%s__%s.csv.gz", gsub("/", "__", M$model[m]), M$run2[m]))
  L <- as.matrix(b[, paste0("lp_", LETTERS[1:10]), with = FALSE])
  pick <- match(b$pred, LETTERS)
  l4 <- matrix(L[idx(P)], ncol = 4); stopifnot(!anyNA(l4))
  o <- t(apply(P, 1, order)); l4s <- matrix(l4[cbind(rep(seq_len(nrow(l4)), 4), as.vector(o))], ncol = 4)
  first <- o[cbind(seq_len(nrow(o)), max.col(l4s, ties.method = "first"))]   # ties: earliest letter, as the leaderboard
  Z[m, ] <- first; K[m, ] <- pick[mp$i2[k]] == P[cbind(seq_len(nrow(P)), first)]
}
# Correct option (1 to 4) of every MMLU test question, in test order.
key <- vapply(readLines("data/items/mmlu_test.jsonl"), function(l) as.integer(jsonlite::fromJSON(l)$answer) + 1L, 0L, USE.NAMES = FALSE)
stopifnot(length(key) == 14042, key %in% 1:4); ans <- key[mp$i1[k]]
Y <- (Z == rep(ans, each = nrow(M))) * 1L
# A model that was right in full must be right among the four.
stopifnot(all(Y[D$X2[, mp$i2[k]] == 1L] == 1L))
saveRDS(list(k = k, Y = Y, pick_kept = K), "data/derived/rescored.rds")
r <- which(M$main_set)
s <- data.table(group = mp$group[k], mmlu = colMeans(D$X1[r, mp$i1[k]]), pro = colMeans(D$X2[r, mp$i2[k]]), pro_four = colMeans(Y[r, ]),
                chose_added = 1 - colMeans(K[r, ]))[, .(questions = .N, mmlu = 100 * mean(mmlu), pro = 100 * mean(pro), pro_among_original_four = 100 * mean(pro_four), chose_added_option = 100 * mean(chose_added)), by = group]
print(s, digits = 3); fwrite(s[, lapply(.SD, function(x) if (is.double(x)) round(x, 2) else x)], "results/link_rescored_questions.csv")
