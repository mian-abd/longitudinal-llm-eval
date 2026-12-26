# Planning evidence for plan v4: the same number of rerun answers, bought in different patterns. Development and already opened data; exploratory.
# Few old models x many questions (our recipe) against many old models x few scattered questions. Link: one shift, or shift and slope, by logistic regression with the known scales.
# Rscript R/plan_bridge.R   Output: results/plan_bridge.csv
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(parallel)); rms <- function(x) sqrt(mean(x^2)); G <- readRDS("data/derived/modern.rds"); P <- readRDS("data/derived/pair.rds"); T <- readRDS("data/derived/template.rds")
dcol <- function(m) as.character(m[[intersect(c("date", "listed", "created", "released", "submitted"), names(m))[1]]]); mk <- function(D) { k <- rowMeans(D$X1) >= .35; list(X1 = D$X1[k, ], X2 = D$X2[k, ], fam = D$models$family[k], d = dcol(D$models)[k], nm = D$models$model[k]) }
S <- list("134 open models" = mk(P), "142 chat models" = mk(T), "42 hosted models" = list(X1 = G$X1, X2 = G$X2, fam = G$models$family, d = G$models$listed, nm = G$models$model))
one <- function(s, split, seed) { set.seed(seed); n <- nrow(s$X1); o <- if (split == "date") { q <- order(if (length(s$d)) s$d else seq_len(n), s$nm); seq_len(n) %in% q[seq_len(n %/% 2)] } else split_families(s$fam); old <- which(o); new <- which(!o)
  A <- rasch(s$X1[old, ], edge = TRUE); N <- rasch(s$X2[new, ], edge = TRUE); s1 <- 100 * rowMeans(s$X1); tb <- table(A$b); bu <- as.numeric(names(tb)); bm <- as.numeric(tb) / ncol(s$X1); curve <- function(t) 100 * drop(plogis(outer(t, bu, "-")) %*% bm)
  J <- ncol(s$X2); real <- s1[new]; out <- list()
  for (Q in c(100, 300, 1000, 3000)) for (k in c(3, 10, 30, 999)) { kk <- min(k, length(old)); q <- Q / kk; if (q > J || q < 1 || (k == 999 && length(old) <= 30)) next; i <- if (kk == length(old)) seq_along(old) else pick_models(kk, "families", s1[old], s$fam[old])
    for (pat in c("same questions", "scattered")) { js <- if (pat == "same questions") rep(list(sample(J, round(q))), kk) else lapply(seq_len(kk), function(z) sample(J, max(1, floor(q) + (runif(1) < q %% 1))))
      m <- rep(i, lengths(js)); j <- unlist(js); y <- s$X2[cbind(old[m], j)]; th <- A$theta[m]; bn <- N$b[j]
      g <- suppressWarnings(glm(y ~ 1 + offset(th - bn), family = binomial)); B <- -coef(g)[[1]]; e1 <- mean(curve(N$theta + B)) - mean(real); e1m <- rms(curve(N$theta + B) - real)
      out[[length(out) + 1]] <- data.table(answers = Q, models_rerun = if (k == 999) "all old" else as.character(k), pattern = pat, group = e1, one_model = e1m) } }
  rbindlist(out)[, `:=`(split = split)] }
g <- CJ(set = names(S), split = c("date", "family"), seed = 1:60); g <- g[sample(.N)]
R <- mclapply(seq_len(nrow(g)), function(i) one(S[[g$set[i]]], g$split[i], g$seed[i])[, set := g$set[i]], mc.cores = 8L, mc.preschedule = FALSE); bad <- !vapply(R, is.data.table, TRUE); cat("failed:", sum(bad), if (any(bad)) as.character(R[bad][[1]]), "\n"); R <- rbindlist(R[!bad])
Z <- R[, .(group_error = round(rms(group), 2), one_model_error = round(rms(one_model), 1)), by = .(set, split, answers, models_rerun, pattern)][order(set, split, answers, as.integer(factor(models_rerun, c("3", "10", "30", "all old"))), pattern)]
fwrite(Z, "results/plan_bridge.csv"); options(width = 200); print(dcast(Z, set + split + answers ~ pattern + factor(models_rerun, c("3", "10", "30", "all old")), value.var = "group_error"))
