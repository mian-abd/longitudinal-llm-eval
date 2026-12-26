# Exploratory checks on the second pair, direct mode: is the shift real, what causes it, how
# much does the link error depend on choices? None of this is in the frozen rules.
# Needs data/runs/pair2/direct.csv and sizes.csv. Output: results/pair2_checks_direct.csv
source("R/linking_functions.R"); suppressPackageStartupMessages(library(future.apply)); plan(multicore, workers = 8)
source("R/link_methods.R")
d <- fread("data/runs/pair2/direct.csv"); u <- fread("results/pair2_accuracy_direct.csv")[used == TRUE]
d <- merge(d[model %in% u$model], fread("data/runs/pair2/sizes.csv"), by = "id")
d[, c("problem", "form") := tstrsplit(id, ":", fixed = TRUE)]; d[, copy := form %like% "copy"]
ids <- unique(d[, .(id, problem, form, copy, gold, largest)]); pr <- sort(unique(ids$problem)); J <- 100
X <- as.matrix(dcast(d, model ~ id, value.var = "correct")[, -1]); stopifnot(!anyNA(X)); mod <- sort(u$model); fam <- u$family[match(mod, u$model)]
o1 <- match(paste0(pr, ":original1"), colnames(X)); o2 <- match(paste0(pr, ":original2"), colnames(X))
ci <- t(sapply(pr, function(p) which(colnames(X) %in% ids[problem == p & copy == TRUE, id])))      # problems x 5
S <- ids[match(colnames(X), id)]; la <- log10(pmax(abs(S$gold), 1)); lq <- log10(pmax(S$largest, 1)); len <- length

# 1. Shift from one logistic model: model + problem + copy (+ size of the numbers). A problem nobody
#    solved in any form says nothing about the shift and drops out by itself.
shift_glm <- function(m, p, size, ncut = Inf) {              # m, p: resampled models and problems
  cols <- unlist(lapply(p, function(j) c(o1[j], ci[j, ]))); pj <- rep(seq_along(p), each = 6); cp <- rep(c(0, 1, 1, 1, 1, 1), len(p))
  ts <- tapply(colSums(X[m, cols, drop = FALSE]), pj, sum); keep <- pj %in% which(ts > 0 & ts < 6 * len(m)); cols <- cols[keep]; cp <- cp[keep]; pj <- match(pj[keep], unique(pj[keep]))
  y <- X[m, cols, drop = FALSE]; a <- qlogis(pmin(pmax(rowMeans(y), .005), .995)); b <- rep(0, max(pj))
  Z <- cbind(copy = cp, if (size) cbind(la[cols], lq[cols])); g <- rep(0, ncol(Z)); w <- rep(c(1), len(cols)); w[cp == 1] <- .2
  for (it in 1:300) {                                        # Newton steps, one block at a time; copies weigh 1/5 each
    e <- function() plogis(outer(a, b[pj] + drop(Z %*% g), "+")); P <- e()
    da <- drop((y - P) %*% w) / drop((P * (1 - P)) %*% w); a <- a + pmax(pmin(da, 1), -1); P <- e()
    r <- colSums(y - P) * w; h <- colSums(P * (1 - P)) * w
    ZZ <- cbind(diag(max(pj))[pj, ], Z); H <- crossprod(ZZ, h * ZZ); diag(H) <- diag(H) + 1e-8; st <- drop(solve(H, crossprod(ZZ, r)))
    st <- pmax(pmin(st, 1), -1); k <- max(pj); b <- b + st[1:k]; g <- g + st[-(1:k)]
    if (max(abs(da), abs(st)) < 1e-5) break
  }
  -g
}
fs <- unique(fam); set.seed(20261225)
draw <- function(i) list(m = unlist(lapply(sample(fs, replace = TRUE), function(f) which(fam == f))), p = sample(J, replace = TRUE))
boot <- function(f, N = 400) { B <- do.call(rbind, future_lapply(seq_len(N), function(i) { z <- draw(i); tryCatch(f(z$m, z$p), error = function(e) NA) }, future.seed = 20261225L)); apply(B, 2, quantile, c(.025, .975), na.rm = TRUE) }
out <- list(); add <- function(q, v, r = c(NA, NA)) out[[len(out) + 1]] <<- data.table(check = q, estimate = v, low = r[1], high = r[2])
all <- seq_along(mod)
a1 <- shift_glm(all, 1:J, FALSE); r1 <- boot(function(m, p) shift_glm(m, p, FALSE)); add("shift, one logistic model", a1[1], r1[, 1])
a2 <- shift_glm(all, 1:J, TRUE); r2 <- boot(function(m, p) shift_glm(m, p, TRUE)); add("shift, same number size", a2[1], r2[, 1])
add("extra difficulty, answer 10 times larger", a2[2], r2[, 2]); add("extra difficulty, largest number 10 times larger", a2[3], r2[, 3])

# 2. Link error on the date split under other choices
date <- u$listed[match(mod, u$model)]
link1 <- function(keep, p = 1:J, edge = TRUE, how = "SL", w0 = rep(1, len(keep)), split = NULL, form = ci) {
  old <- if (is.null(split)) which(split_date(date[keep], mod[keep])) else split; new <- setdiff(seq_along(keep), old); Y <- X[keep, ]
  A <- rasch(Y[old, o1[p]], edge = edge); cc <- form[p, , drop = FALSE]; N <- rasch(Y[new, as.vector(cc)], edge = edge)
  bn <- rowMeans(matrix(N$b, len(p)), na.rm = !edge); k <- !is.na(bn) & !is.na(A$b)
  t <- ability(Y[new, o1[p]], A$b); e <- link(A$b[k], bn[k], how)[["B"]] - mean(t)
  pred <- function(z) 100 * mean(plogis(outer(t + z, A$b, "-")), na.rm = TRUE)
  to <- ability(Y[old, as.vector(cc)], N$b); r <- mean(A$theta - to) - mean(t); c(error = e, points = pred(e) - pred(0), rerun_all = r, rerun_points = pred(r) - pred(0), gap = mean(t), anchors = sum(k))
}
cut <- d[, mean(finish == "length"), by = model]; few <- which(mod %in% cut[V1 <= .05, model])
one <- which(!duplicated(fam[order(date)])); cases <- list("main" = link1(all), "without models often cut off" = link1(few),
  "without never-solved questions" = link1(all, edge = FALSE), "Haebara" = link1(all, how = "HB"), "mean-mean" = link1(all, how = "MM"),
  "problems at least 3 models solve in both forms" = link1(all, which(colSums(X[, o1]) >= 3 & rowSums(matrix(colSums(X)[ci], J)) >= 3)),
  "no-change link" = link1(all, form = matrix(o2)))
nl <- rowMeans(matrix(la[ci], J)) - la[o1]; ml <- rowMeans(matrix(lq[ci], J)) - lq[o1]
q <- which(nl <= median(nl)); cases[["half of problems whose answers grew least"]] <- link1(all, q); cases[["half whose answers grew most"]] <- link1(all, setdiff(1:J, q))
L <- rbindlist(lapply(names(cases), function(n) data.table(check = paste("link:", n), t(cases[[n]])))); print(L, digits = 3)
E1 <- L[, .(check, estimate = error, low = NA_real_, high = NA_real_)]
E2 <- L[1:2, .(check = paste(check, "(points)"), estimate = points, low = NA_real_, high = NA_real_)]; E3 <- L[1, .(check = c("rerun of all older models", "rerun of all older models (points)"), estimate = c(rerun_all, rerun_points), low = NA_real_, high = NA_real_)]

# 3. Does the change hit weaker models harder? Drop in logits per logit of ability, all models together.
#    Noise in the original score pushes this slope up, so a negative slope is not produced by noise.
hit <- function(m, p, form = ci) { Y <- X[m, ]; f <- rasch(cbind(Y[, o1[p]], Y[, as.vector(ci[p, ])]), edge = TRUE)
  b <- f$b[seq_along(p)]; a <- ability(Y[, o1[p]], b); k <- ability(Y[, as.vector(form[p, , drop = FALSE])], rep(b, ncol(form))); c(slope = unname(coef(lm(a - k ~ a))[2]), sd_o = sd(a), sd_c = sd(k)) }
h <- hit(all, 1:J); rh <- boot(function(m, p) hit(m, p)); add("drop per logit of ability", h[[1]], rh[, 1])
add("same, second asking of the originals (should be 0)", hit(all, 1:J, matrix(o2))[[1]])
R <- rbind(rbindlist(out), E1, E2, E3)[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)]
fwrite(R, "results/pair2_checks_direct.csv"); print(R)
