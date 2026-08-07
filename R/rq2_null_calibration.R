# RQ2: per-item null calibration of the Fantastic Bugs fits.
#
# The RQ2 flag rates are the weakest part of that analysis. Our strict band
# flags 79.5 percent of GSM8K, which makes its recall against the independent
# labels close to uninformative. RQ1 established why: the conventional bands
# carry a 20 to 27 percent false-positive rate at 395 models, purely from the
# sampling behaviour of the mean-squares. These matrices have 40 to 91 models,
# where that behaviour is worse.
#
# This builds the same per-item reference distribution used in RQ1, by
# generating from each fitted model and running the identical pipeline, so
# that a flag means "further from the model than the model itself predicts for
# an item of this difficulty at this sample size".
#
# The AUROC comparison in R/rq2_compare.R is threshold-free and therefore
# unaffected by any of this; what changes is whether the flag RATES can be
# quoted at all.
#
# Usage:
#   Rscript R/rq2_null_calibration.R                 # 200 reps, core datasets
#   Rscript R/rq2_null_calibration.R 200 gsm medqa   # named datasets

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
  library(digest)
  library(future)
  library(future.apply)
})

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

CORE_DATASETS <- c(
  "gsm",
  "mmlumath",
  "medqa",
  "openbookqa"
)

requested <- if (
  length(arguments) >= 2
) {
  tolower(
    arguments[-1]
  )
} else {
  CORE_DATASETS
}

dir.create(
  "results",
  recursive = TRUE,
  showWarnings = FALSE
)

# ------------------------------------------------------------
# 1. ONE NULL REPLICATION
# ------------------------------------------------------------

run_null_replication <- function(
  slopes,
  intercepts,
  item_names,
  n_models,
  latent_mean,
  latent_variance,
  replication_seed
) {
  tryCatch(
    {
      set.seed(
        replication_seed
      )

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

      totals <- colSums(
        simulated
      )

      simulated <- simulated[
        ,
        totals > 0 & totals < nrow(simulated),
        drop = FALSE
      ]

      if (ncol(simulated) < 10) {
        return(NULL)
      }

      simulated_fit <- mirt(
        data = simulated,
        model = 1,
        itemtype = "Rasch",
        SE = FALSE,
        verbose = FALSE
      )

      if (
        extract.mirt(
          simulated_fit,
          "iterations"
        ) <= 1
      ) {
        return(NULL)
      }

      item_fit <- suppressWarnings(
        as.data.table(
          itemfit(
            simulated_fit,
            fit_stats = "infit",
            method = PERSON_METHOD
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
# 2. CALIBRATE ONE FITTED MATRIX
# ------------------------------------------------------------

calibrate <- function(
  fit_label,
  observed_item_fit
) {
  model_path <- file.path(
    "results",
    "fits",
    paste0(
      "fb_",
      fit_label,
      "_rasch.rds"
    )
  )

  if (!file.exists(model_path)) {
    stop(
      "Missing cached fit: ",
      model_path
    )
  }

  fitted_model <- readRDS(
    model_path
  )

  if (
    extract.mirt(
      fitted_model,
      "iterations"
    ) <= 1
  ) {
    stop(
      "Refusing to calibrate against an unfitted model: ",
      fit_label
    )
  }

  coefficients <- coef(
    fitted_model,
    simplify = TRUE
  )

  slopes <- matrix(
    coefficients$items[, "a1"],
    ncol = 1
  )

  intercepts <- matrix(
    coefficients$items[, "d"],
    ncol = 1
  )

  item_names <- rownames(
    coefficients$items
  )

  latent_mean <- as.numeric(
    coefficients$means[[1]]
  )

  latent_variance <- as.numeric(
    coefficients$cov[1, 1]
  )

  n_models <- nrow(
    extract.mirt(
      fitted_model,
      "data"
    )
  )

  rm(fitted_model)
  invisible(gc())

  label_seed <- strtoi(
    substr(
      digest(
        fit_label,
        algo = "xxhash32"
      ),
      1,
      7
    ),
    base = 16L
  )

  results <- future_lapply(
    seq_len(
      n_replications
    ),
    function(index) {
      run_null_replication(
        slopes = slopes,
        intercepts = intercepts,
        item_names = item_names,
        n_models = n_models,
        latent_mean = latent_mean,
        latent_variance = latent_variance,
        replication_seed = (label_seed + index) %% 2000000000L
      )
    },
    future.seed = TRUE
  )

  successful <- Filter(
    Negate(
      is.null
    ),
    results
  )

  if (length(successful) < 20) {
    stop(
      "Fewer than 20 null replications succeeded for ",
      fit_label
    )
  }

  null_long <- rbindlist(
    successful
  )

  null_summary <- null_long[
    ,
    .(
      n_null = .N,
      null_infit_q025 = quantile(infit, 0.025, names = FALSE),
      null_infit_med = quantile(infit, 0.50, names = FALSE),
      null_infit_q975 = quantile(infit, 0.975, names = FALSE),
      null_outfit_q025 = quantile(outfit, 0.025, names = FALSE),
      null_outfit_med = quantile(outfit, 0.50, names = FALSE),
      null_outfit_q975 = quantile(outfit, 0.975, names = FALSE)
    ),
    by = item
  ]

  setnames(
    null_summary,
    "item",
    "fb_item_id"
  )

  calibrated <- merge(
    observed_item_fit,
    null_summary,
    by = "fb_item_id",
    all.x = TRUE
  )

  calibrated[
    ,
    `:=`(
      n_null_replications = length(
        successful
      ),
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

  # Directional: flagged only in the noisy direction, which RQ2 established
  # is the direction that carries information about defective items.
  calibrated[
    ,
    flag_null_noisy := (
      infit > null_infit_q975
      |
      outfit > null_outfit_q975
    )
  ]

  calibrated
}

# ------------------------------------------------------------
# 3. RUN
# ------------------------------------------------------------

worker_count <- min(
  8L,
  max(
    1L,
    as.integer(
      future::availableCores()
    ) - 1L
  )
)

cat(
  "\nReplications:",
  n_replications,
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

summary_rows <- list()

for (dataset_name in requested) {
  observed_path <- file.path(
    "results",
    paste0(
      "rq2_itemfit_",
      dataset_name,
      ".csv"
    )
  )

  if (!file.exists(observed_path)) {
    cat(
      "Missing item fit, skipping:",
      dataset_name,
      "\n"
    )

    next
  }

  observed <- fread(
    observed_path
  )

  cat(
    "\n================================================\n"
  )

  cat(
    toupper(dataset_name),
    "\n"
  )

  cat(
    "================================================\n"
  )

  started <- Sys.time()

  block_numbers <- if (
    "block" %in% names(observed)
  ) {
    sort(
      unique(
        observed$block
      )
    )
  } else {
    1L
  }

  calibrated <- if (
    length(block_numbers) == 1L
  ) {
    calibrate(
      dataset_name,
      observed
    )
  } else {
    rbindlist(
      lapply(
        block_numbers,
        function(block_number) {
          calibrate(
            sprintf(
              "%s_block%02d",
              dataset_name,
              block_number
            ),
            observed[
              block == block_number
            ]
          )
        }
      ),
      fill = TRUE
    )
  }

  fwrite(
    calibrated,
    file.path(
      "results",
      paste0(
        "rq2_nullcal_",
        dataset_name,
        ".csv"
      )
    )
  )

  summary_rows[[dataset_name]] <- data.table(
    dataset = dataset_name,
    n_items = nrow(
      calibrated
    ),
    pct_raw_strict = 100 * mean(
      calibrated$flag_strict
    ),
    pct_calibrated = 100 * mean(
      calibrated$flag_null_either,
      na.rm = TRUE
    ),
    pct_calibrated_noisy = 100 * mean(
      calibrated$flag_null_noisy,
      na.rm = TRUE
    ),
    pct_combined = 100 * mean(
      calibrated$flag_null_either & calibrated$flag_strict,
      na.rm = TRUE
    ),
    pct_combined_noisy = 100 * mean(
      calibrated$flag_null_noisy & calibrated$flag_strict,
      na.rm = TRUE
    )
  )

  cat(
    sprintf(
      "raw strict %.1f%% | calibrated %.1f%% | calibrated-noisy %.1f%% | combined-noisy %.1f%% | %.1f min\n",
      summary_rows[[dataset_name]]$pct_raw_strict,
      summary_rows[[dataset_name]]$pct_calibrated,
      summary_rows[[dataset_name]]$pct_calibrated_noisy,
      summary_rows[[dataset_name]]$pct_combined_noisy,
      as.numeric(
        difftime(
          Sys.time(),
          started,
          units = "mins"
        )
      )
    )
  )
}

summary_table <- rbindlist(
  summary_rows,
  fill = TRUE
)

fwrite(
  summary_table,
  file.path(
    "results",
    "rq2_nullcal_summary.csv"
  )
)

cat(
  "\n================ RQ2 NULL CALIBRATION ================\n\n"
)

print(
  summary_table[
    ,
    lapply(
      .SD,
      function(column) {
        if (is.numeric(column)) {
          round(
            column,
            1
          )
        } else {
          column
        }
      }
    )
  ]
)

cat(
  "\nPASS: RQ2 null calibration completed.\n"
)
