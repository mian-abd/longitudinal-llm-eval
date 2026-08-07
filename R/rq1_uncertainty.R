# RQ1: uncertainty around the misfit rates, and the model-dependence problem.
#
# WHY THIS EXISTS
#
# Every misfit percentage in Table 1 is a proportion computed from 395 models
# treated as independent respondents. They are not independent. The Open LLM
# Leaderboard pool contains base models together with their instruction-tuned,
# chat-tuned, quantised, LoRA-adapted and merged descendants, which share most
# of their weights and therefore make correlated errors. Any interval computed
# under independence is too narrow, and the sqrt(2/N) precision limit derived
# in the simulation work is optimistic for the same reason.
#
# TWO WAYS OF MEASURING THE DEPENDENCE
#
# Grouping by publishing account fails badly in both directions and is not
# used. Two better routes are computed and compared:
#
#   names        - parse each model name for base-architecture markers.
#                  Interpretable and auditable, but around 40 percent of names
#                  in this pool carry no usable marker, so it cannot stand
#                  alone. Produced by python/make_model_families.py.
#   responses    - cluster models by the similarity of their actual answers.
#                  Complete by construction, needs no naming conventions, and
#                  measures the dependence that actually matters rather than a
#                  proxy for it. This is the primary route.
#
# The response route also yields a direct effective-sample-size estimate via
# the standard design effect for a correlated mean.
#
# THREE UNCERTAINTY ESTIMATES
#
#   naive bootstrap    - resample models independently. Reported as the
#                        optimistic bound, not as the answer.
#   cluster bootstrap  - resample whole clusters, preserving within-cluster
#                        correlation. This is the honest interval.
#   deduplicated       - keep one model per cluster and refit once. Shows
#                        whether the point estimate itself moves when
#                        near-duplicate models are removed.
#
# Usage:
#   Rscript R/rq1_uncertainty.R                    # B = 200, all benchmarks
#   Rscript R/rq1_uncertainty.R 100                # B = 100
#   Rscript R/rq1_uncertainty.R 100 arc truthfulqa # named benchmarks

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
  library(future)
  library(future.apply)
})

PERSON_METHOD <- "MAP"

# Height at which the correlation dendrogram is cut. 0.15 on a distance scale
# of 1 - correlation groups models whose responses agree at r > 0.85, which is
# far above what unrelated models of similar overall accuracy reach.
CLUSTER_CUT_HEIGHT <- 0.15

arguments <- commandArgs(
  trailingOnly = TRUE
)

n_bootstrap <- if (
  length(arguments) >= 1
) {
  as.integer(
    arguments[[1]]
  )
} else {
  200L
}

all_benchmarks <- c(
  "arc",
  "gsm8k",
  "winogrande",
  "truthfulqa"
)

requested_benchmarks <- if (
  length(arguments) >= 2
) {
  tolower(
    arguments[-1]
  )
} else {
  all_benchmarks
}

for (output_directory in c("results", "notes")) {
  dir.create(
    output_directory,
    recursive = TRUE,
    showWarnings = FALSE
  )
}

# ------------------------------------------------------------
# 1. DEPENDENCE STRUCTURE FROM RESPONSES
# ------------------------------------------------------------

load_matrix <- function(
  benchmark_name
) {
  benchmark_table <- fread(
    file.path(
      "csv",
      paste0(
        benchmark_name,
        ".csv"
      )
    ),
    showProgress = FALSE
  )

  model_names <- benchmark_table[[1]]

  response_matrix <- as.matrix(
    benchmark_table[
      ,
      -1,
      with = FALSE
    ]
  )

  storage.mode(response_matrix) <- "double"

  rownames(response_matrix) <- make.unique(
    as.character(
      model_names
    )
  )

  item_totals <- colSums(
    response_matrix
  )

  response_matrix[
    ,
    item_totals > 0 & item_totals < nrow(response_matrix),
    drop = FALSE
  ]
}

# Pooled dependence structure. Using every benchmark at once gives a single
# clustering that applies throughout, rather than a different partition of the
# models for each table row.
cat(
  "\nBuilding the model dependence structure from responses...\n"
)

pooled_matrix <- do.call(
  cbind,
  lapply(
    all_benchmarks,
    load_matrix
  )
)

cat(
  "Pooled matrix:",
  nrow(pooled_matrix),
  "models x",
  ncol(pooled_matrix),
  "items\n"
)

model_correlation <- cor(
  t(pooled_matrix)
)

off_diagonal <- model_correlation[
  lower.tri(
    model_correlation
  )
]

mean_correlation <- mean(
  off_diagonal
)

n_models <- nrow(
  pooled_matrix
)

# Design effect for the mean of N equicorrelated observations. This is the
# factor by which the variance is inflated relative to independence, so the
# effective sample size is N divided by it.
design_effect <- 1 + (n_models - 1) * mean_correlation

effective_n <- n_models / design_effect

cat(
  sprintf(
    "Mean pairwise response correlation: %.4f\n",
    mean_correlation
  )
)

cat(
  sprintf(
    "Design effect: %.2f | effective sample size: %.1f of %d models\n",
    design_effect,
    effective_n,
    n_models
  )
)

clustering <- hclust(
  as.dist(
    1 - model_correlation
  ),
  method = "average"
)

response_cluster <- cutree(
  clustering,
  h = CLUSTER_CUT_HEIGHT
)

cat(
  "Response-similarity clusters at height",
  CLUSTER_CUT_HEIGHT,
  ":",
  length(
    unique(
      response_cluster
    )
  ),
  "\n"
)

# Name-parsed families, for comparison and interpretability.
families_path <- file.path(
  "results",
  "model_families.csv"
)

name_family <- if (
  file.exists(families_path)
) {
  family_table <- fread(
    families_path
  )

  setNames(
    family_table$family,
    family_table$model
  )[
    rownames(pooled_matrix)
  ]
} else {
  cat(
    "Note: results/model_families.csv not found; name families skipped.\n"
  )

  rep(
    NA_character_,
    n_models
  )
}

dependence <- data.table(
  model = rownames(
    pooled_matrix
  ),
  response_cluster = response_cluster,
  name_family = name_family,
  mean_correlation_to_others = rowMeans(
    model_correlation
  ) - 1 / n_models
)

fwrite(
  dependence,
  file.path(
    "results",
    "rq1_model_dependence.csv"
  )
)

dependence_summary <- data.table(
  n_models = n_models,
  mean_pairwise_correlation = mean_correlation,
  design_effect = design_effect,
  effective_n = effective_n,
  n_response_clusters = length(
    unique(
      response_cluster
    )
  ),
  n_name_families = length(
    unique(
      na.omit(
        name_family
      )
    )
  ),
  cluster_cut_height = CLUSTER_CUT_HEIGHT
)

fwrite(
  dependence_summary,
  file.path(
    "results",
    "rq1_dependence_summary.csv"
  )
)

rm(model_correlation, pooled_matrix)
invisible(gc())

# ------------------------------------------------------------
# 2. FLAG RATES FOR ONE RESAMPLE
# ------------------------------------------------------------

flag_rates_for <- function(
  response_matrix,
  person_method
) {
  # Screening is reapplied because a resample can make an item constant.
  item_totals <- colSums(
    response_matrix
  )

  response_matrix <- response_matrix[
    ,
    item_totals > 0 & item_totals < nrow(response_matrix),
    drop = FALSE
  ]

  if (ncol(response_matrix) < 10) {
    return(NULL)
  }

  fitted_model <- mirt(
    data = response_matrix,
    model = 1,
    itemtype = "Rasch",
    SE = FALSE,
    verbose = FALSE
  )

  if (extract.mirt(fitted_model, "iterations") <= 1) {
    return(NULL)
  }

  item_fit <- suppressWarnings(
    as.data.table(
      itemfit(
        fitted_model,
        fit_stats = "infit",
        method = person_method
      )
    )
  )

  item_fit <- item_fit[
    is.finite(infit) & is.finite(outfit)
  ]

  if (nrow(item_fit) < 10) {
    return(NULL)
  }

  data.table(
    n_items = nrow(
      item_fit
    ),
    pct_broad = 100 * mean(
      item_fit$infit <= 0.5 | item_fit$infit >= 1.5
      |
      item_fit$outfit <= 0.5 | item_fit$outfit >= 1.5
    ),
    pct_strict = 100 * mean(
      item_fit$infit < 0.8 | item_fit$infit > 1.2
      |
      item_fit$outfit < 0.8 | item_fit$outfit > 1.2
    )
  )
}

# ------------------------------------------------------------
# 3. BOOTSTRAP
# ------------------------------------------------------------

available_cores <- future::availableCores()

worker_count <- min(
  8L,
  max(
    1L,
    as.integer(
      available_cores
    ) - 1L
  )
)

cat(
  "\nBootstrap resamples:",
  n_bootstrap,
  "| workers:",
  worker_count,
  "\n"
)

future::plan(
  future::multisession,
  workers = worker_count
)

on.exit(
  future::plan(
    future::sequential
  ),
  add = TRUE
)

run_bootstrap <- function(
  response_matrix,
  scheme,
  cluster_of_model,
  n_bootstrap,
  base_seed
) {
  n_models <- nrow(
    response_matrix
  )

  cluster_ids <- unique(
    cluster_of_model
  )

  results <- future_lapply(
    seq_len(
      n_bootstrap
    ),
    function(replicate_index) {
      set.seed(
        base_seed + replicate_index
      )

      selected_rows <- if (
        scheme == "naive"
      ) {
        sample(
          n_models,
          n_models,
          replace = TRUE
        )
      } else {
        chosen_clusters <- sample(
          cluster_ids,
          length(
            cluster_ids
          ),
          replace = TRUE
        )

        unlist(
          lapply(
            chosen_clusters,
            function(cluster_id) {
              which(
                cluster_of_model == cluster_id
              )
            }
          )
        )
      }

      tryCatch(
        flag_rates_for(
          response_matrix[
            selected_rows,
            ,
            drop = FALSE
          ],
          PERSON_METHOD
        ),
        error = function(error_condition) {
          NULL
        }
      )
    },
    future.seed = TRUE
  )

  rbindlist(
    Filter(
      Negate(
        is.null
      ),
      results
    )
  )
}

percentile_interval <- function(
  values
) {
  if (length(values) < 10) {
    return(
      c(
        NA_real_,
        NA_real_
      )
    )
  }

  unname(
    quantile(
      values,
      c(0.025, 0.975),
      names = FALSE
    )
  )
}

summary_rows <- list()

for (benchmark_name in requested_benchmarks) {
  cat(
    "\n================================================\n"
  )

  cat(
    toupper(benchmark_name),
    "\n"
  )

  cat(
    "================================================\n"
  )

  response_matrix <- load_matrix(
    benchmark_name
  )

  cluster_of_model <- response_cluster[
    rownames(
      response_matrix
    )
  ]

  observed <- flag_rates_for(
    response_matrix,
    PERSON_METHOD
  )

  cat(
    sprintf(
      "observed: broad %.1f%%  strict %.1f%%\n",
      observed$pct_broad,
      observed$pct_strict
    )
  )

  started <- Sys.time()

  naive <- run_bootstrap(
    response_matrix,
    "naive",
    cluster_of_model,
    n_bootstrap,
    base_seed = 100000L
  )

  clustered <- run_bootstrap(
    response_matrix,
    "cluster",
    cluster_of_model,
    n_bootstrap,
    base_seed = 200000L
  )

  # Deduplicated: one representative per cluster, chosen by name order so the
  # choice cannot depend on how well a model performs.
  representative_rows <- vapply(
    unique(
      cluster_of_model
    ),
    function(cluster_id) {
      members <- which(
        cluster_of_model == cluster_id
      )

      members[
        order(
          rownames(response_matrix)[members]
        )
      ][
        1
      ]
    },
    integer(1)
  )

  deduplicated <- tryCatch(
    flag_rates_for(
      response_matrix[
        representative_rows,
        ,
        drop = FALSE
      ],
      PERSON_METHOD
    ),
    error = function(error_condition) {
      NULL
    }
  )

  naive_broad <- percentile_interval(
    naive$pct_broad
  )

  naive_strict <- percentile_interval(
    naive$pct_strict
  )

  cluster_broad <- percentile_interval(
    clustered$pct_broad
  )

  cluster_strict <- percentile_interval(
    clustered$pct_strict
  )

  summary_rows[[benchmark_name]] <- data.table(
    benchmark = benchmark_name,
    n_models = nrow(
      response_matrix
    ),
    n_clusters = length(
      unique(
        cluster_of_model
      )
    ),
    observed_broad = observed$pct_broad,
    observed_strict = observed$pct_strict,
    naive_broad_lower = naive_broad[[1]],
    naive_broad_upper = naive_broad[[2]],
    naive_strict_lower = naive_strict[[1]],
    naive_strict_upper = naive_strict[[2]],
    cluster_broad_lower = cluster_broad[[1]],
    cluster_broad_upper = cluster_broad[[2]],
    cluster_strict_lower = cluster_strict[[1]],
    cluster_strict_upper = cluster_strict[[2]],
    dedup_broad = if (is.null(deduplicated)) NA_real_ else deduplicated$pct_broad,
    dedup_strict = if (is.null(deduplicated)) NA_real_ else deduplicated$pct_strict,
    n_naive_ok = nrow(
      naive
    ),
    n_cluster_ok = nrow(
      clustered
    )
  )

  cat(
    sprintf(
      "naive   95%% CI (strict): %.1f to %.1f  (width %.1f)\n",
      naive_strict[[1]],
      naive_strict[[2]],
      naive_strict[[2]] - naive_strict[[1]]
    )
  )

  cat(
    sprintf(
      "cluster 95%% CI (strict): %.1f to %.1f  (width %.1f)\n",
      cluster_strict[[1]],
      cluster_strict[[2]],
      cluster_strict[[2]] - cluster_strict[[1]]
    )
  )

  if (!is.null(deduplicated)) {
    cat(
      sprintf(
        "deduplicated to %d models: strict %.1f%% (shift of %+.1f points)\n",
        length(representative_rows),
        deduplicated$pct_strict,
        deduplicated$pct_strict - observed$pct_strict
      )
    )
  }

  cat(
    sprintf(
      "elapsed: %.1f minutes\n",
      as.numeric(
        difftime(
          Sys.time(),
          started,
          units = "mins"
        )
      )
    )
  )

  rm(response_matrix)
  invisible(gc())
}

uncertainty_table <- rbindlist(
  summary_rows,
  fill = TRUE
)

fwrite(
  uncertainty_table,
  file.path(
    "results",
    "rq1_misfit_table_ci.csv"
  )
)

cat(
  "\n================ UNCERTAINTY SUMMARY ================\n\n"
)

print(
  uncertainty_table[
    ,
    .(
      benchmark,
      strict = round(
        observed_strict,
        1
      ),
      naive_CI = paste0(
        round(naive_strict_lower, 1),
        "-",
        round(naive_strict_upper, 1)
      ),
      cluster_CI = paste0(
        round(cluster_strict_lower, 1),
        "-",
        round(cluster_strict_upper, 1)
      ),
      widening = round(
        (cluster_strict_upper - cluster_strict_lower)
        /
        (naive_strict_upper - naive_strict_lower),
        2
      ),
      dedup = round(
        dedup_strict,
        1
      )
    )
  ]
)

cat(
  "\nwidening = cluster interval width divided by naive interval width.",
  "\nA value above 1 is the cost of pretending the models were independent.\n"
)

cat(
  "\nPASS: uncertainty analysis completed.\n"
)
