# How firm is "ten reruns keep the group average within 2.5 points" when other families of models had come?
# Whole families are drawn again with replacement, and the error of the frozen recipe (E10: ten models spread over scores and
# families, 300 questions, equal ranks) is measured anew in every resample. Exploratory: written after the test was opened.
#   Rscript R/rerun_families.R [RESAMPLES]      Output: results/rerun_families.csv      (about a minute)
# copies = "together": a family drawn twice stays on one side of a division (harsh: few families are left to divide);
# copies = "apart": its copies count as two families (kind: the same models can stand on both sides). The truth lies between.
source("R/bridge_methods.R"); library(parallel); rms <- function(x) sqrt(mean(x^2))
B <- commandArgs(TRUE); B <- if (length(B)) as.integer(B[1]) else 2000L; LIMIT <- 2.5; RNGkind("L'Ecuyer-CMRG")
halves <- function(f) { u <- unique(f); for (a in 1:300) { o <- f %in% u[runif(length(u)) < .5]; if (mean(o) >= .4 && mean(o) <= .6) return(which(o)) }; integer(0) }   # split_families, but it gives up

# Error of the group average for one division: o = places of the old models.
one <- function(S, w, fam, o) {
  n <- setdiff(seq_along(w), o); if (length(o) < 10 || length(n) < 5) return(NA_real_)
  i <- pick_models(10, "families", S$s1[w[o]], fam[o]); j <- sample(ncol(S$X2), 300)
  t <- 100 * rowMeans(S$X2[w[o][i], j]); v <- 100 * rowMeans(S$X2[w[n], j])
  mean(equipercentile(v, t, S$s1[w[o][i]])) - mean(S$s1[w[n]])
}
typical <- function(S, w, fam, id, dates = 30, families = 60) {
  d <- which(split_date(S$date[w], id)); a <- replicate(dates, one(S, w, fam, d)); b <- replicate(families, one(S, w, fam, halves(fam)))
  c(date = rms(a), family = if (mean(is.na(b)) > .5) NA_real_ else rms(b[!is.na(b)]))
}
again <- function(S, copies) {
  g <- sample(unique(S$fam), replace = TRUE); q <- lapply(g, function(f) which(S$fam == f)); k <- rep(seq_along(g), lengths(q)); w <- unlist(q)
  typical(S, w, if (copies == "together") S$fam[w] else paste(S$fam[w], k), paste(S$name[w], k))
}
load_set <- function(set) {
  D <- readRDS(if (set == "hosted42") "data/derived/modern.rds" else "data/derived/template.rds"); M <- as.data.frame(D$models)
  # chat140: without the two broken runs (11.2 and 11.6 on MMLU-Pro after 80 and 63 on MMLU)
  w <- if (set == "chat140") which(M$mmlu_pro > 12) else seq_len(nrow(M)); X2 <- D$X2[w, ]
  list(s1 = 100 * rowMeans(D$X1[w, ]), X2 = matrix(as.numeric(X2), nrow(X2)), fam = as.character(M$family[w]), name = M$model[w], date = if (set == "hosted42") M$listed[w] else M$hub_date[w])
}
R <- rbindlist(lapply(c("chat142", "chat140", "hosted42"), function(set) {
  S <- load_set(set); set.seed(20261230); m <- seq_along(S$fam); seen <- typical(S, m, S$fam, S$name, 400, 1000)
  rbindlist(lapply(c("together", "apart"), function(copies) {
    set.seed(20261230); r <- do.call(rbind, mclapply(seq_len(B), function(b) tryCatch(again(S, copies), error = function(e) c(date = NA_real_, family = NA_real_)), mc.cores = 10))
    rbindlist(lapply(colnames(r), function(s) { x <- r[!is.na(r[, s]), s]; data.table(set, models = length(m), families = uniqueN(S$fam), copies, split = s, resamples = length(x), as_observed = seen[[s]],
      median = median(x), low = quantile(x, .025), high = quantile(x, .975), share_above_limit = mean(x > LIMIT)) }))
  }))
}))
for (v in names(R)) if (is.double(R[[v]])) set(R, j = v, value = round(R[[v]], 3))
fwrite(R, "results/rerun_families.csv"); print(R)
