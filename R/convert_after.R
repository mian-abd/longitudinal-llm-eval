# Two things looked at after the run of R/convert_score.R, asked for while its results were read. They decide nothing.
#   Rscript R/convert_after.R      10 s; writes results/convert_after.csv
# 1. How often does a random deal lean as far as the real split by date? (mean error of the old models, real minus middle, developers alike)
# 2. The chat models without the two known broken runs, which are later models there and help to make the interval: is the link still too wide?
source("R/convert_score.R")
l <- fread("results/convert_links.csv")[date == "base" & which == "main" & line == "straight"]; r <- fread("results/convert_random.csv"); m <- fread("results/convert_models.csv")[date == "base"]
lean <- rbindlist(lapply(KEPT, function(n) { e <- l[link == n]$mean_error; q <- r[link == n]$mean_error; z <- m[link == n & !as.logical(inside)]
  data.table(link = n, what = c("mean error, real split", "random deals", "random deals with a mean error as large, either direction", "old models outside", "of these above the interval"), value = c(e, length(q), sum(abs(q) >= abs(e)), nrow(z), sum(z$new > z$high))) }))
o <- real_links()$chat142; d <- substr(o$info$base_date, 1, 7); cut <- l[link == "chat142"]$cut; i <- which(!is.na(d) & !o$info$broken); S <- state(o$X[i, ], o$Y[i, ], o$info$developer[i])
C <- sum_up(S, which(d[i] < cut), which(d[i] >= cut), o$info$guess[1], draws = 0L)$row
t <- rbind(lean, data.table(link = "chat142", what = c("half width", "half width without the two broken runs"), value = c(l[link == "chat142"]$half, C$half))); t[, value := round(value, 3)]; print(t); fwrite(t, "results/convert_after.csv")
