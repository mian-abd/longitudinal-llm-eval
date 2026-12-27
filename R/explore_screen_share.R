# When can a strict outlier screen find the questions nobody changed? hosted42: 199 of 589 kept questions are untouched. Real answers, links between two groups of models. Exploratory (log R-069).  Rscript R/explore_screen_share.R
source("R/linking_functions.R"); source("R/link_methods.R"); suppressPackageStartupMessages({library(data.table);library(parallel)}); options(width=200)
S <- readRDS("data/store/hosted42.rds"); fam <- S$models$family; isU <- S$qn$change=="none"; J <- ncol(S$old)
go <- function(old, share=NULL, seed=1) { set.seed(seed); q <- seq_len(J); A <- rasch(S$old[old,q],edge=TRUE); N <- rasch(S$new[!old,q],edge=TRUE); gap <- mean(ability(S$old[!old,q],A$b)); d <- N$b-A$b; e <- function(k) link(A$b[k],N$b[k],"SL")[["B"]]-gap
 k <- screen_shift(d); k2 <- abs(d-median(d))/(1.4826*median(abs(d-median(d))))<=2.7; c(all=e(rep(TRUE,J)), z27=e(k2), rep1645=if(sum(k)>5) e(k) else NA, untouched=e(isU), left=mean(k), untouched_in_kept=mean(isU[k]), untouched_found=mean(k[isU])) }
date <- go(split_date(S$models$date,S$models$model)); print(round(date,2))
r <- do.call(rbind, mclapply(1:200,function(i){set.seed(i); f<-split_families(fam); go(f)},mc.cores=12)); print(round(rbind(mean=colMeans(r,na.rm=TRUE), rmse=sqrt(colMeans(r^2,na.rm=TRUE))),2))
