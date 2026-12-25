# Q-003: does the prompt change affect 4-option and 10-option questions equally?
# Exploratory; design and decision rule in log D-022. Input: python/prompt_test.py.
# "Harder" = drop in the logit of accuracy. Intervals resample questions.
# Output: results/prompt_test.csv, results/prompt_test_accuracy.csv
suppressPackageStartupMessages(library(data.table)); set.seed(20261225)
f <- list.files("data/runs/prompt_test", "csv$", full.names = TRUE)
D <- rbindlist(lapply(f, function(x) fread(x, select = c("pro_id", "group", "prompt", "options", "correct"))[, model := sub("__", "/", sub(".csv", "", basename(x)))]))
W <- dcast(D, model + pro_id + group ~ paste0(prompt, options), value.var = "correct")
stopifnot(W[, .N, by = .(model, group)][, all(N == fifelse(group == "U", 388, 1500))], !anyNA(W[group == "O"]))
acc <- W[, lapply(.SD, function(x) round(100 * mean(x), 1)), by = .(model, group), .SDcols = c("mmlu4", "pro4", "mmlu10", "pro10")]
L <- function(x) qlogis(mean(x))
est <- function(o, u) {
  e10 <- L(o$mmlu10) - L(o$pro10); e4 <- L(o$mmlu4) - L(o$pro4); eu <- L(u$mmlu4) - L(u$pro4)
  c("Prompt change, unchanged questions (U)" = eu, "Prompt change, O in 4-option form" = e4, "Prompt change, O in 10-option form" = e10,
    "Bias: 10-option O minus U (decision rule)" = e10 - eu, "10-option minus 4-option form of O, same questions and models" = e10 - e4,
    "Going to 10 options, MMLU prompt" = L(o$mmlu4) - L(o$mmlu10), "Going to 10 options, MMLU-Pro prompt" = L(o$pro4) - L(o$pro10),
    "Leaderboard comparison: O minus U, both changes at once" = (L(o$mmlu4) - L(o$pro10)) - eu)
}
one <- function(io, iu) sapply(split(W, W$model), function(z) est(z[group == "O"][io], z[group == "U"][iu]))
E <- one(1:1500, 1:388)                                   # same questions for every model
B <- replicate(2000, { m <- one(sample(1500, replace = TRUE), sample(388, replace = TRUE)); cbind(m, mean = rowMeans(m)) })
E <- cbind(E, mean = rowMeans(E))
z <- rbindlist(lapply(colnames(E), function(m) data.table(model = m, quantity = rownames(E), estimate = E[, m],
  low = apply(B[, m, ], 1, quantile, .025), high = apply(B[, m, ], 1, quantile, .975))))
fwrite(z[, lapply(.SD, function(x) if (is.double(x)) round(x, 3) else x)], "results/prompt_test.csv"); fwrite(acc, "results/prompt_test_accuracy.csv")
print(acc); print(z, digits = 2, nrows = 60)
