# RQ2: Rasch fits and item fit on the Fantastic Bugs response matrices.
#
# The audit runs inside their item space, on their matrices, so that our
# residual-based flags and their correlation-based flags describe exactly the
# same items. No cross-dataset join is needed at this stage; every output is
# keyed by the persistent identifier minted in python/prep_fantastic_bugs.py.
#
# SAMPLE SIZE WARNING. These matrices have 40 to 91 models, against 395 in
# RQ1. Infit and outfit sampling variance is correspondingly wider, so flag
# rates here are noisier and are not directly comparable to the RQ1 table.
# The small-N simulation quantifies how much.
#
# Conventions are as in R/fit_rq1.R: constant items removed and logged,
# extreme-score models detected but retained, MAP person estimates, and a
# refusal to proceed on a model that halted at its starting values.
#
# Usage:
#   Rscript R/fit_rq2.R                  # all available datasets
#   Rscript R/fit_rq2.R gsm medqa        # named datasets

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
})

PERSON_METHOD <- "MAP"

# Matrices longer than this are calibrated in blocks, for the reason set out
# in notes/research_plan.md section 4.5: past a few thousand items the person
# likelihood underflows and estimation degrades or halts outright.
#
# The threshold is lower here than the 2,000 used in RQ1 because these
# matrices have 40 to 91 models rather than 395, and the failure showed up
# earlier. Fitting whole produced a median infit of 240.7 for BoolQ at 3,316
# items and 75.5 for WikiFact at 5,512, against about 1.0 for the shorter
# matrices, with infit and outfit exactly equal, which is the signature of a
# degenerate person solution rather than of misfitting items. AIR-Bench at
# 5,129 items halted after one iteration.
MAX_SINGLE_FIT_ITEMS <- 1500L

BLOCK_TARGET_ITEMS <- 1000L

BLOCK_ASSIGNMENT_SEED <- 20260807L

# A correctly specified Rasch fit centres the mean-squares near 1. A median
# far from that indicates the estimation failed rather than that the items are
# unusual, and is caught rather than reported.
MAX_PLAUSIBLE_MEDIAN_MEANSQUARE <- 3.0

# Ordered so that the datasets carrying independent expert labels, and the
# smaller ones used for method agreement, run first.
ALL_DATASETS <- c(
  "gsm",
  "mmlumath",
  "medqa",
  "openbookqa",
  "mmluclinical",
  "mmlumedicine",
  "mmlu5subject",
  "thaiexam",
  "bbq",
  "legalbench",
  "boolq",
  "wikifact",
  "airbench"
)

arguments <- commandArgs(
  trailingOnly = TRUE
)

requested <- if (
  length(arguments) == 0
) {
  ALL_DATASETS
} else {
  tolower(
    arguments
  )
}

for (output_directory in c(
  "results",
  file.path("results", "fits"),
  "notes"
)) {
  dir.create(
    output_directory,
    recursive = TRUE,
    showWarnings = FALSE
  )
}

summary_rows <- list()

for (dataset_name in requested) {
  csv_path <- file.path(
    "csv",
    paste0(
      "fb_",
      dataset_name,
      ".csv"
    )
  )

  if (!file.exists(csv_path)) {
    cat(
      "Missing matrix, skipping:",
      csv_path,
      "\n"
    )

    next
  }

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

  response_table <- fread(
    csv_path,
    showProgress = FALSE
  )

  model_names <- response_table[[1]]

  response_matrix <- as.matrix(
    response_table[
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

  rm(response_table)

  n_missing <- sum(
    is.na(
      response_matrix
    )
  )

  observed_values <- sort(
    unique(
      as.vector(
        response_matrix
      )
    )
  )

  if (!all(observed_values %in% c(0, 1))) {
    stop(
      dataset_name,
      " contains non-binary values."
    )
  }

  n_items_original <- ncol(
    response_matrix
  )

  # Constant items are non-estimable and are removed. Missing cells are
  # ignored when deciding constancy, since an item answered correctly by
  # every model that attempted it is still constant.
  item_totals <- colSums(
    response_matrix,
    na.rm = TRUE
  )

  item_observed <- colSums(
    !is.na(
      response_matrix
    )
  )

  keep_item <- (
    item_totals > 0
    &
    item_totals < item_observed
    &
    item_observed >= 2
  )

  constant_items <- data.table(
    dataset = dataset_name,
    fb_item_id = colnames(
      response_matrix
    )[
      !keep_item
    ],
    n_correct = unname(
      item_totals[
        !keep_item
      ]
    ),
    n_observed = unname(
      item_observed[
        !keep_item
      ]
    )
  )

  response_matrix <- response_matrix[
    ,
    keep_item,
    drop = FALSE
  ]

  # Extreme-score models are reported and RETAINED; see
  # notes/research_plan.md section 4.1.
  model_scores <- rowSums(
    response_matrix,
    na.rm = TRUE
  )

  model_observed <- rowSums(
    !is.na(
      response_matrix
    )
  )

  is_extreme <- (
    model_scores == 0
    |
    model_scores == model_observed
  )

  extreme_models <- data.table(
    dataset = dataset_name,
    model = rownames(
      response_matrix
    )[
      is_extreme
    ],
    score = unname(
      model_scores[
        is_extreme
      ]
    ),
    n_observed = unname(
      model_observed[
        is_extreme
      ]
    )
  )

  cat(
    "Models:",
    nrow(response_matrix),
    "| items:",
    n_items_original,
    "->",
    ncol(response_matrix),
    "| missing cells:",
    n_missing,
    "| extreme-score models:",
    nrow(extreme_models),
    "(retained)\n"
  )

  if (ncol(response_matrix) < 10) {
    cat(
      "Too few estimable items; skipping.\n"
    )

    next
  }

  # Fit one matrix (whole or one block) and return its item fit.
  fit_one <- function(
    matrix_part,
    part_label
  ) {
    fitted_model <- mirt(
      data = matrix_part,
      model = 1,
      itemtype = "Rasch",
      SE = FALSE,
      verbose = FALSE
    )

    n_iterations <- extract.mirt(
      fitted_model,
      "iterations"
    )

    if (n_iterations <= 1) {
      stop(
        "Estimation halted after ",
        n_iterations,
        " iteration(s) for ",
        part_label,
        "; the parameters are starting values."
      )
    }

    saveRDS(
      fitted_model,
      file.path(
        "results",
        "fits",
        paste0(
          "fb_",
          part_label,
          "_rasch.rds"
        )
      ),
      compress = FALSE
    )

    part_fit <- as.data.table(
      itemfit(
        fitted_model,
        fit_stats = "infit",
        method = PERSON_METHOD
      )
    )

    n_nonfinite <- sum(
      !is.finite(part_fit$infit)
      |
      !is.finite(part_fit$outfit)
    )

    if (n_nonfinite > 0) {
      stop(
        "Item fit produced ",
        n_nonfinite,
        " non-finite value(s) for ",
        part_label,
        "."
      )
    }

    median_infit <- median(
      part_fit$infit
    )

    if (median_infit > MAX_PLAUSIBLE_MEDIAN_MEANSQUARE) {
      stop(
        "Median infit of ",
        round(
          median_infit,
          1
        ),
        " for ",
        part_label,
        " is far from 1, which indicates a failed estimation rather than ",
        "unusual items. Reduce the block size."
      )
    }

    part_fit[
      ,
      iterations := n_iterations
    ]

    part_fit
  }

  fit_timing <- system.time({
    if (ncol(response_matrix) <= MAX_SINGLE_FIT_ITEMS) {
      item_fit <- fit_one(
        response_matrix,
        dataset_name
      )

      item_fit[
        ,
        block := 1L
      ]

      n_blocks_used <- 1L
    } else {
      n_blocks_used <- as.integer(
        ceiling(
          ncol(response_matrix) / BLOCK_TARGET_ITEMS
        )
      )

      cat(
        "Calibrating in",
        n_blocks_used,
        "random blocks\n"
      )

      set.seed(
        BLOCK_ASSIGNMENT_SEED
      )

      block_assignment <- sample(
        rep(
          seq_len(
            n_blocks_used
          ),
          length.out = ncol(response_matrix)
        )
      )

      block_fits <- list()

      for (block_index in seq_len(n_blocks_used)) {
        block_matrix <- response_matrix[
          ,
          block_assignment == block_index,
          drop = FALSE
        ]

        block_totals <- colSums(
          block_matrix,
          na.rm = TRUE
        )

        block_observed <- colSums(
          !is.na(
            block_matrix
          )
        )

        block_matrix <- block_matrix[
          ,
          block_totals > 0 & block_totals < block_observed,
          drop = FALSE
        ]

        block_result <- fit_one(
          block_matrix,
          sprintf(
            "%s_block%02d",
            dataset_name,
            block_index
          )
        )

        block_result[
          ,
          block := block_index
        ]

        block_fits[[block_index]] <- block_result
      }

      item_fit <- rbindlist(
        block_fits,
        fill = TRUE
      )
    }
  })

  n_iterations <- max(
    item_fit$iterations
  )

  setnames(
    item_fit,
    "item",
    "fb_item_id"
  )

  item_fit[
    ,
    `:=`(
      dataset = dataset_name,
      above_broad = (infit >= 1.5 | outfit >= 1.5),
      below_broad = (infit <= 0.5 | outfit <= 0.5),
      above_strict = (infit > 1.2 | outfit > 1.2),
      below_strict = (infit < 0.8 | outfit < 0.8)
    )
  ]

  item_fit[
    ,
    `:=`(
      flag_broad = (above_broad | below_broad),
      flag_strict = (above_strict | below_strict)
    )
  ]

  fwrite(
    item_fit,
    file.path(
      "results",
      paste0(
        "rq2_itemfit_",
        dataset_name,
        ".csv"
      )
    )
  )

  fwrite(
    constant_items,
    file.path(
      "results",
      paste0(
        "rq2_constant_items_",
        dataset_name,
        ".csv"
      )
    )
  )

  cat(
    "Converged in",
    n_iterations,
    "iterations |",
    round(
      unname(
        fit_timing[["elapsed"]]
      ),
      1
    ),
    "s | flagged broad",
    sprintf(
      "%.1f%%",
      100 * mean(
        item_fit$flag_broad
      )
    ),
    "| strict",
    sprintf(
      "%.1f%%",
      100 * mean(
        item_fit$flag_strict
      )
    ),
    "\n"
  )

  summary_rows[[dataset_name]] <- data.table(
    dataset = dataset_name,
    n_models = nrow(
      response_matrix
    ),
    n_items_original = n_items_original,
    n_items_fitted = ncol(
      response_matrix
    ),
    n_constant_removed = nrow(
      constant_items
    ),
    n_missing_cells = n_missing,
    n_extreme_models = nrow(
      extreme_models
    ),
    iterations = n_iterations,
    n_blocks = n_blocks_used,
    pct_flag_broad = 100 * mean(
      item_fit$flag_broad
    ),
    pct_flag_strict = 100 * mean(
      item_fit$flag_strict
    ),
    median_infit = median(
      item_fit$infit
    ),
    median_outfit = median(
      item_fit$outfit
    )
  )

  rm(response_matrix, fitted_model, item_fit)
  invisible(gc())
}

fit_summary <- rbindlist(
  summary_rows,
  fill = TRUE
)

fwrite(
  fit_summary,
  file.path(
    "results",
    "rq2_fit_summary.csv"
  )
)

cat(
  "\n================ RQ2 FIT SUMMARY ================\n\n"
)

print(
  fit_summary[
    ,
    .(
      dataset,
      models = n_models,
      items = n_items_fitted,
      blocks = n_blocks,
      broad = round(
        pct_flag_broad,
        1
      ),
      strict = round(
        pct_flag_strict,
        1
      )
    )
  ]
)

cat(
  "\nNote: 40 to 91 models here against 395 in RQ1, so these rates carry",
  "\nsubstantially wider sampling variance and are not directly comparable",
  "\nto the RQ1 table.\n"
)

cat(
  "\nPASS: RQ2 fits completed for",
  nrow(fit_summary),
  "datasets.\n"
)
