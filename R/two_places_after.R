# After the opening, exploratory: plain shares of right answers at both places, for every model used. Reads data/derived/places/{real.csv.gz,form.csv}, results/places_models_out.csv.
#   Rscript R/two_places_after.R      Output: results/places_shares.csv
library(data.table)
a <- fread("data/derived/places/real.csv.gz", colClasses = "character"); bits <- function(s) as.integer(charToRaw(s)) == 49L
w <- dcast(a, arm + model ~ side, value.var = "answers")
w <- w[, { x <- bits(from); y <- bits(to); .(first = 100 * mean(x), second = 100 * mean(y), change = 100 * (mean(y) - mean(x)), answers_changed = 100 * mean(x != y)) }, .(arm, model)]
f <- fread("data/derived/places/form.csv")[arm == "G" & side == "to", .(arm, model, without_ending = 100 * (1 - form))]
m <- fread("results/places_models_out.csv")[, .(arm, model, maker, scored, above_forecast = -miss_straight)]
w <- f[m[w, on = c("arm", "model")], on = c("arm", "model")][order(arm, -change), .(arm, model, maker, first, second, change, answers_changed, scored, above_forecast, without_ending)]
fwrite(w[, lapply(.SD, function(v) if (is.numeric(v)) round(v, 2) else v)], "results/places_shares.csv")
print(w[, .(models = .N, median_change = median(abs(change)), within_1.1 = sum(abs(change) < 1.15), answers_changed = median(answers_changed)), arm])
print(w[scored == TRUE, .(scored = .N, within_0.4 = sum(abs(above_forecast) < .4), largest = max(abs(above_forecast))), arm])
