# RQ1: per-item null calibration of Rasch fit statistics.
#
# WHY THIS EXISTS
#
# The conventional mean-square bands (0.5 to 1.5, and 0.8 to 1.2) were
# calibrated for educational tests whose items are reasonably targeted to the
# people taking them. LLM benchmark data are not like that: a pool of 395
# models spans an enormous ability range, and a large share of items are
# answered correctly by almost every model or almost none. Under those
# conditions the sampling variance of the outfit mean-square explodes, because
# outfit weights every residual equally and off-target responses carry tiny
# expected variance in the denominator.
#
# The consequence is measurable. Generating data FROM a fitted Rasch model,
# where misfit is zero by construction, and running the identical pipeline
# still flags roughly a fifth to a quarter of items under the strict band.
# A raw flag rate therefore cannot be read as an amount of misfit.
#
# This script builds the reference distribution the raw rate is missing. For
# each item it generates many datasets from the fitted model, recomputes the
# fit statistics through the same pipeline, and records where the observed
# statistic falls in that item's own null distribution. An item is flagged
# only when it is more extreme than the model itself predicts for an item of
# that difficulty at this sample size.
#
# LIMITATION, STATED PLAINLY
#
# The generating parameters are estimated from the observed data. If the model
# is misspecified, those estimates are contaminated, so the null is not fully
# independent of the data it judges. This is the standard limitation of a
# parametric bootstrap goodness-of-fit check. It makes the test conservative
# rather than liberal, and it is reported rather than hidden.
#
# Usage:
#   Rscript R/rq1_null_calibration.R                      # all, 200 reps
#   Rscript R/rq1_null_calibration.R 50                   # all, 50 reps
#   Rscript R/rq1_null_calibration.R 200 arc truthfulqa   # named benchmarks

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
  library(digest)
  library(future)
  library(future.apply)
})

# The person-estimation method used by itemfit(). Selected empirically:
# EAP cannot be computed at HellaSwag's item count because the person
# likelihood underflows, while MAP, WLE, and ML agree closely and all remain
# finite. See notes/decisions.md.
PERSON_METHOD <- "MAP"

arguments <- commandArgs(
  trailingOnly = TRUE
)

n_replications <- if (
  length(arguments) >= 1
) {
  as.integer(
    arguments[[1]]
  )
} else {
  200L
}

if (is.na(n_replications) || n_replications < 2) {
  stop(
    "Number of replications must be an integer of at least 2."
  )
}

all_benchmarks <- c(
  "arc",
  "gsm8k",
  "winogrande",
  "truthfulqa",
  "hellaswag",
  "mmlu"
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

unknown_benchmarks <- setdiff(
  requested_benchmarks,
  all_benchmarks
)

if (length(unknown_benchmarks) > 0) {
  stop(
    "Unknown benchmark(s): ",
    paste(
      unknown_benchmarks,
      collapse = ", "
    )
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
# 1. ONE NULL REPLICATION
# ------------------------------------------------------------

# Generates a dataset from the supplied Rasch parameters, applies the same
# constant-item screening used on real data, refits, and returns the item
# fit statistics. Returns NULL on failure so that one bad replication cannot
# abort a whole benchmark.

run_null_replication <- function(
  slopes,
  intercepts,
  item_names,
  n_models,
  latent_mean,
  latent_variance,
  person_method,
  replication_seed
) {
  tryCatch(
    {
      set.seed(
        replication_seed
      )

      # The generating ability distribution must be the one that was
      # ESTIMATED, not a standard normal. With itemtype = "Rasch" mirt fixes
      # the slopes at 1 and estimates the group variance instead, and the
      # estimates vary enormously across these benchmarks: 0.18 for
      # Winogrande, 5.12 for GSM8K, and as low as 0.03 for MMLU subjects
      # where every model performs near chance. Generating at unit variance
      # would build the null for a different design than the one observed.
      simulated <- simdata(
        a = slopes,
        d = intercepts,
        N = n_models,
        itemtype = "dich",
        mu = latent_mean,
        sigma = matrix(
          latent_variance
        )
      )

      colnames(simulated) <- item_names

      # Identical screening to the real-data pipeline. Items that come out
      # constant in a replication are genuinely non-estimable there, so they
      # contribute no null value for that replication rather than a fabricated
      # one. The count of contributing replications is retained per item.
      item_totals <- colSums(
        simulated
      )

      keep_item <- (
        item_totals > 0
        &
        item_totals < nrow(simulated)
      )

      simulated <- simulated[
        ,
        keep_item,
        drop = FALSE
      ]

      if (ncol(simulated) < 2) {
        return(NULL)
      }

      simulated_fit <- mirt(
        data = simulated,
        model = 1,
        itemtype = "Rasch",
        SE = FALSE,
        verbose = FALSE
      )

      item_fit <- suppressWarnings(
        as.data.table(
          itemfit(
            simulated_fit,
            fit_stats = "infit",
            method = person_method
          )
        )
      )

      item_fit[
        is.finite(infit) & is.finite(outfit),
        .(
          item,
          infit,
          outfit
        )
      ]
    },
    error = function(error_condition) {
      NULL
    }
  )
}

# ------------------------------------------------------------
# 2. NULL CALIBRATION FOR ONE FITTED MATRIX
# ------------------------------------------------------------

calibrate_one_matrix <- function(
  matrix_label,
  observed_item_fit,
  n_replications,
  person_method
) {
  model_path <- file.path(
    "results",
    "fits",
    paste0(
      matrix_label,
      "_rasch.rds"
    )
  )

  if (!file.exists(model_path)) {
    stop(
      "Missing cached fit: ",
      model_path,
      ". Run R/fit_rq1.R first."
    )
  }

  fitted_model <- readRDS(
    model_path
  )

  fit_coefficients <- coef(
    fitted_model,
    simplify = TRUE
  )

  item_coefficients <- fit_coefficients$items

  slopes <- matrix(
    item_coefficients[, "a1"],
    ncol = 1
  )

  intercepts <- matrix(
    item_coefficients[, "d"],
    ncol = 1
  )

  item_names <- rownames(
    item_coefficients
  )

  latent_mean <- as.numeric(
    fit_coefficients$means[[1]]
  )

  latent_variance <- as.numeric(
    fit_coefficients$cov[1, 1]
  )

  n_models <- nrow(
    extract.mirt(
      fitted_model,
      "data"
    )
  )

  # A fit that terminated on its first iteration never moved off its starting
  # values. On the longest matrices the marginal likelihood underflows, the
  # M-step cannot compute a direction, and mirt still reports convergence.
  # Building a null from such a fit would silently describe the starting
  # values rather than the data.
  n_iterations <- extract.mirt(
    fitted_model,
    "iterations"
  )

  if (n_iterations <= 1) {
    stop(
      "Refusing to calibrate against an unfitted model: ",
      matrix_label,
      " terminated after ",
      n_iterations,
      " iteration(s), so its parameters are starting values."
    )
  }

  rm(fitted_model)
  invisible(gc())

  # Deterministic per-matrix seeds so that any single replication can be
  # reproduced in isolation.
  label_seed <- strtoi(
    substr(
      digest(
        matrix_label,
        algo = "xxhash32"
      ),
      1,
      7
    ),
    base = 16L
  )

  replication_seeds <- (
    label_seed + seq_len(n_replications)
  ) %% 2000000000L

  null_results <- future_lapply(
    seq_len(n_replications),
    function(replication_index) {
      run_null_replication(
        slopes = slopes,
        intercepts = intercepts,
        item_names = item_names,
        n_models = n_models,
        latent_mean = latent_mean,
        latent_variance = latent_variance,
        person_method = person_method,
        replication_seed = replication_seeds[[replication_index]]
      )
    },
    future.seed = TRUE
  )

  successful <- Filter(
    Negate(is.null),
    null_results
  )

  if (length(successful) < 2) {
    stop(
      "Fewer than two null replications succeeded for: ",
      matrix_label
    )
  }

  null_long <- rbindlist(
    successful
  )

  # Per-item null distribution.
  # Quantiles support the significance question (is this item further from
  # the model than sampling noise explains?). The median and standard
  # deviation support the separate question of MAGNITUDE, which matters
  # because at 395 models the test is powerful enough to flag deviations too
  # small to care about. Both are stored so the two questions stay separable
  # at reporting time.
  null_summary <- null_long[
    ,
    .(
      n_null = .N,
      null_infit_q025 = quantile(infit, 0.025, names = FALSE),
      null_infit_q05 = quantile(infit, 0.05, names = FALSE),
      null_infit_med = quantile(infit, 0.50, names = FALSE),
      null_infit_q95 = quantile(infit, 0.95, names = FALSE),
      null_infit_q975 = quantile(infit, 0.975, names = FALSE),
      null_infit_sd = sd(infit),
      null_outfit_q025 = quantile(outfit, 0.025, names = FALSE),
      null_outfit_q05 = quantile(outfit, 0.05, names = FALSE),
      null_outfit_med = quantile(outfit, 0.50, names = FALSE),
      null_outfit_q95 = quantile(outfit, 0.95, names = FALSE),
      null_outfit_q975 = quantile(outfit, 0.975, names = FALSE),
      null_outfit_sd = sd(outfit)
    ),
    by = item
  ]

  # Two-sided empirical p-values, computed against each item's own null
  # values rather than a shared reference.
  empirical_p <- merge(
    null_long,
    observed_item_fit[
      ,
      .(
        item,
        obs_infit = infit,
        obs_outfit = outfit
      )
    ],
    by = "item"
  )[
    ,
    .(
      p_infit = min(
        1,
        2 * min(
          mean(infit >= obs_infit[[1]]),
          mean(infit <= obs_infit[[1]])
        )
      ),
      p_outfit = min(
        1,
        2 * min(
          mean(outfit >= obs_outfit[[1]]),
          mean(outfit <= obs_outfit[[1]])
        )
      )
    ),
    by = item
  ]

  calibrated <- merge(
    observed_item_fit,
    null_summary,
    by = "item",
    all.x = TRUE
  )

  calibrated <- merge(
    calibrated,
    empirical_p,
    by = "item",
    all.x = TRUE
  )

  calibrated[
    ,
    `:=`(
      matrix_label = matrix_label,
      n_null_replications = length(successful),
      flag_null_infit = (
        infit < null_infit_q025
        |
        infit > null_infit_q975
      ),
      flag_null_outfit = (
        outfit < null_outfit_q025
        |
        outfit > null_outfit_q975
      )
    )
  ]

  calibrated[
    ,
    flag_null_either := (
      flag_null_infit
      |
      flag_null_outfit
    )
  ]

  # Standardised departure from the null centre: how many null standard
  # deviations the observed statistic sits from where the model says it
  # should be. This separates "detectably off" from "importantly off".
  calibrated[
    ,
    `:=`(
      z_null_infit = (
        infit - null_infit_med
      ) / null_infit_sd,
      z_null_outfit = (
        outfit - null_outfit_med
      ) / null_outfit_sd
    )
  ]

  calibrated
}

# ------------------------------------------------------------
# 3. PARALLEL PLAN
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
  "\nPerson-estimation method:",
  PERSON_METHOD,
  "\n"
)

cat(
  "Replications per matrix:",
  n_replications,
  "\n"
)

cat(
  "Parallel workers:",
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

overall_start <- Sys.time()

# ------------------------------------------------------------
# 4. RUN THE NON-MMLU BENCHMARKS
# ------------------------------------------------------------

non_mmlu_benchmarks <- intersect(
  requested_benchmarks,
  c(
    "arc",
    "gsm8k",
    "winogrande",
    "truthfulqa",
    "hellaswag"
  )
)

for (benchmark_name in non_mmlu_benchmarks) {
  cat(
    "\n================================================\n"
  )

  cat(
    "Null calibration:",
    toupper(benchmark_name),
    "\n"
  )

  cat(
    "================================================\n"
  )

  observed_path <- file.path(
    "results",
    paste0(
      "rq1_itemfit_",
      benchmark_name,
      ".csv"
    )
  )

  if (!file.exists(observed_path)) {
    stop(
      "Missing observed item fit: ",
      observed_path
    )
  }

  observed_item_fit <- fread(
    observed_path
  )

  benchmark_start <- Sys.time()

  # A benchmark too long to estimate as one model was calibrated in blocks.
  # Its null must be built the same way, block by block, so that observed and
  # reference statistics come from identical procedures.
  block_numbers <- if (
    "block" %in% names(observed_item_fit)
  ) {
    sort(
      unique(
        observed_item_fit$block
      )
    )
  } else {
    1L
  }

  calibrated <- if (
    length(block_numbers) == 1L
  ) {
    calibrate_one_matrix(
      matrix_label = benchmark_name,
      observed_item_fit = observed_item_fit,
      n_replications = n_replications,
      person_method = PERSON_METHOD
    )
  } else {
    cat(
      "Calibrating",
      length(block_numbers),
      "blocks separately\n"
    )

    block_calibrations <- list()

    for (block_number in block_numbers) {
      block_label <- sprintf(
        "%s_block%02d",
        benchmark_name,
        block_number
      )

      block_calibrations[[as.character(block_number)]] <- calibrate_one_matrix(
        matrix_label = block_label,
        observed_item_fit = observed_item_fit[
          block == block_number
        ],
        n_replications = n_replications,
        person_method = PERSON_METHOD
      )

      cat(
        "  block",
        block_number,
        "of",
        length(block_numbers),
        "done\n"
      )
    }

    rbindlist(
      block_calibrations,
      fill = TRUE
    )
  }

  fwrite(
    calibrated,
    file.path(
      "results",
      paste0(
        "rq1_nullcal_",
        benchmark_name,
        ".csv"
      )
    )
  )

  cat(
    "Items calibrated:",
    nrow(calibrated),
    "| successful replications:",
    calibrated$n_null_replications[[1]],
    "\n"
  )

  cat(
    "Raw strict-band rate:",
    sprintf(
      "%.1f%%",
      100 * mean(
        calibrated$flag_strict
      )
    ),
    "| null-calibrated rate:",
    sprintf(
      "%.1f%%",
      100 * mean(
        calibrated$flag_null_either,
        na.rm = TRUE
      )
    ),
    "\n"
  )

  cat(
    "Elapsed minutes:",
    round(
      as.numeric(
        difftime(
          Sys.time(),
          benchmark_start,
          units = "mins"
        )
      ),
      2
    ),
    "\n"
  )
}

# ------------------------------------------------------------
# 5. RUN MMLU PER SUBJECT
# ------------------------------------------------------------

if ("mmlu" %in% requested_benchmarks) {
  cat(
    "\n================================================\n"
  )

  cat(
    "Null calibration: MMLU (per subject)\n"
  )

  cat(
    "================================================\n"
  )

  observed_mmlu <- fread(
    file.path(
      "results",
      "rq1_itemfit_mmlu.csv"
    )
  )

  subject_names <- unique(
    observed_mmlu$subject
  )

  mmlu_calibrated <- list()

  for (subject_index in seq_along(subject_names)) {
    subject_name <- subject_names[[subject_index]]

    subject_observed <- observed_mmlu[
      subject == subject_name
    ]

    calibrated <- calibrate_one_matrix(
      matrix_label = paste0(
        "mmlu_",
        subject_name
      ),
      observed_item_fit = subject_observed,
      n_replications = n_replications,
      person_method = PERSON_METHOD
    )

    calibrated[
      ,
      subject := subject_name
    ]

    mmlu_calibrated[[subject_name]] <- calibrated

    cat(
      sprintf(
        "[%2d/%2d] %-38s raw %5.1f%%  null-calibrated %5.1f%%\n",
        subject_index,
        length(subject_names),
        subject_name,
        100 * mean(
          calibrated$flag_strict
        ),
        100 * mean(
          calibrated$flag_null_either,
          na.rm = TRUE
        )
      )
    )
  }

  stacked <- rbindlist(
    mmlu_calibrated,
    fill = TRUE
  )

  fwrite(
    stacked,
    file.path(
      "results",
      "rq1_nullcal_mmlu.csv"
    )
  )

  cat(
    "\nMMLU items calibrated:",
    nrow(stacked),
    "across",
    length(subject_names),
    "subjects\n"
  )
}

cat(
  "\nTotal elapsed minutes:",
  round(
    as.numeric(
      difftime(
        Sys.time(),
        overall_start,
        units = "mins"
      )
    ),
    2
  ),
  "\n"
)

cat(
  "\nPASS: null calibration completed.\n"
)
