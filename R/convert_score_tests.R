# Checks of R/convert_score.R on made-up answers with a known truth. They show that the program does what it says; they are no evidence about real models.
# Run: Rscript R/convert_score.R selftest
options(width = 160); set.seed(SEED); ok <- function(what, good) { cat(if (isTRUE(good)) "ok    " else "WRONG ", what, "\n", sep = ""); if (!isTRUE(good)) quit(status = 1) }

# made-up models: developers of 1 to 6 models, a bent relation, an error for each developer and for each model, chance in the questions. size: how much larger the errors of the old side are
made <- function(dev_later, dev_old, both = 0, size = 1, nx = 3000, ny = 3000, sd_dev = .12, sd_model = .08, shift = 0) {
  u <- paste0("d", seq_len(dev_later + dev_old - both)); side <- c(rep("later", dev_later - both), rep("both", both), rep("old", dev_old - both)); n <- sample(1:6, length(u), TRUE); n[side == "both"] <- pmax(n[side == "both"], 2)
  f <- rep(u, n); s <- rep(side, n); first <- !duplicated(f); old <- s == "old" | (s == "both" & first); k <- ifelse(old, size, 1); ability <- rnorm(length(f), .6, .6)
  y <- -.4 + .9 * ability + k * (rnorm(length(u), 0, sd_dev)[match(f, u)] + rnorm(length(f), 0, sd_model)) + shift * old
  S <- list(x = rbinom(length(f), nx, plogis(ability)), nx = nx, y = rbinom(length(f), ny, plogis(y)), ny = ny, f = f, with = rep(.3, length(f))); list(S = S, old = which(old), later = which(!old)) }
cores <- max(1L, min(10L, parallel::detectCores() - 4L))                        # draws are dealt out to the cores with fixed seeds, so the numbers do not depend on how many there are
cover <- function(n, ...) { r <- parallel::mclapply(seq_len(n), function(i) { set.seed(SEED + i); m <- made(...); v <- sum_up(m$S, m$old, m$later, 25, draws = 0L)$row; c(v$inside, v$refused, v$half, v$neighbours, v$binomial) }, mc.cores = cores)
  setNames(rowMeans(do.call(cbind, r), na.rm = TRUE), c("inside", "refused", "half", "neighbours", "binomial")) }

# the simulation of part 2 runs beside the other checks and is read at the end
job <- parallel::mcparallel(list(a1 = cover(1000, 20, 20), a2 = cover(1000, 20, 20, size = 2), a3 = cover(1000, 20, 20, shift = .3), a4 = cover(1000, 12, 12, both = 6), a5 = cover(1000, 40, 40)))

cat("1. Against a slow calculation with lm(), one model at a time\n")
m <- made(12, 6, 3); S <- m$S; C <- convert(S, m$old, m$later, 25)$rows; lx <- log((S$x + .5) / (S$nx - S$x + .5)); ly <- log((S$y + .5) / (S$ny - S$y + .5)); real <- 100 * S$y / S$ny
slow <- t(vapply(C$i, function(i) { j <- m$later[S$f[m$later] != S$f[i]]; d <- data.frame(lx = lx[j], ly = ly[j], f = S$f[j], new = real[j]); d$w <- 1 / as.vector(table(d$f)[d$f]); line <- function(z) lm(ly ~ lx, z, weights = w); to <- function(b, x) 100 / (1 + exp(-(coef(b)[[1]] + coef(b)[[2]] * x)))
  e <- unlist(lapply(unique(d$f), function(g) { z <- d[d$f == g, ]; abs(z$new - to(line(d[d$f != g, ]), z$lx)) })); g <- unlist(lapply(unique(d$f), function(g) d$f[d$f == g])); G <- length(unique(d$f)); w <- 1 / ((G + 1) * as.vector(table(g)[g]))
  h <- Inf; for (v in sort(e)) if (sum(w[e <= v]) >= .9 - 1e-9) { h <- v; break }; c(to(line(d), lx[i]), h, sqrt(mean(tapply(e^2, g, mean))) * qt(.95, G - 1)) }, numeric(3)))
ok("middle, half width and the neighbours' bar are the same", max(abs(slow - as.matrix(C[, .(middle, half, neighbours)]))) < 1e-6)
ok("no judged model's developer is in its own line", all(C$developers == vapply(C$i, function(i) uniqueN(setdiff(S$f[m$later], S$f[i])), 0L)))
T <- S; T$y[m$old] <- 0L; keep <- c("i", "developers", "middle", "half", "neighbours", "reason"); ok("new answers of old models change nothing (no leak)", identical(convert(T, m$old, m$later, 25)$rows[, ..keep], C[, ..keep]))
T <- S; one <- m$old[1]; j <- m$later[S$f[m$later] == S$f[one]]; stopifnot(length(j) > 0); T$y[j] <- 0L; ok("nor do the later models of its own developer", identical(convert(T, one, m$later, 25)$rows[, ..keep], C[C$i == one, ..keep]))

cat("3. Every refusal once\n")
m <- made(12, 3); S <- m$S; px <- S$x / S$nx; lo <- which.min(px[m$later]); i <- m$old[1:4]; S$x[i] <- c(round(S$nx * (max(px[m$later]) + .01)), round(S$nx * .29), S$x[i[3]], round(S$nx * .6)); S$x[m$later[lo]] <- round(S$nx * .26); S$with[i[3]] <- .01; S$x[i[3]] <- round(S$nx * .6)
r <- convert(S, i, m$later, 25)$rows; print(r$reason); ok("outside the range, near guessing, odd answers, and one converted", identical(r$reason, c("outside the range", "near guessing", "odd answers", "")))
ok("without a share for guessing nobody is near it", !any(convert(S, i, m$later)$rows$reason == "near guessing"))
nine <- function(n) { m <- made(n, 2); r <- convert(m$S, m$old, m$later, NULL); c(all(r$rows$reason == "too few developers"), all(is.finite(r$rows$half))) }; ok("8 later developers: refused and no interval; 9: an interval", identical(nine(8), c(TRUE, FALSE)) && identical(nine(9), c(FALSE, TRUE)))
m <- made(20, 5, sd_dev = .6); ok("a link with wide intervals is refused as a whole", convert(m$S, m$old, m$later, 25)$wide)

cat("4. The outcomes, read from the top\n")
row <- function(refused = 10, wide = FALSE, dev = 20, inside = 90) data.table(refused = refused, wide = wide, judged_developers = dev, inside = inside); two <- function(...) rbind(row(), row(...))
ok("each row of the table", outcome(two()) == "the command is offered" && outcome(two(inside = 79.9)) == "no interval is offered" && outcome(two(dev = 15, inside = 50)) == "cannot tell" && outcome(two(refused = 51, dev = 3)) == "hardly ever usable" && outcome(two(wide = TRUE)) == "hardly ever usable")
ok("80 exactly is offered, 50 exactly is not refused", outcome(two(inside = 80)) == "the command is offered" && outcome(two(refused = 50)) == "the command is offered")

cat("5. The cut and the random splits\n"); source("R/convert_data.R")
f <- c("a", "a", "b", "c", "c", "d", "e"); d <- c("2023-01", "2023-05", "2023-02", "2023-03", "2023-05", "2023-06", NA); s <- splits(data.table(developer = f, base_date = d), least = 2); print(s)
ok("largest smaller side: a, c, d later and a, b, c earlier; the model without a date is left out", s$cut[1] == "2023-05" && s$later_dev[1] == 3 && s$earlier_dev[1] == 3 && s$later_models[1] + s$earlier_models[1] == 6)
s <- splits(data.table(developer = c("a", "b", "c"), base_date = c("2023-01", "2023-02", "2023-03")), least = 1); ok("at a tie the earliest month", s$cut[1] == "2023-02" && s$smaller[1] == s$smaller[2])
m <- made(15, 14, 6); z <- replicate(200, { r <- random_split(m$S$f, m$old, m$later); a <- unique(m$S$f[r$old]); b <- unique(m$S$f[r$later]); c(length(b), length(a), length(intersect(a, b)), length(r$old) + length(r$later), anyDuplicated(c(r$old, r$later))) })
ok("random splits have the sizes of the real one", all(z[1, ] == 15 & z[2, ] == 14 & z[3, ] == 6 & z[4, ] == length(m$S$f) & z[5, ] == 0))

cat("6. From files, answers of single questions\n"); source("R/check_one_model.R")
files <- function(Q, ...) { m <- made(14, 3, nx = Q, ny = Q, ...); S <- m$S; n <- length(S$f); id <- sprintf("m%02d", seq_len(n)); hard <- rnorm(Q)
  draw <- function(k) { p <- vapply(k, function(v) uniroot(function(z) mean(plogis(z - hard)) - min(max(v / Q, .01), .99), c(-15, 15))$root, 0); t(vapply(p, function(z) rbinom(Q, 1, plogis(z - hard)), integer(Q))) }
  long <- function(M, k) data.table(model = rep(id[k], Q), question = rep(paste0("q", seq_len(Q)), each = length(k)), correct = as.integer(M)); X <- draw(S$x); Y <- draw(S$y); p <- tempfile(c("old", "new", "dev"), fileext = ".csv")
  fwrite(long(X, seq_len(n)), p[1]); fwrite(long(Y[m$later, ], m$later), p[2]); fwrite(data.table(model = id, developer = S$f), p[3]); out <- system2("Rscript", c("R/convert_score.R", p, "guess=25"), stdout = TRUE, stderr = FALSE); cat(tail(out, -1), sep = "\n")
  r <- from_tables(fread(p[1]), fread(p[2]), fread(p[3]), 25)$rows[order(model)]; r2 <- convert(state(X, Y, S$f), m$old, m$later, 25)$rows; list(lines = sum(grepl("^m[0-9]+ .*old", out)), told = sum(grepl("about", out)), n = length(m$old), same = max(abs(r$middle - r2$middle), abs(r$half - r2$half)) < 1e-9, r = r) }
z <- files(4000, sd_dev = .02, sd_model = .02); ok("one line for every model, and some are converted", z$lines == z$n && z$told > 0 && z$told == sum(z$r$reason == "")); ok("files and tables give the same interval", z$same)
z <- files(1000, sd_dev = .5); ok("with large errors every model is refused", z$lines == z$n && z$told == 0 && all(z$r$reason != "")); ok("files and tables give the same interval", z$same)
cat("2. How often the real score lies inside (1,000 made-up links each)\n")
z <- parallel::mccollect(job)[[1]]; list2env(z, environment())
print(round(rbind("old and later alike" = a1, "alike, 12 and 12, 6 on both sides" = a4, "alike, 40 and 40" = a5, "errors of old models twice as large" = a2, "old models score higher than foretold" = a3), 1))
ok("alike: 88 to 97% inside", a1["inside"] >= 88 && a1["inside"] <= 97 && a4["inside"] >= 88 && a5["inside"] >= 88 && a5["inside"] <= 94); ok("not alike: clearly less", a2["inside"] < 80 && a3["inside"] < 80)
cat("\nAll checks passed.\n")
