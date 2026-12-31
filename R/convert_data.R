# The four links of notes/rules_convert.md as tables. Nothing is computed on them here. Used by R/convert_score.R; run from the repository root:
#   Rscript R/convert_data.R      prints sizes, dates and developer counts only, never a score or an error
# four_links() gives for each link: X (old side) and Y (new side), 0/1, models in rows; info: model, developer, base_date, page_date, sure (is the base date sure?), kind of model, broken (known broken run), guess.
# base_date and page_date come from results/convert_dates.csv (public model pages and announcements; for MMBench both are the release month of the vision-language model itself).
suppressPackageStartupMessages(library(data.table))
source("R/revision_measures.R"); source("R/single_model_miss.R")
key <- function(z) tolower(gsub("__", "/", z)); blank <- function(z) fifelse(is.na(z) | z == "", NA_character_, as.character(z))
DATES <- "results/convert_dates.csv"; GUESS <- c(mmbench = 20, hellaswag = 25, open134 = 25, chat142 = 25)   # share of right answers by guessing, in percent

four_links <- function() {
  D <- fread(DATES, colClasses = "character")[, model := key(model)]; out <- list()
  # MMBench: identical questions against added ones, English, one run; the 134 models of the test (as in R/mmbench.R)
  x <- readLines("R/mmbench.R"); e <- new.env(); assign("mode", "real", e); eval(parse(text = x[grep("^Q <- fread", x):(grep("^# ---- groups of models against each other", x) - 1)]), e)
  E <- evalq({ d <- strong_enough(usable(), M$EN$new); list(X = pick(M$EN$new, d$model, ids("identical")), Y = pick(M$EN$new, d$model, ids("added")), d = d) }, e)
  out$mmbench <- list(X = E$X, Y = E$Y, info = data.table(model = E$d$model, developer = E$d$maker, kind = NA_character_, broken = FALSE))
  # HellaSwag: ActivityNet against WikiHow, one run; the 357 models with at least 35% on ActivityNet; the test itself judged 355 of them (R/hellaswag.R)
  Q <- fread("results/hellaswag_questions.csv"); w <- fread("results/hellaswag_models.csv", na.strings = NULL); z <- dcast(fread("data/derived/hellaswag/real.csv.gz"), model ~ id, value.var = "right")
  M <- as.matrix(z[, -1]); rownames(M) <- z$model; M <- M[, as.character(Q$id)]; a <- Q$source == "activitynet"; M <- M[rowMeans(M[, a]) >= .35, ]; w <- w[match(rownames(M), model)]
  out$hellaswag <- list(X = M[, a], Y = M[, !a], info = data.table(model = w$model, developer = w$maker, kind = w$kind, broken = FALSE))
  # MMLU to MMLU-Pro, whole scores. chat142, not chat142c: the two known broken runs have to be in
  g <- readLines("R/mmlu_groups.R"); eval(parse(text = g[grepl("^MAKER <- ", g)]))
  for (s in c("open134", "chat142")) { S <- load_set(s); l <- as.character(S$models$family); m <- as.character(S$models[[1]])
    out[[s]] <- list(X = S$old, Y = S$new, info = data.table(model = m, developer = unname(ifelse(l %in% names(MAKER), MAKER[l], l)), kind = l, broken = m %in% COLLAPSED)) }
  out <- Map(function(o, n) { i <- match(key(o$info$model), D$model); stopifnot(!anyNA(i)); o$info[, `:=`(base_date = blank(D$base_date[i]), page_date = blank(D$page_date[i]), sure = D$sure[i], guess = GUESS[[n]])]; o }, out, names(out))
  lapply(out, function(o) { stopifnot(nrow(o$X) == nrow(o$info), nrow(o$Y) == nrow(o$info), !anyNA(o$info$developer), !anyNA(o$X), !anyNA(o$Y), all(o$X %in% 0:1), all(o$Y %in% 0:1)); o }) }

# the cut rule (rules, section 4): the month with the largest smaller side, counted in developers, with at least 10 later ones; at a tie the earliest month.
# date: YYYY-MM or longer; models without a date are left out. All possible months come back, the chosen one first.
splits <- function(info, date = info$base_date, least = 10) { i <- !is.na(date); d <- substr(date[i], 1, 7); f <- info$developer[i]
  r <- rbindlist(lapply(sort(unique(d))[-1], function(k) data.table(cut = k, later_models = sum(d >= k), later_dev = uniqueN(f[d >= k]), earlier_models = sum(d < k), earlier_dev = uniqueN(f[d < k]))))
  r[, smaller := pmin(later_dev, earlier_dev)]; r[later_dev >= least][order(-smaller, cut)] }

if (sys.nframe() == 0L) { L <- four_links(); for (n in names(L)) { o <- L[[n]]; i <- o$info
  cat(sprintf("\n%s: %d models of %d developers, %d old and %d new questions, %d with a base date (%d developers), %d broken\n", n, nrow(i), uniqueN(i$developer), ncol(o$X), ncol(o$Y), sum(!is.na(i$base_date)), uniqueN(i[!is.na(base_date), developer]), sum(i$broken)))
  cat("by release of the base model\n"); print(head(splits(i), 3)); if (!identical(i$base_date, i$page_date)) { cat("by date of the page\n"); print(head(splits(i, i$page_date), 3)) } }
  cat("\nBroken runs:\n"); print(L$chat142$info[(broken), .(model, developer, base_date, page_date)]) }
