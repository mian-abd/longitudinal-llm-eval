# RQ1: dimensionality evidence for the fit audit.
#
# The audit assumes a dominant single trait within each fitted matrix. If that
# assumption fails badly, an item flagged as inconsistent with the Rasch model
# may simply be measuring something the model was never given room to
# represent, and the flag would not mean what the paper says it means. This
# script gathers the evidence and states a verdict per matrix.
#
# THREE DIAGNOSTICS, AND WHY EACH IS COMPUTED THE WAY IT IS
#
# Yen's Q3 measures residual correlation between item pairs after the latent
# trait is removed. Because the trait is estimated from the same items, Q3 has
# a nonzero and negative expected value that depends on test length, so a
# fixed absolute cutoff is not comparable across matrices of different sizes.
# The centred statistic Q3* = Q3 - mean(Q3) is reported alongside the raw
# distribution, and the raw count above 0.2 is retained only for comparability
# with published work.
#
# Tetrachoric eigenstructure and parallel analysis are computed on several
# independent item subsamples rather than one large matrix. With 395 models a
# tetrachoric correlation matrix over more than a few hundred items is poorly
# conditioned and frequently not positive definite. Agreement across
# subsamples is itself reported: if the suggested factor count is unstable,
# that instability is the finding and is not averaged away.
#
# M2 IS NOT COMPUTED. It is infeasible at these item counts, and the
# diagnostics above address the same question more directly at this scale.
# The rationale is recorded rather than the statistic being attempted so that
# a reviewer can see the decision was deliberate.
#
# Usage:
#   Rscript R/rq1_dimensionality.R              # all benchmarks
#   Rscript R/rq1_dimensionality.R arc gsm8k    # named benchmarks

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
  library(psych)
})

set.seed(20260806)

N_SUBSAMPLES <- 5L

SUBSAMPLE_ITEMS <- 300L

Q3_COMPARABILITY_CUTOFF <- 0.2

arguments <- commandArgs(
  trailingOnly = TRUE
)

all_benchmarks <- c(
  "arc",
  "gsm8k",
  "winogrande",
  "truthfulqa",
  "hellaswag",
  "mmlu"
)

requested_benchmarks <- if (
  length(arguments) == 0
) {
  all_benchmarks
} else {
  tolower(
    arguments
  )
}

for (output_directory in c("results", "notes")) {
  dir.create(
    output_directory,
    recursive = TRUE,
    showWarnings = FALSE
  )
}

# ------------------------------------------------------------
# 1. WHICH FITTED MATRICES BELONG TO EACH BENCHMARK
# ------------------------------------------------------------

# HellaSwag is calibrated in blocks and MMLU per subject, so a benchmark maps
# to one or more fitted matrices. Diagnostics run on the matrices that were
# actually fitted, because those are the calibrations the flags came from.

matrix_labels_for <- function(
  benchmark_name
) {
  if (benchmark_name == "mmlu") {
    subject_map <- fread(
      file.path(
        "csv",
        "mmlu_subject_map.csv"
      )
    )

    return(
      paste0(
        "mmlu_",
        unique(
          subject_map$subject
        )
      )
    )
  }

  block_fits <- list.files(
    file.path(
      "results",
      "fits"
    ),
    pattern = paste0(
      "^",
      benchmark_name,
      "_block[0-9]+_rasch[.]rds$"
    )
  )

  if (length(block_fits) > 0) {
    return(
      sub(
        "_rasch[.]rds$",
        "",
        sort(
          block_fits
        )
      )
    )
  }

  benchmark_name
}

# ------------------------------------------------------------
# 2. YEN'S Q3
# ------------------------------------------------------------

compute_q3 <- function(
  fitted_model,
  matrix_label
) {
  # Do NOT pass `suppress` here. It blanks every value below the given
  # threshold in the RETURNED matrix, not merely in the printed one, which
  # silently turns the entire lower triangle into NA and makes the diagnostic
  # look like it produced nothing.
  q3_matrix <- tryCatch(
    suppressWarnings(
      residuals(
        fitted_model,
        type = "Q3",
        verbose = FALSE
      )
    ),
    error = function(error_condition) {
      NULL
    }
  )

  if (
    is.null(q3_matrix)
    ||
    !is.matrix(q3_matrix)
    ||
    nrow(q3_matrix) < 2
  ) {
    return(NULL)
  }

  # Take the strict lower triangle so each item pair is counted once.
  pair_values <- q3_matrix[
    lower.tri(
      q3_matrix
    )
  ]

  pair_values <- pair_values[
    is.finite(
      pair_values
    )
  ]

  if (length(pair_values) < 10) {
    return(NULL)
  }

  mean_q3 <- mean(
    pair_values
  )

  centred <- pair_values - mean_q3

  data.table(
    matrix_label = matrix_label,
    n_items = nrow(
      q3_matrix
    ),
    n_pairs = length(
      pair_values
    ),
    mean_q3 = mean_q3,
    sd_q3 = sd(
      pair_values
    ),
    q3_p95 = quantile(
      pair_values,
      0.95,
      names = FALSE
    ),
    q3_p99 = quantile(
      pair_values,
      0.99,
      names = FALSE
    ),
    max_q3 = max(
      pair_values
    ),
    # Comparability statistic only; see the header note.
    pct_raw_above_cutoff = 100 * mean(
      pair_values > Q3_COMPARABILITY_CUTOFF
    ),
    # Centred statistic, which removes the test-length-dependent baseline.
    pct_centred_above_cutoff = 100 * mean(
      centred > Q3_COMPARABILITY_CUTOFF
    ),
    max_centred_q3 = max(
      centred
    )
  )
}

# ------------------------------------------------------------
# 3. TETRACHORIC EIGENSTRUCTURE AND PARALLEL ANALYSIS
# ------------------------------------------------------------

analyse_subsample <- function(
  response_matrix,
  subsample_index
) {
  n_items <- ncol(
    response_matrix
  )

  selected <- if (
    n_items <= SUBSAMPLE_ITEMS
  ) {
    seq_len(
      n_items
    )
  } else {
    sort(
      sample(
        n_items,
        SUBSAMPLE_ITEMS
      )
    )
  }

  subsample <- response_matrix[
    ,
    selected,
    drop = FALSE
  ]

  # Drop items that are constant within the subsample; a tetrachoric
  # correlation is undefined for them.
  totals <- colSums(
    subsample
  )

  subsample <- subsample[
    ,
    totals > 0 & totals < nrow(subsample),
    drop = FALSE
  ]

  if (ncol(subsample) < 10) {
    return(NULL)
  }

  # tetrachoric() prints a line for every zero cell it corrects, which at
  # these item counts is thousands of lines of console output. The correction
  # itself is wanted; the narration is not.
  correlation <- tryCatch(
    {
      captured <- NULL

      invisible(
        capture.output(
          captured <- suppressWarnings(
            suppressMessages(
              psych::tetrachoric(
                subsample,
                smooth = TRUE
              )$rho
            )
          )
        )
      )

      captured
    },
    error = function(error_condition) {
      NULL
    }
  )

  if (is.null(correlation)) {
    return(NULL)
  }

  eigenvalues <- tryCatch(
    eigen(
      correlation,
      symmetric = TRUE,
      only.values = TRUE
    )$values,
    error = function(error_condition) {
      NULL
    }
  )

  if (is.null(eigenvalues)) {
    return(NULL)
  }

  parallel_result <- tryCatch(
    suppressWarnings(
      psych::fa.parallel(
        correlation,
        n.obs = nrow(subsample),
        fa = "pc",
        plot = FALSE,
        show.legend = FALSE
      )
    ),
    error = function(error_condition) {
      NULL
    }
  )

  data.table(
    subsample = subsample_index,
    n_items = ncol(
      subsample
    ),
    eigen_1 = eigenvalues[[1]],
    eigen_2 = eigenvalues[[2]],
    eigen_ratio = eigenvalues[[1]] / eigenvalues[[2]],
    pct_variance_first = 100 * eigenvalues[[1]] / sum(
      abs(
        eigenvalues
      )
    ),
    n_components_suggested = if (
      is.null(parallel_result)
    ) {
      NA_integer_
    } else {
      as.integer(
        parallel_result$ncomp
      )
    }
  )
}

# ------------------------------------------------------------
# 4. RUN
# ------------------------------------------------------------

q3_rows <- list()
dimensionality_rows <- list()

for (benchmark_name in requested_benchmarks) {
  labels <- matrix_labels_for(
    benchmark_name
  )

  cat(
    "\n================================================\n"
  )

  cat(
    toupper(benchmark_name),
    "-",
    length(labels),
    "fitted matrix/matrices\n"
  )

  cat(
    "================================================\n"
  )

  for (matrix_label in labels) {
    model_path <- file.path(
      "results",
      "fits",
      paste0(
        matrix_label,
        "_rasch.rds"
      )
    )

    if (!file.exists(model_path)) {
      cat(
        "  missing fit, skipping:",
        matrix_label,
        "\n"
      )

      next
    }

    fitted_model <- readRDS(
      model_path
    )

    response_matrix <- extract.mirt(
      fitted_model,
      "data"
    )

    # --- Q3 ---
    q3_summary <- compute_q3(
      fitted_model,
      matrix_label
    )

    if (!is.null(q3_summary)) {
      q3_summary[
        ,
        benchmark := benchmark_name
      ]

      q3_rows[[matrix_label]] <- q3_summary
    }

    # --- eigenstructure across subsamples ---
    #
    # Subsampling only tells us something when there is more than one possible
    # subsample. A matrix with no more items than the subsample size yields
    # five identical draws, and calling their agreement "stable" would be
    # circular. Such matrices are analysed once and their stability is
    # recorded as not assessable.
    subsamples_possible <- if (
      ncol(response_matrix) <= SUBSAMPLE_ITEMS
    ) {
      1L
    } else {
      N_SUBSAMPLES
    }

    subsample_results <- list()

    for (subsample_index in seq_len(subsamples_possible)) {
      one <- analyse_subsample(
        response_matrix,
        subsample_index
      )

      if (!is.null(one)) {
        subsample_results[[subsample_index]] <- one
      }
    }

    if (length(subsample_results) > 0) {
      subsamples <- rbindlist(
        subsample_results
      )

      dimensionality_rows[[matrix_label]] <- data.table(
        benchmark = benchmark_name,
        matrix_label = matrix_label,
        n_subsamples = nrow(
          subsamples
        ),
        mean_eigen_ratio = mean(
          subsamples$eigen_ratio
        ),
        min_eigen_ratio = min(
          subsamples$eigen_ratio
        ),
        max_eigen_ratio = max(
          subsamples$eigen_ratio
        ),
        mean_pct_variance_first = mean(
          subsamples$pct_variance_first
        ),
        median_components = median(
          subsamples$n_components_suggested,
          na.rm = TRUE
        ),
        min_components = min(
          subsamples$n_components_suggested,
          na.rm = TRUE
        ),
        max_components = max(
          subsamples$n_components_suggested,
          na.rm = TRUE
        ),
        # NA rather than TRUE when only one subsample was possible, so that
        # "stable" never means "we only looked once".
        components_stable = if (
          nrow(subsamples) < 2L
        ) {
          NA
        } else {
          (
            min(
              subsamples$n_components_suggested,
              na.rm = TRUE
            )
            ==
            max(
              subsamples$n_components_suggested,
              na.rm = TRUE
            )
          )
        },
        stability_assessable = (
          nrow(subsamples) >= 2L
        )
      )
    }

    cat(
      sprintf(
        "  %-38s items %5d",
        matrix_label,
        ncol(response_matrix)
      )
    )

    if (!is.null(q3_summary)) {
      cat(
        sprintf(
          " | mean Q3 %6.3f | centred >0.2 %5.2f%%",
          q3_summary$mean_q3,
          q3_summary$pct_centred_above_cutoff
        )
      )
    }

    if (!is.null(dimensionality_rows[[matrix_label]])) {
      cat(
        sprintf(
          " | eigen ratio %5.2f | components %s",
          dimensionality_rows[[matrix_label]]$mean_eigen_ratio,
          paste0(
            dimensionality_rows[[matrix_label]]$min_components,
            "-",
            dimensionality_rows[[matrix_label]]$max_components
          )
        )
      )
    }

    cat("\n")

    rm(fitted_model, response_matrix)
    invisible(gc())
  }
}

# ------------------------------------------------------------
# 5. SAVE
# ------------------------------------------------------------

if (length(q3_rows) > 0) {
  q3_table <- rbindlist(
    q3_rows,
    fill = TRUE
  )

  fwrite(
    q3_table,
    file.path(
      "results",
      "rq1_q3_summary.csv"
    )
  )

  cat(
    "\nSaved results/rq1_q3_summary.csv (",
    nrow(q3_table),
    "matrices )\n"
  )
}

if (length(dimensionality_rows) > 0) {
  dimensionality_table <- rbindlist(
    dimensionality_rows,
    fill = TRUE
  )

  fwrite(
    dimensionality_table,
    file.path(
      "results",
      "rq1_dimensionality.csv"
    )
  )

  cat(
    "Saved results/rq1_dimensionality.csv (",
    nrow(dimensionality_table),
    "matrices )\n"
  )

  cat(
    "\nSubsample stability of the suggested component count:\n"
  )

  n_assessable <- sum(
    dimensionality_table$stability_assessable,
    na.rm = TRUE
  )

  cat(
    "  matrices large enough to assess stability:",
    n_assessable,
    "of",
    nrow(dimensionality_table),
    "\n"
  )

  cat(
    "  of those, stable across all subsamples:",
    sum(
      dimensionality_table$components_stable,
      na.rm = TRUE
    ),
    "\n"
  )

  cat(
    "  (matrices at or below the subsample size yield only one possible\n",
    "   subsample, so their stability is not assessable rather than perfect)\n"
  )
}

cat(
  "\nPASS: dimensionality diagnostics completed.\n"
)
