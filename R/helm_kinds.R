# Does the average shift of the other kinds of question predict the shift of one kind?
#   Rscript R/helm_kinds.R check       the formulas against made-up tables with known answers
#   Rscript R/helm_kinds.R dev         the development benchmarks: a forecast and a rehearsal
#   Rscript R/helm_kinds.R dry         everything `real` does, on made-up verdicts
#   Rscript R/helm_kinds.R real        bAbI, once, after python/helm_store.py real
# Rules: notes/rules_helm.md. Everything in points (0 to 100).

LIMIT <- 2; LEVEL <- .90
YESNO <- c(6, 9, 10, 17, 18)                                 # kinds of bAbI answered by yes or no
UNSEEN <- c(5, 7, 8, 15, 16, 19)                              # whose right answer is never one of the five in the examples
root <- function(x) sqrt(pmax(x, 0))

# ---- the measure ---------------------------------------------------------------------------

# If K^2 were sq: mean and degrees of freedom of the scaled chi-square that stands for MS.
# Only the questions are a sample. v: noise of each kind, w: noise where the movement is.
at_K <- function(sq, v, w, df, a) {
  mu <- sq / a + mean(v)
  list(mean = mu, nu = 2 * mu^2 / (2 * mean(v^2) / df + 4 * sq / a * w / df))
}

# Y: questions x draws, average over models; kind, story: one value per question.
# part: questions of a kind are averaged within each part first, then over the parts.
kinds_measure <- function(Y, kind, story, part = NULL) {
  kind <- factor(kind); K <- nlevels(kind); D <- ncol(Y)
  cell <- if (is.null(part)) kind else factor(paste(kind, part))
  of <- factor(as.character(kind)[match(levels(cell), as.character(cell))], levels(kind))
  parts <- as.vector(table(of)); size <- as.vector(table(cell))
  C <- rowsum(Y, cell) / size
  M <- rowsum(C, of) / parts                                 # kinds x draws
  r <- sweep(M - rowMeans(M), 2, colMeans(M)) + mean(M)      # what kind and draw alone do not explain
  df <- (K - 1) * (D - 1); MS <- sum(r^2) / df; a <- 2 * K / (K - 1)

  e <- Y - rowMeans(Y) - (C - rowMeans(C))[as.integer(cell), , drop = FALSE]
  v <- sapply(split(seq_along(cell), cell), function(i) {    # noise of a mean; same text = one unit
    E <- rowsum(e[i, , drop = FALSE], as.character(story[i])); G <- nrow(E)
    G / (G - 1) * sum(E^2) / (D - 1) / length(i)^2
  })
  v <- as.vector(rowsum(v, of)) / parts^2
  w <- sum(r^2 * v) / sum(r^2)

  above <- function(sq) { x <- at_K(sq, v, w, df, a); pchisq(MS / x$mean * x$nu, x$nu, lower.tail = FALSE) }
  end <- function(p) if (above(0) >= p) 0 else uniroot(function(x) above(x) - p, c(0, 40 * a * MS + 100), tol = 1e-9)$root
  sq <- c(est = a * (MS - mean(v)), low = end((1 - LEVEL) / 2), high = end((1 + LEVEL) / 2))
  list(K = root(sq), squares = sq, df = df, kinds = K, names = levels(kind), n = as.vector(table(kind)), means = M,
       v = v, noise = root(a * mean(v)), share = rowSums(r^2) / sum(r^2),
       s = sqrt(2 * sum(e^2) / (sum(size - 1) * (D - 1))),
       verdict = if (sq[["low"]] > LIMIT^2) "pass" else if (sq[["high"]] < LIMIT^2) "fail" else "undecided")
}

# chance of a verdict if the true K is `true`; v: noise of the kinds' means
chance <- function(true, v, D = 3, limit = LIMIT) {
  K <- length(v); df <- (K - 1) * (D - 1); a <- 2 * K / (K - 1)
  L <- at_K(limit^2, v, mean(v), df, a); X <- at_K(true^2, v, mean(v), df, a)
  p <- function(q) pchisq(L$mean * qchisq(q, L$nu) / L$nu / X$mean * X$nu, X$nu)
  c(pass = 1 - p((1 + LEVEL) / 2), fail = p((1 - LEVEL) / 2))
}
fair <- function(v) chance(4, v)[["pass"]] >= .5 && chance(0, v)[["fail"]] >= .5

# ---- what stands beside K ------------------------------------------------------------------

pairs_of <- function(D) combn(D, 2, simplify = FALSE)
name_of <- function(t) paste(t, collapse = " and ")

# kinds x pairs of draws: shift of the kind less the average shift of the others (noise still in it)
misses <- function(M) {
  z <- sapply(pairs_of(ncol(M)), function(t) { d <- M[, t[2]] - M[, t[1]]; d - (sum(d) - d) / (length(d) - 1) })
  colnames(z) <- sapply(pairs_of(ncol(M)), name_of); z
}
# the error of leaving every kind where it was, noise taken off as in K
no_shift <- function(o) {
  z <- sapply(pairs_of(ncol(o$means)), function(t) o$means[, t[2]] - o$means[, t[1]])
  root(mean(z^2) - 2 * mean(o$v))
}
# K if the labels of the kinds are dealt anew: freely, or only among questions of like level
dealt <- function(w, classes, deals = 200) {
  g <- ceiling(rank(rowMeans(w$Y), ties.method = "first") / nrow(w$Y) * classes)
  z <- sapply(seq_len(deals), function(d) {
    set.seed(d); k <- as.character(w$kind)
    for (i in split(seq_along(k), g)) k[i] <- k[i[sample.int(length(i))]]
    kinds_measure(w$Y, k, w$story)$squares[["est"]]
  })
  root(mean(z))
}
# kinds with an example of their own in some draws only: mean with less mean without, each less its draw
own_gain <- function(M, own) {
  h <- own > 0; k <- which(rowSums(h) > 0 & rowSums(!h) > 0); r <- sweep(M, 2, colMeans(M))
  mean(sapply(k, function(i) mean(r[i, h[i, ]]) - mean(r[i, !h[i, ]])))
}
# the store names the host first; "together" served open models of four makers
maker_of <- function(m) {
  open <- c(together_bloom = "BigScience", "together_gpt-j-6b" = "EleutherAI", "together_gpt-neox-20b" = "EleutherAI",
            "together_opt-175b" = "Meta", "together_opt-66b" = "Meta", together_yalm = "Yandex")
  x <- unname(ifelse(m %in% names(open), open[m], sub("_.*", "", m))); stopifnot(x != "together"); x
}

wide <- function(d, what = "right", models = unique(d$model)) {   # average over models
  d <- d[d$model %in% models, ]
  Y <- 100 * tapply(d[[what]], list(d$question, d$draw), mean)
  q <- d[match(rownames(Y), d$question), ]
  list(Y = Y, kind = q$kind, story = q$story, answer = q$answer)
}
measure <- function(w, i = rep(TRUE, nrow(w$Y)), t = seq_len(ncol(w$Y)), part = NULL)
  kinds_measure(w$Y[i, t, drop = FALSE], w$kind[i], w$story[i], if (is.null(part)) NULL else part[i])

# ---- verdicts and every number of section 6 ------------------------------------------------

all_numbers <- function(d, own = NULL) {
  w <- wide(d); out <- NULL
  add <- function(what, o) out <<- rbind(out, data.frame(what = what, kinds = o$kinds, K = o$K[[1]], low = o$K[[2]],
                                                        high = o$K[[3]], noise = o$noise))
  one <- function(what, x) out <<- rbind(out, data.frame(what = what, kinds = length(unique(w$kind)), K = x, low = NA, high = NA, noise = NA))

  o <- measure(w); top <- o$names[which.max(o$share)]; less <- measure(w, w$kind != top)
  first <- if (!fair(o$v)) "no verdict, too noisy" else if (o$verdict == "pass" && less$verdict != "pass") "undecided" else o$verdict
  second <- NA
  add("all kinds", o); add("without the kind that moves most", less)
  if (!is.null(own)) {
    never <- rownames(own)[rowSums(own) == 0]; no <- measure(w, w$kind %in% never)
    but <- measure(w, w$kind %in% setdiff(never, no$names[which.max(no$share)]))     # the same condition as in the first part
    second <- if (first != "pass") "not judged" else if (!fair(no$v)) "no verdict, too noisy" else if (no$verdict == "pass" && but$verdict != "pass") "undecided" else no$verdict
    add("kinds that never have an example of their own", no); add("of these, without the kind that moves most", but)
    add("kinds that have one", measure(w, !w$kind %in% never))
    add("kinds whose right answer the examples never show", measure(w, w$kind %in% UNSEEN))
  }
  one("no shift at all", no_shift(o))
  for (t in pairs_of(3)) one(paste("average shift, draws", name_of(t)), mean(o$means[, t[2]] - o$means[, t[1]]))
  if (!is.null(own)) one("gain of a kind from an example of its own", own_gain(o$means, own[o$names, ]))
  for (t in pairs_of(3)) add(paste("draws", name_of(t)), measure(w, t = t))
  one("kinds dealt anew among questions of like level", dealt(w, 10))
  one("kinds dealt anew freely (checks the noise)", dealt(w, 1))
  if (!is.null(own)) {
    add("yes and no count the same", measure(w, part = ifelse(w$kind %in% YESNO, w$answer, "all")))
    add("start of the reply counts", measure(wide(d, "starts_right")))
  }
  maker <- maker_of(d$model)
  for (f in sort(unique(maker))) add(paste("without", f), measure(wide(d, models = unique(d$model[maker != f]))))

  m <- misses(o$means); at <- which(abs(m) == max(abs(m)), arr.ind = TRUE)[1, ]
  table <- data.frame(kind = o$names, questions = o$n, round(o$means, 1), round(m, 1), share = round(o$share, 3), check.names = FALSE)
  names(table)[3:8] <- c(paste("draw", 1:3), paste("miss", colnames(m)))
  if (!is.null(own)) table$own_examples <- apply(own[o$names, ], 1, paste, collapse = " ")
  list(numbers = out, table = table, o = o, less = less, first = first, second = second, top = top,
       largest = c(kind = o$names[at[1]], pair = colnames(m)[at[2]], points = round(m[at[1], at[2]], 1)))
}
say <- function(a, title) {
  cat(sprintf("%s\nK %.2f (%.2f to %.2f), questions differ by s = %.1f, noise %.2f\nchance to pass at 4: %.2f, to fail at 0: %.2f\n",
              title, a$o$K[1], a$o$K[2], a$o$K[3], a$o$s, a$o$noise, chance(4, a$o$v)[["pass"]], chance(0, a$o$v)[["fail"]]))
  cat("first part:", a$first, "| second part:", a$second, "| kind that moves most:", a$top,
      sprintf("(%.0f%% of the squares)", 100 * max(a$o$share)), "| largest miss:", paste(a$largest, collapse = ", "), "\n")
  n <- a$numbers; n[3:6] <- round(n[3:6], 2); print(n, row.names = FALSE); print(a$table, row.names = FALSE)
}

own_examples <- function() {
  x <- read.csv("results/helm_babi_kinds.csv"); o <- as.matrix(x[, 4:6]); rownames(o) <- x$kind; o
}
babi_n <- function() read.csv("results/helm_babi_kinds.csv")$questions

# made-up verdicts in the form of the store: an example of its own helps a kind, nothing else differs
made_up <- function() {
  set.seed(1); own <- own_examples(); m <- unique(read.csv("results/helm_structure.csv")$model)
  q <- data.frame(kind = rep(as.integer(rownames(own)), babi_n())); q$question <- q$story <- paste0("id", seq_len(nrow(q)))
  q$answer <- ifelse(q$kind %in% YESNO, sample(c("yes", "no"), nrow(q), TRUE), "kitchen")
  d <- merge(merge(q, data.frame(model = m)), data.frame(draw = 1:3))
  p <- plogis(rnorm(20)[d$kind] + rnorm(38)[match(d$model, m)] + .8 * (own[cbind(d$kind, d$draw)] > 0))
  d$right <- as.integer(runif(nrow(d)) < p); d$starts_right <- pmax(d$right, as.integer(runif(nrow(d)) < .05)); d
}

# ---- run -----------------------------------------------------------------------------------

if (!interactive() && sys.nframe() == 0) {
  mode <- commandArgs(TRUE)[1]
  if (identical(mode, "check")) {
    # movement scaled so that K is exactly `true` among these kinds and draws; `move` kinds carry it all
    n <- babi_n(); kind <- rep(1:20, n)
    case <- function(true, s, move, share_text, runs = 2000) {
      story <- paste(kind, ceiling(ave(kind, kind, FUN = seq_along) / share_text)); u <- unique(story)
      z <- parallel::mclapply(seq_len(runs), function(i) {
        set.seed(i); I <- matrix(0, 20, 3); I[sample(20, move), ] <- rnorm(3 * move)
        r <- sweep(I - rowMeans(I), 2, colMeans(I)) + mean(I)
        if (true > 0) r <- r * true / sqrt(2 * 20 / 19 * sum(r^2) / 38) else r <- 0 * r
        Y <- rnorm(length(kind), 50, 20) + rep(rnorm(3, 0, 5), each = length(kind)) + r[kind, ] +
          matrix(rnorm(3 * length(u), 0, s / sqrt(2)), ncol = 3)[match(story, u), ]
        o <- kinds_measure(Y, kind, story)
        c(o$squares[["est"]], o$s, o$verdict == "pass", o$verdict == "fail", o$K[["low"]] <= true, o$K[["high"]] >= true)
      }, mc.cores = 12)
      z <- do.call(rbind, z); f <- chance(true, s^2 / 2 / n)
      cat(sprintf("K %g, s %g, %2d kinds move, %g per text: mean K^2 %5.2f, s %.1f, pass %.3f (formula %.3f), fail %.3f (%.3f), covered %.3f\n",
                  true, s, move, share_text, mean(z[, 1]), mean(z[, 2]), mean(z[, 3]), f[["pass"]], mean(z[, 4]), f[["fail"]], mean(z[, 5] & z[, 6])))
    }
    cat("made-up tables, to test the formulas only\n")
    for (x in list(c(0, 15, 20, 1), c(4, 15, 20, 1), c(4, 15, 3, 1), c(2, 15, 20, 1), c(2, 15, 3, 1), c(2, 15, 1, 1), c(2, 15, 20, 2), c(2, 10, 3, 1))) do.call(case, as.list(x))
  } else if (identical(mode, "dev")) {
    n <- babi_n(); out <- NULL
    for (b in c("bbq", "lsat", "truthfulqa")) {
      w <- wide(read.csv(file.path("data/derived/helm", paste0(b, ".csv"))))
      e <- w$Y - ave(w$Y, rep(w$kind, 3), col(w$Y)); e <- e - rowMeans(e)     # one kind or four
      s <- sqrt(2 * sum(e^2) / ((nrow(e) - length(unique(w$kind))) * 2)); v <- s^2 / 2 / n
      out <- rbind(out, data.frame(benchmark = b, questions = nrow(e), s = s, pass_at_4 = chance(4, v)[["pass"]], fail_at_0 = chance(0, v)[["fail"]]))
    }
    out[3:5] <- round(out[3:5], 3); print(out, row.names = FALSE); write.csv(out, "results/helm_dev.csv", row.names = FALSE)
    d <- read.csv("data/derived/helm/bbq.csv"); a <- all_numbers(d); say(a, "BBQ, four kinds, rehearsal")
    write.csv(a$numbers, "results/helm_bbq_numbers.csv", row.names = FALSE); write.csv(a$table, "results/helm_bbq_kinds.csv", row.names = FALSE)
  } else if (mode %in% c("dry", "real")) {
    if (mode == "real") {
      stopifnot("opened before" = !file.exists("results/helm_numbers.csv")); to <- "results/helm_"
      d <- read.csv("data/derived/helm/babi.csv")
    } else { to <- "data/derived/helm/dry_"; dir.create(dirname(to), FALSE, TRUE); d <- made_up() }
    a <- all_numbers(d, own_examples())
    stopifnot(a$o$kinds == 20, a$o$df == 38, length(unique(d$model)) == 38, length(unique(maker_of(d$model))) == 11, !anyNA(a$numbers$K))
    write.csv(a$numbers, paste0(to, "numbers.csv"), row.names = FALSE)
    write.csv(a$table, paste0(to, "kinds.csv"), row.names = FALSE)
    writeLines(c(paste("first part:", a$first), paste("second part:", a$second), paste("kind that moves most:", a$top),
                 paste("largest miss:", paste(a$largest, collapse = ", "))), paste0(to, "verdict.txt"))
    say(a, if (mode == "real") "bAbI" else "MADE-UP VERDICTS, to see that the program runs")
  } else stop("check, dev, dry or real")
}
