# The typical miss for one model (R/single_model_miss.R) on every set that was open before MMBench: exploratory, the ground for the prediction in notes/rules_mmbench.md.
#   Rscript R/single_models.R        20 seconds. Writes results/single_models.csv
source("R/revision_measures.R"); source("R/single_model_miss.R"); suppressPackageStartupMessages(library(parallel)); RNGkind("L'Ecuyer-CMRG"); set.seed(20261230)
sets <- c("open134", "chat142c", "hosted42", "redux134", "livebench", "livecodebench", "swebench_verified", "swebench_lite", "cifar_v4", "cifar_v6", "gsm_direct", "gsm_steps", paste0("bfcl_", c("b0", "b1", "b2", "b2_control", "b3", "b4", "b4_control", "b5", "b6")))
one <- function(s) {
  S <- load_set(s); f <- as.character(S$models$family); p <- S$qn$partner; kept <- !is.na(p); how <- label(S)
  O <- S$old; colnames(O) <- paste0("old", seq_len(ncol(O))); N <- S$new; colnames(N) <- paste0("new", seq_len(ncol(N)))
  co <- clus(S$qo); cn <- clus(S$qn); if (is.null(S$qn$cluster)) cn <- paste0("new", cn); cn[kept] <- co[p[kept]]; all <- unique(c(co, cn))
  q <- rbind(data.table(id = colnames(O), part = "old", category = as.character(S$qo$subject), unit = match(co, all)), data.table(id = colnames(N), part = "new", category = as.character(S$qn$subject), unit = match(cn, all)))
  same <- which(kept & how == "untouched"); same_old <- p[same]; removed <- setdiff(seq_len(ncol(O)), p); added <- which(!kept); changed <- which(kept & how != "untouched")
  go <- function(what, X, Y, wx = rep(1, ncol(X))) if (min(ncol(X), ncol(Y)) >= 50 && !identical(unname(X), unname(Y))) cbind(data.table(set = s, setup = S$setup, answers = S$answers, from_to = what), K_of(X, Y, f, wx = wx, questions = q)$row)
  # the identical questions weighted to the subjects of the target; subjects that no identical question has are left out of the target
  weighted <- function(what, Z, a, b, subject) { ka <- as.character(subject[a]); kb <- as.character(subject[b]); if (length(unique(ka)) < 2 || length(b) < 50) return(NULL); b <- b[kb %in% ka]; w <- as.vector(table(factor(kb, unique(ka)))[ka] / table(ka)[ka]); u <- w > 0
    if (sum(u) < 50) return(NULL); go(what, Z[, a[u], drop = FALSE], Z[, b, drop = FALSE], w[u] / mean(w[u])) }
  rbind(weighted("identical weighted to subjects of added", N, same, added, S$qn$subject), weighted("identical weighted to subjects of removed", O, same_old, removed, S$qo$subject), go("identical to added, new version", N[, same, drop = FALSE], N[, added, drop = FALSE]), go("identical to removed, old version", O[, same_old, drop = FALSE], O[, removed, drop = FALSE]),
        go("identical to changed, new version", N[, same, drop = FALSE], N[, changed, drop = FALSE]), if (S$answers == "rerun") go("identical, old to new version", O[, same_old, drop = FALSE], N[, same, drop = FALSE]), go("whole score, old to new version", O, N)) }
R <- rbindlist(mclapply(sets, one, mc.cores = 10, mc.set.seed = TRUE)); R[, verdict := sapply(seq_len(.N), function(i) if (noise[i] >= miss[i]) "not above noise" else verdict(R[i]))]
num <- names(which(sapply(R, is.double))); R[, (num) := lapply(.SD, round, 2), .SDcols = num]; fwrite(R, "results/single_models.csv"); options(width = 220); print(R[order(from_to), !c("mean_miss", "answers")], nrows = 100)
