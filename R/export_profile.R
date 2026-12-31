# Tables for python/profile_check.py: answers of each model on the first and the second set of questions. Writes data/derived/profile/ (not in git).
src_of <- readLines("R/one_scale.R"); hell <- src_of[grep("^# HellaSwag: both", src_of):(grep("^hs <- function", src_of) - 1)]; eval(parse(text = src_of[1:(grep("^mmlu <- function", src_of) - 1)]))
give <- function(name, X, Y, f, m, cx, cy) { ok <- !is.na(colSums(X)); X <- X[, ok]; cx <- cx[ok]; ok <- !is.na(colSums(Y)); Y <- Y[, ok]; cy <- cy[ok]
  p <- file.path("data/derived/profile", name); con <- gzfile(paste0(p, "_x.csv.gz"), "w"); write.table(unname(X) * 1, con, sep = ",", row.names = FALSE, col.names = FALSE); close(con)
  con <- gzfile(paste0(p, "_y.csv.gz"), "w"); write.table(unname(Y) * 1, con, sep = ",", row.names = FALSE, col.names = FALSE); close(con)
  fwrite(data.table(model = m, maker = f), paste0(p, "_models.csv")); fwrite(data.table(set = rep(c("x", "y"), c(ncol(X), ncol(Y))), category = c(cx, cy)), paste0(p, "_items.csv")); cat(name, dim(X), ncol(Y), uniqueN(f), "\n") }
for (s in c("open134", "chat142c")) { S <- load_set(s); l <- as.character(S$models$family); f <- ifelse(l %in% names(MAKER), MAKER[l], l); m <- as.character(S$models[[1]]); N <- S$new; k <- as.character(S$qn$subject); own <- startsWith(src$src[match(S$qn$id, src$id)], "ori_mmlu")
  give(paste0("pro_", s), N[, own], N[, !own], f, m, k[own], k[!own]); set.seed(1); z <- sample(ncol(N)); a <- z[seq_len(ncol(N) %/% 2)]; b <- setdiff(z, a); give(paste0("half_", s), N[, a], N[, b], f, m, k[a], k[b])
  O <- S$old; u <- SUBJECT$subject[match(S$qo$id, SUBJECT$id)]; a <- which(u %in% STEM); b <- which(u %in% HUMANITIES); give(paste0("sci_", s), O[, a], O[, b], f, m, u[a], u[b]) }
eval(parse(text = hell), envir = globalenv()); p <- pieces(M[, A], M[, W], f, "straight"); g <- p$ok; cat("kept", sum(g), "\n")
cat_of <- function(i) if (exists("Q") && "category" %in% names(Q)) as.character(Q$category[match(colnames(M)[i], Q$id)]) else rep("all", length(i))
give("hella_aw", M[g, A], M[g, W], f[g], rownames(M)[g], cat_of(A), cat_of(W))
