# What the outcome table of notes/rules_convert.md can show. MADE-UP errors on the real lists of models, developers, dates and old scores; no real new answer is used.
#   Rscript R/convert_power.R      about half a minute; writes results/convert_power.csv
# Errors are normal, once independent and once with half of their variance shared by the models of a developer (column shared), around a straight line on logits, set so that the line of the other
# developers misses a later model by the typical errors published before (2.4 points on MMBench, 2.1 on HellaSwag).
source("R/convert_score.R"); L <- real_links()[KEPT]; SPREAD <- c(mmbench = 2.33, hellaswag = 2.06); REPS <- 1000L; cores <- max(1L, min(10L, parallel::detectCores() - 4L))
P <- lapply(setNames(KEPT, KEPT), function(n) { o <- L[[n]]; i <- which(!is.na(o$info$base_date)); d <- substr(o$info$base_date[i], 1, 7); S <- state(o$X[i, ], o$X[i, ], o$info$developer[i]); S$y <- NULL; S$ny <- ncol(o$Y)      # new answers are replaced below
  k <- cuts(o$info, o$info$base_date)[["main"]]; list(S = S, old = which(d < k), later = which(d >= k), guess = o$info$guess[1], sd = SPREAD[[n]]) })
rm(L)
one <- function(p, size, shift, shared) { S <- p$S; u <- unique(S$f); old <- seq_along(S$f) %in% p$old; e <- sqrt(shared) * rnorm(length(u))[match(S$f, u)] + sqrt(1 - shared) * rnorm(length(S$f))
  S$y <- S$ny * pmin(pmax(100 * plogis(qlogis((S$x + .5) / (S$nx + 1)) - .4) + p$sd * e * ifelse(old, size, 1) + shift * old, 1), 99) / 100; r <- sum_up(S, p$old, p$later, p$guess, draws = 0L)$row; c(r$inside, r$wide, r$refused, r$judged_developers) }
many <- function(size, shift = 0, shared = 0) { r <- parallel::mclapply(seq_len(REPS), function(k) { set.seed(SEED + k); vapply(KEPT, function(n) one(P[[n]], size, if (n == "mmbench") shift else 0, shared), numeric(4)) }, mc.cores = cores); a <- simplify2array(r)
  pc <- function(v) round(100 * mean(v), 1); data.table(shared = shared, size = size, shift_mmbench = shift, inside_mmbench = round(mean(a[1, 1, ]), 1), inside_hellaswag = round(mean(a[1, 2, ]), 1), under80_mmbench = pc(a[1, 1, ] < 80), under80_hellaswag = pc(a[1, 2, ] < 80),
    under80_either = pc(a[1, 1, ] < 80 | a[1, 2, ] < 80), wide_mmbench = pc(a[2, 1, ]), wide_hellaswag = pc(a[2, 2, ]), refused_mmbench = round(mean(a[3, 1, ]), 1), refused_hellaswag = round(mean(a[3, 2, ]), 1)) }
t <- rbindlist(lapply(c(0, .5), function(h) rbind(many(1, 0, h), many(1.5, 0, h), many(2, 0, h), many(1, 1.9, h)))); options(width = 200); print(t); fwrite(t, "results/convert_power.csv")
