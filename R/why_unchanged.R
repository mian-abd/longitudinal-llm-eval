# Exploratory: why do unchanged questions link well in one set and badly in another?
#   Rscript R/why_unchanged.R      Output: results/why_unchanged.csv, results/why_unchanged_models.csv
# The new models' level is read from their answers to the unchanged questions, placed on the old models' scale.
#   set-up part:    the same new models, the same unchanged questions, answers from the new run minus answers from the old run
#   question part:  the same new models, old run, unchanged questions minus the whole old test
source("R/bridge_methods.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8); options(future.globals.maxSize = 8e9); rms <- function(x) sqrt(mean(x^2))
load_set <- function(s) {
  if (s == "42 hosted, one set-up") { D <- readRDS("data/derived/modern.rds"); J <- ncol(D$X1); u <- which(D$questions$group == "U"); return(list(X1 = D$X1, X2 = D$X2, u1 = u, u2 = u, fam = D$models$family, date = D$models$listed, m = D$models$model, edge = TRUE, tpl = rep(NA, nrow(D$X1)))) }
  dev <- s != "142 chat"; D <- readRDS(if (dev) "data/derived/pair.rds" else "data/derived/template.rds"); M <- D$models; w <- if (dev) which(M$main_set) else seq_len(nrow(M)); u <- which(D$map$group == "U")
  list(X1 = D$X1[w, ], X2 = D$X2[w, ], u1 = D$map$i1[u], u2 = D$map$i2[u], fam = M$family[w], date = M$hub_date[w], m = M$model[w], edge = FALSE, tpl = if (dev) rep(FALSE, length(w)) else M$v1_chat_template[w])
}
sets <- c("134 development", "142 chat", "42 hosted, one set-up"); E <- list(); G <- list()
for (s in sets) {
  D <- load_set(s); n <- nrow(D$X1); set.seed(20261232)
  S <- c(list(split_date(D$date, D$m)), lapply(1:100, function(i) split_families(D$fam)))
  z <- rbindlist(future_lapply(seq_along(S), function(i) { o <- S[[i]]; A <- rasch(D$X1[o, ], edge = D$edge); b <- A$b[D$u1]; k <- !is.na(b); f <- function(X, b) { ok <- !is.na(b); mean(ability(X[, ok, drop = FALSE], b[ok])) }
    whole <- f(D$X1[!o, ], A$b); u_old <- f(D$X1[!o, D$u1], b); u_new <- f(D$X2[!o, D$u2], b)
    P <- prepare(D$X1, D$X2, which(o), which(!o), D$fam, D$u1, D$u2, seq_along(D$u1), D$edge, c(10, 25)); full <- mean(P$N$theta) + P$BU - whole
    data.table(split = if (i == 1) "date" else "family", set_up = u_new - u_old, questions = u_old - whole, both = u_new - whole, link = full) }, future.seed = 1L))
  E[[s]] <- z[, lapply(.SD, function(v) c(rms(v), mean(v))), by = split][, `:=`(set = s, what = rep(c("typical size", "average"), 2))]
  G[[s]] <- data.table(set = s, model = D$m, family = D$fam, template_before = D$tpl, first = 100 * rowMeans(D$X1[, D$u1]), second = 100 * rowMeans(D$X2[, D$u2]), same = 100 * rowMeans(D$X1[, D$u1] == D$X2[, D$u2]), old_total = 100 * rowMeans(D$X1))
}
E <- rbindlist(E); G <- rbindlist(G)[, change := second - first]; rd <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 3) else v)]
setcolorder(E, c("set", "split", "what")); fwrite(rd(E), "results/why_unchanged.csv"); fwrite(rd(G), "results/why_unchanged_models.csv"); options(width = 200); print(rd(E))
cat("\nunchanged questions, percent right in the two runs\n"); print(rd(G[, .(models = .N, first = mean(first), second = mean(second), change = mean(change), spread_of_change = sd(change), same_result = mean(same)), by = .(set, template_before)]))
cat("\nlargest changes\n"); print(rd(G[order(-abs(change))][1:14]))
