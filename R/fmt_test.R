# The test of notes/rules_format_frozen.md: how much of the movement of single models between prompts is left when every call they wrote is read?
#   Rscript R/fmt_test.R dev     nine models of August 2025 (development; writes to data/derived/fmt only)
#   Rscript R/fmt_test.R dry     random verdicts in the shape of November 2025 (the same)
#   Rscript R/fmt_test.R real    November and December 2025, once: results/fmt_verdicts.csv (saved first), fmt_tests.csv, fmt_models_movement.csv, fmt_prompts.csv, fmt_links.csv
suppressPackageStartupMessages(library(data.table)); options(width = 200); mode <- commandArgs(TRUE)[1]; stopifnot(mode %in% c("dev", "dry", "real"))
out <- if (mode == "real") "results/fmt_" else sprintf("data/derived/fmt/%s_", mode); READ <- c("official", "unread", "A", "B"); LIMIT <- .5; FLOOR <- 1; CANNOT <- .25
if (mode == "real") stopifnot("opened before: results/fmt_verdicts.csv exists" = !file.exists("results/fmt_verdicts.csv"), "run python/fmt_store.py real first" = all(file.exists("data/store/fmt_nov.csv", "data/store/fmt_dec.csv")),
  "the rules do not allow it: python/fmt_store.py guard" = system2(".venv/bin/python", c("python/fmt_store.py", "guard")) == 0, "a store is not the one that python/fmt_store.py wrote" = with(read.csv("results/fmt_stores.csv"), all(tools::sha256sum(file) == sha256)))
enter <- function(name) {                                                                           # models x prompts x sets of questions with the same tools: sums of right answers (in points) for each reading
  D <- fread(sprintf("data/store/fmt_%s.csv", name)); m <- unique(D$model); p <- unique(D[, .(prompt, form)]); setkey(D, tools); n <- D[model == m[1] & prompt == p$prompt[1], .N, keyby = tools]$N
  D[, `:=`(i = match(model, m), j = match(prompt, p$prompt), k = match(tools, sort(unique(tools))))]; stopifnot(nrow(D) == length(m) * nrow(p) * sum(n), uniqueN(D[, .(model, prompt, question)]) == nrow(D))
  S <- lapply(setNames(nm = READ), function(r) { a <- array(0, c(length(m), nrow(p), length(n))); x <- D[, .(v = 100 * sum(get(r))), by = .(i, j, k)]; a[cbind(x$i, x$j, x$k)] <- x$v; a })
  u <- D[, .(x = mean(read == 0)), by = .(model, form)][, .(x = max(x)), by = model]
  list(S = S, n = n, models = m, family = D[, .(f = family[1]), by = model]$f, prompts = p$prompt, form = p$form, writes = u$x[match(m, u$model)] <= CANNOT, D = D)      # writes: the maintainers' reader finds a call in at least three quarters of the model's replies, in every form
}
movement <- function(A, n) {                                                                        # variance of each model's movement between the prompts in A beyond the average movement, noise of the questions taken off (sets of questions as units); its mean over models is the variance component model x prompt
  M <- dim(A)[1]; C <- dim(A)[2]; a <- A; mc <- apply(A, c(1, 3), mean); cg <- apply(A, c(2, 3), mean); g <- colMeans(mc)
  for (j in seq_len(C)) a[, j, ] <- A[, j, ] - mc - rep(cg[j, ], each = M) + rep(g, each = M)
  rowSums(rowSums(a, dims = 2)^2 - rowSums(a^2, dims = 2)) / (sum(n)^2 - sum(n^2)) * M / ((M - 1) * (C - 1))
}
root <- function(v) sqrt(pmax(v, 0))
sets <- function(form, scope) if (scope == "within") split(seq_along(form), form) else if (scope == "all") list(all = seq_along(form)) else if (scope == "three forms") sets(replace(form, form == "concise_xml", NA), "within") else setNames(list(which(form == scope)), scope)
sizes <- function(A, n, P) { w <- lengths(P) - 1; root(Reduce(`+`, Map(function(ix, w) w * movement(A[, ix, , drop = FALSE], n), P, w)) / sum(w)) }      # one number for each model, in points
lift <- function(O, X, n, P) {                                                                      # the control: every model gets as many verdicts changed as reading X changes, but spread evenly over its wrong (and right) answers within each set of prompts. Only sums are needed
  for (ix in P) { up <- attr(X, "up")[, ix, , drop = FALSE]; dn <- attr(X, "down")[, ix, , drop = FALSE]; o <- rowSums(O[, ix, , drop = FALSE]); w <- 100 * sum(n) * length(ix) - o; O[, ix, ] <- O[, ix, , drop = FALSE] * (1 - rowSums(up) / pmax(w, 1) - rowSums(dn) / pmax(o, 1)) }
  O
}
changes <- function(name, Z) { D <- fread(sprintf("data/store/fmt_%s.csv", name)); D[, `:=`(i = match(model, Z$models), j = match(prompt, Z$prompts), k = match(tools, sort(unique(tools))))]      # wrong made right, right made wrong
  for (r in READ[-1]) for (s in c("up", "down")) { x <- D[, .(v = 100 * sum(if (s == "up") get(r) > official else get(r) < official)), by = .(i, j, k)]; a <- array(0, dim(Z$S[[r]])); a[cbind(x$i, x$j, x$k)] <- x$v; attr(Z$S[[r]], s) <- a }; Z }
take <- function(Z, m = TRUE, g = TRUE) { Z$S <- lapply(Z$S, function(a) { b <- a[m, , g, drop = FALSE]; for (s in c("up", "down")) if (!is.null(attr(a, s))) attr(b, s) <- attr(a, s)[m, , g, drop = FALSE]; b }); Z$n <- Z$n[g]; Z$family <- Z$family[m]; Z$models <- Z$models[m]; Z$writes <- Z$writes[m]; Z }
numbers <- function(Z, scope, r) { P <- sets(Z$form, scope); o <- sizes(Z$S$official, Z$n, P); x <- sizes(Z$S[[r]], Z$n, P); l <- sizes(lift(Z$S$official, Z$S[[r]], Z$n, P), Z$n, P)
  c(official = mean(o), left = mean(x), control = mean(l), halved = LIMIT * mean(o) - mean(x), better = mean(l) - mean(x)) }
test <- function(Z, scope, r) {                                                                     # estimates with 90% intervals: families of models and sets of questions left out one at a time
  e <- numbers(Z, scope, r); f <- unique(Z$family); J <- sapply(f, function(x) numbers(take(Z, m = Z$family != x), scope, r)); G <- do.call(cbind, parallel::mclapply(seq_along(Z$n), function(k) numbers(take(Z, g = -k), scope, r), mc.cores = 8))
  v <- function(J) (ncol(J) - 1) / ncol(J) * rowSums((J - rowMeans(J))^2); s <- table(Z$family); df <- sum(s)^2 / sum(s^2) - 1; se <- sqrt(v(J) + v(G)); q <- qt(.95, df)
  data.table(scope = scope, reader = r, what = names(e), estimate = e, se_families = sqrt(v(J)), se_questions = sqrt(v(G)), df = df, low = e - q * se, high = e + q * se)
}
verdict <- function(x) { g <- function(w, c) x[what == w][[c]]; if (g("official", "low") <= FLOOR) "not eligible" else if (g("halved", "low") > 0 && g("better", "low") > 0) "pass" else if (g("halved", "high") < 0) "fail" else "undecided" }
nothing <- function(Z, deals = 200) {                                                               # S within one form when nothing moves: every model's verdicts on a question dealt anew over the prompts of the form. Not 0, because S is a mean of roots cut at 0
  P <- sets(Z$form, "within"); D <- Z$D[order(i, question, form, j), c("i", "j", "k", "question", "form", READ), with = FALSE]; cell <- D[, .GRP, by = .(i, question, form)]$GRP; cell <- rep(seq_along(cell), D[, .N, by = .(i, question, form)]$N); at <- D$i + dim(Z$S[[1]])[1] * (D$j - 1 + dim(Z$S[[1]])[2] * (D$k - 1)); size <- dim(Z$S[[1]])
  e <- parallel::mclapply(seq_len(deals), function(d) { set.seed(2900 + d); o <- order(cell, runif(length(cell))); vapply(READ, function(r) { a <- array(0, size); x <- rowsum(100 * D[[r]][o], at); a[as.integer(rownames(x))] <- x; mean(sizes(a, Z$n, P)) }, 0) }, mc.cores = 8)
  data.table(reader = READ, nothing_moves = rowMeans(do.call(cbind, e)))
}
links <- function(Z) {                                                                              # a model's score under one prompt from its score under another of the same form, by a line fitted on the other families
  f <- unique(Z$family); out <- list()
  for (r in READ) { S <- rowSums(Z$S[[r]], dims = 2) / sum(Z$n)
    for (ix in split(seq_along(Z$form), Z$form)) for (a in ix) for (b in setdiff(ix, a)) { e <- numeric(nrow(S))
      for (h in f) { t <- Z$family != h; B <- cov(S[t, a], S[t, b]) / var(S[t, a]); e[!t] <- S[!t, b] - mean(S[t, b]) - B * (S[!t, a] - mean(S[t, a])) }
      out[[length(out) + 1]] <- data.table(reader = r, form = Z$form[a], error2 = mean(e^2), same2 = mean((S[, b] - S[, a])^2), spread = sd(S[, b])) } }
  rbindlist(out)
}
show <- function(x) x[, lapply(.SD, function(v) if (is.double(v)) round(v, 2) else v)]
ORDER <- list(F1 = c("all", "B"), F2 = c("within", "B"), F3 = c("within", "A"))                      # fixed order: the next test is judged only if the one before has passed
run <- function(name, decide) {                                                                     # decide: "yes", "shown" (development: in brackets) or "no" (December)
  Z <- changes(name, enter(name)); cat("\n====", name, length(Z$models), "models,", length(Z$prompts), "prompts,", sum(Z$n), "questions in", length(Z$n), "sets of tools\n"); V <- NULL
  R <- lapply(ORDER, function(o) test(Z, o[1], o[2]))
  if (decide != "no") { V <- data.table(run = name, test = names(ORDER), scope = vapply(ORDER, `[`, "", 1), reader = vapply(ORDER, `[`, "", 2), verdict = vapply(R, verdict, ""))
    if (decide == "yes") { open <- TRUE; for (i in 1:3) { if (!open) V$verdict[i] <- "not judged"; open <- open && V$verdict[i] == "pass" }; fwrite(V, paste0(out, "verdicts.csv")) } else { V[, verdict := paste0("(", verdict, ")")]; fwrite(V, paste0(out, "verdicts.csv")) }; print(V) }
  B <- list(test(Z, "three forms", "B"), test(Z, "three forms", "A"), test(Z, "all", "A"), test(Z, "within", "unread"), test(Z, "all", "unread")); F <- unlist(lapply(c("B", "A"), function(r) lapply(unique(Z$form), function(f) test(Z, f, r))), recursive = FALSE)
  T <- rbindlist(c(R, B, F))[, `:=`(run = name, models = "all")]; cat("models that can write every form:", sum(Z$writes), " not:", Z$models[!Z$writes], "\n")
  if (sum(Z$writes) > 2 && uniqueN(Z$family[Z$writes]) > 2 && any(!Z$writes)) { G <- take(Z, m = Z$writes); T <- rbind(T, rbindlist(lapply(c(ORDER, list(c("all", "A"), c("within", "unread"))), function(o) test(G, o[1], o[2])))[, `:=`(run = name, models = "can write every form")]) }
  print(show(dcast(T, models + scope + reader ~ what, value.var = "estimate")[, .(models, scope, reader, official, left, control)])); print(show(T[scope %in% c("within", "all", "three forms") & what %in% c("official", "halved", "better")]))
  P <- sets(Z$form, "within"); Q <- sets(Z$form, "all"); M <- data.table(run = name, model = Z$models, family = Z$family, writes_every_form = Z$writes); for (r in READ) { M[, paste0("within_", r) := sizes(Z$S[[r]], Z$n, P)]; M[, paste0("all_", r) := sizes(Z$S[[r]], Z$n, Q)] }
  W <- rbindlist(lapply(READ, function(r) data.table(run = name, prompt = Z$prompts, form = Z$form, reader = r, average = colMeans(rowSums(Z$S[[r]], dims = 2)) / sum(Z$n)))); W <- dcast(W, run + prompt + form ~ reader, value.var = "average")
  L <- links(Z)[, .(typical_error_line = sqrt(mean(error2)), typical_error_same_score = sqrt(mean(same2)), spread_of_models = mean(spread)), by = .(reader)][, run := name][nothing(Z), on = "reader"]; print(show(L))
  C <- rbindlist(lapply(c("within", "all"), function(s) rbindlist(lapply(READ, function(r) { v <- Reduce(`+`, Map(function(ix, w) w * movement(Z$S[[r]][, ix, , drop = FALSE], Z$n), sets(Z$form, s), lengths(sets(Z$form, s)) - 1)) / sum(lengths(sets(Z$form, s)) - 1); data.table(run = name, scope = s, reader = r, variance = mean(v), largest_model = max(v) / sum(v)) })))); print(show(C))
  list(V = V, T = T, M = M, W = W, L = L, C = C)
}
A <- if (mode == "real") list(run("nov", "yes"), run("dec", "no")) else list(run(mode, "shown")); put <- function(k, f) fwrite(rbindlist(lapply(A, `[[`, k)), paste0(out, f, ".csv")); put("T", "tests"); put("M", "models_movement"); put("W", "prompts"); put("L", "links"); put("C", "variance")
