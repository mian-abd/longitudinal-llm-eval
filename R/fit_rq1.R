# RQ1: fit Rasch models and compute item fit for all six benchmarks.
#
# Five benchmarks are fit as single matrices. MMLU is fit per subject
# (57 separate models), because a single unidimensional model spanning
# abstract algebra through world religions is not defensible. The pooled
# MMLU fit is produced separately as a sensitivity analysis only.
#
# Conventions enforced here are documented in notes/research_plan.md:
#   - Constant items are removed (non-estimable) and logged.
#   - Extreme-score models are detected and REPORTED but RETAINED.
#   - Cached fits are reused only when their metadata matches the data
#     and specification exactly.
#   - Both mean-square bands are computed for every item.
#
# Usage:
#   Rscript R/fit_rq1.R              # all benchmarks
#   Rscript R/fit_rq1.R arc gsm8k    # only the named benchmarks

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
  library(digest)
  library(jsonlite)
})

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

CREATING_SCRIPT <- "R/fit_rq1.R"

# Person-estimation method used by itemfit().
#
# itemfit() needs an ability estimate per model in order to form residuals.
# mirt's default is EAP, which CANNOT be computed on the longest benchmarks:
# with 8,692 HellaSwag items a model's likelihood is a product of 8,692
# probabilities, which underflows to zero in double precision, so the EAP
# normalisation integral is zero and every statistic returns NaN.
#
# MAP, WLE, and ML were compared on all six matrices. All three remain finite
# everywhere and agree to three decimal places on the median mean-squares.
# WLE is roughly thirteen times slower than MAP at HellaSwag's size (466s
# against 35s), which is prohibitive for the null-calibration bootstrap. MAP
# is retained: its prior keeps estimates finite for extreme response patterns
# by construction, which matters because extreme-score models are deliberately
# retained here. See notes/decisions.md.
PERSON_METHOD <- "MAP"

# Largest matrix fit as a single unidimensional model.
#
# Marginal maximum likelihood integrates the person distribution over
# quadrature points, and each person's contribution is a product of one
# probability per item. Past a few thousand items that product underflows to
# zero in double precision, the likelihood becomes uncomputable, and EM stops
# after one iteration with the parameters still at their starting values. mirt
# reports converged = TRUE regardless. Empirically on this data, matrices up
# to 4,000 items estimate normally, while HellaSwag at 8,692 and the pooled
# MMLU matrix at 14,035 do not move off their starting values at all. TAM
# fails on the same matrices with a variance-estimation error, and mirt's
# MHRM estimator exhausts memory, so this is a property of the problem rather
# than of one implementation.
#
# The threshold is set well below the observed failure region. Matrices above
# it are calibrated in random blocks; see fit_in_blocks().
MAX_SINGLE_FIT_ITEMS <- 2000L

# Target block size for matrices that exceed the threshold. Validated two
# ways: on ARC, where a single fit is possible, blocked and whole-matrix
# calibration agree on 92.9 percent of strict flag decisions and give
# aggregate rates of 67.2 against 66.2 percent; on HellaSwag, two independent
# random block assignments agree on 94.5 percent of decisions and give 82.3
# against 83.8 percent. Block assignment is random rather than positional so
# that no block inherits a systematic difficulty ordering from the source
# file.
BLOCK_TARGET_ITEMS <- 1000L

BLOCK_ASSIGNMENT_SEED <- 20260806L

# ------------------------------------------------------------
# 1. CACHE KEYING HELPERS
# ------------------------------------------------------------

# A saved model is only valid for the exact matrix and specification
# that produced it. File existence alone proves nothing: preprocessing
# rules, package versions, and item filtering can all change while the
# filename stays the same. Every cached fit therefore carries a sidecar
# metadata record, and a cache is reused only on a full field match.

build_cache_metadata <- function(
  matrix_label,
  response_matrix,
  input_file,
  input_file_md5,
  standard_errors
) {
  list(
    matrix_label = matrix_label,
    n_models = nrow(
      response_matrix
    ),
    n_items = ncol(
      response_matrix
    ),
    item_names_md5 = digest(
      colnames(
        response_matrix
      ),
      algo = "md5"
    ),
    model_names_md5 = digest(
      rownames(
        response_matrix
      ),
      algo = "md5"
    ),
    input_file = input_file,
    input_file_md5 = input_file_md5,
    itemtype = "Rasch",
    standard_errors = standard_errors,
    r_version = as.character(
      getRversion()
    ),
    mirt_version = as.character(
      packageVersion(
        "mirt"
      )
    ),
    creating_script = CREATING_SCRIPT
  )
}

# Fields compared when deciding whether a cache may be reused.
# The creation timestamp is deliberately excluded.
CACHE_KEY_FIELDS <- c(
  "matrix_label",
  "n_models",
  "n_items",
  "item_names_md5",
  "model_names_md5",
  "input_file",
  "input_file_md5",
  "itemtype",
  "standard_errors",
  "r_version",
  "mirt_version"
)

cache_mismatch_reason <- function(
  stored_metadata,
  current_metadata
) {
  for (field_name in CACHE_KEY_FIELDS) {
    stored_value <- as.character(
      stored_metadata[[field_name]]
    )

    current_value <- as.character(
      current_metadata[[field_name]]
    )

    if (
      length(stored_value) != 1
      ||
      length(current_value) != 1
      ||
      !identical(stored_value, current_value)
    ) {
      return(
        paste0(
          field_name,
          " changed (cached: ",
          paste(
            stored_value,
            collapse = ","
          ),
          "; current: ",
          paste(
            current_value,
            collapse = ","
          ),
          ")"
        )
      )
    }
  }

  NA_character_
}

model_converged <- function(
  fitted_model
) {
  convergence_value <- tryCatch(
    {
      as.logical(
        extract.mirt(
          fitted_model,
          "converged"
        )
      )[[1]]
    },
    error = function(error_condition) {
      NA
    }
  )

  if (is.na(convergence_value)) {
    convergence_value <- tryCatch(
      {
        isTRUE(
          fitted_model@OptimInfo$converged
        )
      },
      error = function(error_condition) {
        NA
      }
    )
  }

  convergence_value
}

fit_or_load_rasch <- function(
  response_matrix,
  matrix_label,
  input_file,
  input_file_md5,
  standard_errors = FALSE
) {
  model_path <- file.path(
    "results",
    "fits",
    paste0(
      matrix_label,
      "_rasch.rds"
    )
  )

  metadata_path <- file.path(
    "results",
    "fits",
    paste0(
      matrix_label,
      "_rasch_meta.json"
    )
  )

  current_metadata <- build_cache_metadata(
    matrix_label = matrix_label,
    response_matrix = response_matrix,
    input_file = input_file,
    input_file_md5 = input_file_md5,
    standard_errors = standard_errors
  )

  cache_status <- "miss_absent"

  if (
    file.exists(model_path)
    &&
    file.exists(metadata_path)
  ) {
    stored_metadata <- tryCatch(
      {
        fromJSON(
          metadata_path,
          simplifyVector = TRUE
        )
      },
      error = function(error_condition) {
        NULL
      }
    )

    if (is.null(stored_metadata)) {
      cache_status <- "miss_unreadable_metadata"
    } else {
      mismatch <- cache_mismatch_reason(
        stored_metadata,
        current_metadata
      )

      if (is.na(mismatch)) {
        cache_status <- "hit"
      } else {
        cache_status <- paste0(
          "miss_stale: ",
          mismatch
        )
      }
    }
  } else if (file.exists(model_path)) {
    cache_status <- "miss_no_metadata"
  }

  if (identical(cache_status, "hit")) {
    cat(
      "  Cache hit; loading",
      model_path,
      "\n"
    )

    return(
      list(
        fit = readRDS(
          model_path
        ),
        cache_status = cache_status,
        elapsed_seconds = NA_real_
      )
    )
  }

  cat(
    "  Cache",
    cache_status,
    "- fitting Rasch model...\n"
  )

  fit_timing <- system.time({
    fitted_model <- mirt(
      data = response_matrix,
      model = 1,
      itemtype = "Rasch",
      SE = standard_errors,
      verbose = FALSE
    )
  })

  convergence_value <- model_converged(
    fitted_model
  )

  if (!isTRUE(convergence_value)) {
    stop(
      "Rasch model did not converge for: ",
      matrix_label
    )
  }

  # The reported convergence flag is not sufficient on its own. On matrices
  # with several thousand items the marginal likelihood underflows, the
  # M-step cannot compute a direction, EM halts after a single iteration
  # with every parameter still at its starting value, and mirt nonetheless
  # reports converged = TRUE. The signature is an iteration count of one,
  # confirmed by the fact that restarting from a different variance leaves
  # the estimate at wherever it began. Such a model is not a fit.
  n_iterations <- extract.mirt(
    fitted_model,
    "iterations"
  )

  if (n_iterations <= 1) {
    stop(
      "Rasch estimation halted after ",
      n_iterations,
      " iteration(s) for: ",
      matrix_label,
      ". The parameters are starting values, not estimates. This happens ",
      "when the marginal likelihood underflows at large item counts; fit ",
      "the matrix in blocks instead."
    )
  }

  saveRDS(
    fitted_model,
    model_path,
    compress = FALSE
  )

  current_metadata$created <- format(
    Sys.time(),
    "%Y-%m-%d %H:%M:%S %Z"
  )

  write_json(
    current_metadata,
    metadata_path,
    auto_unbox = TRUE,
    pretty = TRUE
  )

  cat(
    "  Fit converged in",
    round(
      unname(
        fit_timing[["elapsed"]]
      ),
      2
    ),
    "seconds; cached to",
    model_path,
    "\n"
  )

  list(
    fit = fitted_model,
    cache_status = cache_status,
    elapsed_seconds = unname(
      fit_timing[["elapsed"]]
    )
  )
}

# ------------------------------------------------------------
# 2. MATRIX PREPARATION AND SCREENING
# ------------------------------------------------------------

load_response_matrix <- function(
  csv_path
) {
  if (!file.exists(csv_path)) {
    stop(
      "Could not find benchmark CSV: ",
      csv_path
    )
  }

  benchmark_table <- fread(
    csv_path,
    showProgress = FALSE
  )

  if (ncol(benchmark_table) < 2) {
    stop(
      "The CSV must contain a model-name column and at least one item."
    )
  }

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

  rm(benchmark_table)
  invisible(gc())

  if (anyNA(response_matrix)) {
    stop(
      "Response matrix contains missing values: ",
      csv_path
    )
  }

  observed_values <- sort(
    unique(
      as.vector(
        response_matrix
      )
    )
  )

  if (!all(observed_values %in% c(0, 1))) {
    stop(
      "Response matrix contains values outside 0 and 1: ",
      paste(
        observed_values,
        collapse = ", "
      )
    )
  }

  response_matrix
}

# Constant items carry no item-response variation and cannot be
# estimated. They are removed and every removal is logged.

screen_constant_items <- function(
  response_matrix,
  matrix_label
) {
  item_totals <- colSums(
    response_matrix
  )

  keep_item <- (
    item_totals > 0
    &
    item_totals < nrow(response_matrix)
  )

  removed_names <- colnames(
    response_matrix
  )[
    !keep_item
  ]

  removed_totals <- item_totals[
    !keep_item
  ]

  constant_item_report <- if (
    length(removed_names) == 0
  ) {
    data.table(
      matrix_label = character(0),
      item = character(0),
      n_correct = numeric(0),
      n_models = numeric(0),
      reason = character(0)
    )
  } else {
    data.table(
      matrix_label = matrix_label,
      item = removed_names,
      n_correct = unname(
        removed_totals
      ),
      n_models = nrow(
        response_matrix
      ),
      reason = ifelse(
        removed_totals == 0,
        "No model answered correctly",
        "Every model answered correctly"
      )
    )
  }

  list(
    response_matrix = response_matrix[
      ,
      keep_item,
      drop = FALSE
    ],
    report = constant_item_report
  )
}

# Extreme-score models are a DIFFERENT case from constant items and are
# deliberately retained. Under marginal maximum likelihood the person
# distribution is integrated out, so abilities are not free parameters
# and an extreme response pattern still informs item calibration.
# Removing the strongest and weakest models would truncate the ability
# distribution and pull estimated item difficulties toward the middle.
# See notes/research_plan.md section 4.1.

detect_extreme_models <- function(
  response_matrix,
  matrix_label
) {
  model_scores <- rowSums(
    response_matrix
  )

  n_items <- ncol(
    response_matrix
  )

  is_extreme <- (
    model_scores == 0
    |
    model_scores == n_items
  )

  if (!any(is_extreme)) {
    return(
      data.table(
        matrix_label = character(0),
        model = character(0),
        score = numeric(0),
        n_items = numeric(0),
        pattern = character(0)
      )
    )
  }

  data.table(
    matrix_label = matrix_label,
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
    n_items = n_items,
    pattern = ifelse(
      model_scores[is_extreme] == 0,
      "All incorrect",
      "All correct"
    )
  )
}

# ------------------------------------------------------------
# 3. ITEM-FIT AUDIT
# ------------------------------------------------------------

# Both mean-square bands are always computed. The broad 0.5 to 1.5 band
# is the conventional productive range; the strict 0.8 to 1.2 band is
# Wright and Linacre's guidance for well-controlled multiple-choice
# formats. Which band is PRIMARY depends on response format and is
# applied at reporting time, not here.
#
# Direction matters and is recorded separately: a mean-square above the
# ceiling means the item is noisier than the model predicts (underfit),
# while one below the floor means it is more predictable than the model
# expects (overfit), which usually signals redundancy or local
# dependence. The two have different implications for anchor selection.
#
# Boundary handling follows the flag rules fixed in Week 1: the broad
# band includes its endpoints in the flag, the strict band excludes
# them. For a continuous statistic the distinction has no practical
# effect, but it is kept verbatim so that flag counts stay comparable
# with the simulation code.

audit_item_fit <- function(
  fitted_model,
  matrix_label
) {
  item_fit <- as.data.table(
    itemfit(
      fitted_model,
      fit_stats = "infit",
      method = PERSON_METHOD
    )
  )

  required_columns <- c(
    "item",
    "infit",
    "outfit"
  )

  if (!all(required_columns %in% names(item_fit))) {
    stop(
      "Item-fit output is missing required columns for: ",
      matrix_label
    )
  }

  # Checking that the columns EXIST is not enough. When EAP underflowed on
  # HellaSwag, itemfit returned the right column names filled entirely with
  # NaN, the comparisons against the bands silently evaluated to TRUE, and
  # the benchmark reported a 100 percent flag rate that looked like a result.
  # These checks make that failure mode loud.

  n_nonfinite <- sum(
    !is.finite(item_fit$infit)
    |
    !is.finite(item_fit$outfit)
  )

  if (n_nonfinite > 0) {
    stop(
      "Item fit produced ",
      n_nonfinite,
      " non-finite value(s) of ",
      nrow(item_fit),
      " for: ",
      matrix_label,
      ". A person-likelihood underflow is the usual cause at large item ",
      "counts; check the estimation method."
    )
  }

  if (
    var(item_fit$infit) == 0
    ||
    var(item_fit$outfit) == 0
  ) {
    stop(
      "Item fit returned a constant statistic across all items for: ",
      matrix_label,
      ". This indicates a degenerate computation, not real data."
    )
  }

  item_fit[
    ,
    `:=`(
      matrix_label = matrix_label,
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

  item_fit
}

# ------------------------------------------------------------
# 4. FULL AUDIT OF ONE MATRIX
# ------------------------------------------------------------

audit_one_matrix <- function(
  response_matrix,
  matrix_label,
  input_file,
  input_file_md5
) {
  original_item_count <- ncol(
    response_matrix
  )

  screening <- screen_constant_items(
    response_matrix,
    matrix_label
  )

  response_matrix <- screening$response_matrix

  cat(
    "  Models:",
    nrow(response_matrix),
    "| items:",
    original_item_count,
    "->",
    ncol(response_matrix),
    "after removing",
    nrow(screening$report),
    "constant\n"
  )

  if (ncol(response_matrix) < 2) {
    stop(
      "Too few nonconstant items remain to fit: ",
      matrix_label
    )
  }

  extreme_models <- detect_extreme_models(
    response_matrix,
    matrix_label
  )

  if (nrow(extreme_models) > 0) {
    cat(
      "  Extreme-score models detected:",
      nrow(extreme_models),
      "(retained by policy)\n"
    )
  }

  n_retained_items <- ncol(
    response_matrix
  )

  item_fit_timing <- system.time({
    if (n_retained_items <= MAX_SINGLE_FIT_ITEMS) {

      fit_result <- fit_or_load_rasch(
        response_matrix = response_matrix,
        matrix_label = matrix_label,
        input_file = input_file,
        input_file_md5 = input_file_md5
      )

      cat(
        "  Computing infit and outfit...\n"
      )

      item_fit <- audit_item_fit(
        fit_result$fit,
        matrix_label
      )

      item_fit[
        ,
        block := 1L
      ]

      n_blocks_used <- 1L

      rm(fit_result)

    } else {

      # Too long to estimate as one model. Calibrate in random blocks, each
      # comfortably inside the range where estimation is well behaved. The
      # same 395 models answer every block, so the blocks share a person
      # population by construction; only the latent scale is re-identified
      # per block, which item fit statistics are insensitive to because they
      # are computed from standardised residuals within a calibration.
      n_blocks_used <- as.integer(
        ceiling(
          n_retained_items / BLOCK_TARGET_ITEMS
        )
      )

      cat(
        "  Matrix exceeds",
        MAX_SINGLE_FIT_ITEMS,
        "items; calibrating in",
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
          length.out = n_retained_items
        )
      )

      block_results <- list()

      for (block_index in seq_len(n_blocks_used)) {
        block_matrix <- response_matrix[
          ,
          block_assignment == block_index,
          drop = FALSE
        ]

        # Screen again inside the block: an item that varies across the full
        # item set can still be constant among the models that a given block
        # separates, and mirt cannot estimate it.
        block_totals <- colSums(
          block_matrix
        )

        block_keep <- (
          block_totals > 0
          &
          block_totals < nrow(block_matrix)
        )

        block_matrix <- block_matrix[
          ,
          block_keep,
          drop = FALSE
        ]

        block_label <- sprintf(
          "%s_block%02d",
          matrix_label,
          block_index
        )

        block_fit <- fit_or_load_rasch(
          response_matrix = block_matrix,
          matrix_label = block_label,
          input_file = input_file,
          input_file_md5 = input_file_md5
        )

        block_item_fit <- audit_item_fit(
          block_fit$fit,
          matrix_label
        )

        block_item_fit[
          ,
          block := block_index
        ]

        block_results[[block_index]] <- block_item_fit

        rm(block_fit, block_matrix)
        invisible(gc())
      }

      item_fit <- rbindlist(
        block_results,
        fill = TRUE
      )
    }
  })

  fit_result <- list(
    cache_status = if (
      n_blocks_used > 1L
    ) {
      paste0(
        "blocked (",
        n_blocks_used,
        ")"
      )
    } else {
      "single"
    },
    elapsed_seconds = NA_real_
  )

  # Under a single fit every retained item must appear exactly once. Under
  # blocked calibration a few items can additionally drop out because they
  # are constant within their own block, so the count may be lower; it must
  # never be higher, and no item may appear twice.
  if (n_blocks_used == 1L) {
    if (nrow(item_fit) != n_retained_items) {
      stop(
        "Item-fit rows do not match retained item count for: ",
        matrix_label
      )
    }
  } else {
    if (nrow(item_fit) > n_retained_items) {
      stop(
        "Blocked calibration produced more item-fit rows than items for: ",
        matrix_label
      )
    }

    if (anyDuplicated(item_fit$item) > 0) {
      stop(
        "Blocked calibration assigned an item to more than one block for: ",
        matrix_label
      )
    }

    n_dropped_in_blocks <- n_retained_items - nrow(item_fit)

    if (n_dropped_in_blocks > 0) {
      cat(
        "  Items dropped as constant within their block:",
        n_dropped_in_blocks,
        "\n"
      )
    }
  }

  cat(
    "  Flagged broad:",
    sum(item_fit$flag_broad),
    sprintf(
      "(%.1f%%)",
      100 * mean(item_fit$flag_broad)
    ),
    "| strict:",
    sum(item_fit$flag_strict),
    sprintf(
      "(%.1f%%)",
      100 * mean(item_fit$flag_strict)
    ),
    "\n"
  )

  list(
    item_fit = item_fit,
    constant_items = screening$report,
    extreme_models = extreme_models,
    timing = data.table(
      matrix_label = matrix_label,
      n_models = nrow(
        response_matrix
      ),
      n_items_original = original_item_count,
      n_items_retained = ncol(
        response_matrix
      ),
      n_constant_removed = nrow(
        screening$report
      ),
      n_extreme_models = nrow(
        extreme_models
      ),
      n_blocks = n_blocks_used,
      cache_status = fit_result$cache_status,
      fit_seconds = fit_result$elapsed_seconds,
      itemfit_seconds = unname(
        item_fit_timing[["elapsed"]]
      )
    )
  )
}

# ------------------------------------------------------------
# 5. RUN THE FIVE NON-MMLU BENCHMARKS
# ------------------------------------------------------------

# These are described as non-MMLU benchmarks, not as single-construct
# benchmarks. Whether each measures one dominant trait is exactly what
# the dimensionality analysis investigates; it is not assumed here.

overall_start <- Sys.time()

timing_records <- list()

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
    "Benchmark:",
    toupper(benchmark_name),
    "\n"
  )

  cat(
    "================================================\n"
  )

  csv_path <- file.path(
    "csv",
    paste0(
      benchmark_name,
      ".csv"
    )
  )

  csv_md5 <- unname(
    tools::md5sum(
      csv_path
    )
  )

  response_matrix <- load_response_matrix(
    csv_path
  )

  audit <- audit_one_matrix(
    response_matrix = response_matrix,
    matrix_label = benchmark_name,
    input_file = csv_path,
    input_file_md5 = csv_md5
  )

  fwrite(
    audit$item_fit,
    file.path(
      "results",
      paste0(
        "rq1_itemfit_",
        benchmark_name,
        ".csv"
      )
    )
  )

  fwrite(
    audit$constant_items,
    file.path(
      "results",
      paste0(
        "rq1_constant_items_",
        benchmark_name,
        ".csv"
      )
    )
  )

  fwrite(
    audit$extreme_models,
    file.path(
      "results",
      paste0(
        "rq1_extreme_models_",
        benchmark_name,
        ".csv"
      )
    )
  )

  timing_records[[benchmark_name]] <- audit$timing

  rm(response_matrix, audit)
  invisible(gc())
}

# ------------------------------------------------------------
# 6. RUN MMLU PER SUBJECT
# ------------------------------------------------------------

if ("mmlu" %in% requested_benchmarks) {
  cat(
    "\n================================================\n"
  )

  cat(
    "Benchmark: MMLU (per subject, 57 fits)\n"
  )

  cat(
    "================================================\n"
  )

  subject_map_path <- file.path(
    "csv",
    "mmlu_subject_map.csv"
  )

  if (!file.exists(subject_map_path)) {
    stop(
      "Missing MMLU subject map. Run python/prep_tinybenchmarks.py first."
    )
  }

  subject_map <- fread(
    subject_map_path
  )

  mmlu_csv_path <- file.path(
    "csv",
    "mmlu.csv"
  )

  mmlu_csv_md5 <- unname(
    tools::md5sum(
      mmlu_csv_path
    )
  )

  mmlu_matrix <- load_response_matrix(
    mmlu_csv_path
  )

  if (!identical(
    colnames(mmlu_matrix),
    subject_map$column_name
  )) {
    stop(
      "MMLU column names do not match the subject map. ",
      "Regenerate both with python/prep_tinybenchmarks.py."
    )
  }

  subject_names <- unique(
    subject_map$subject
  )

  cat(
    "Subjects to fit:",
    length(subject_names),
    "\n"
  )

  mmlu_item_fit <- list()
  mmlu_constant_items <- list()
  mmlu_extreme_models <- list()

  for (subject_index in seq_along(subject_names)) {
    subject_name <- subject_names[[subject_index]]

    subject_columns <- subject_map[
      subject == subject_name,
      column_name
    ]

    cat(
      "\n[",
      subject_index,
      "/",
      length(subject_names),
      "]",
      subject_name,
      "\n"
    )

    subject_matrix <- mmlu_matrix[
      ,
      subject_columns,
      drop = FALSE
    ]

    audit <- audit_one_matrix(
      response_matrix = subject_matrix,
      matrix_label = paste0(
        "mmlu_",
        subject_name
      ),
      input_file = mmlu_csv_path,
      input_file_md5 = mmlu_csv_md5
    )

    audit$item_fit[
      ,
      subject := subject_name
    ]

    if (nrow(audit$constant_items) > 0) {
      audit$constant_items[
        ,
        subject := subject_name
      ]
    }

    if (nrow(audit$extreme_models) > 0) {
      audit$extreme_models[
        ,
        subject := subject_name
      ]
    }

    audit$timing[
      ,
      subject := subject_name
    ]

    mmlu_item_fit[[subject_name]] <- audit$item_fit
    mmlu_constant_items[[subject_name]] <- audit$constant_items
    mmlu_extreme_models[[subject_name]] <- audit$extreme_models
    timing_records[[paste0("mmlu_", subject_name)]] <- audit$timing

    rm(subject_matrix, audit)
  }

  stacked_item_fit <- rbindlist(
    mmlu_item_fit,
    fill = TRUE
  )

  if (nrow(stacked_item_fit) < 1) {
    stop(
      "No MMLU item-fit rows were produced."
    )
  }

  fwrite(
    stacked_item_fit,
    file.path(
      "results",
      "rq1_itemfit_mmlu.csv"
    )
  )

  fwrite(
    rbindlist(
      mmlu_constant_items,
      fill = TRUE
    ),
    file.path(
      "results",
      "rq1_constant_items_mmlu.csv"
    )
  )

  fwrite(
    rbindlist(
      mmlu_extreme_models,
      fill = TRUE
    ),
    file.path(
      "results",
      "rq1_extreme_models_mmlu.csv"
    )
  )

  cat(
    "\nStacked MMLU item-fit rows:",
    nrow(stacked_item_fit),
    "across",
    length(
      unique(
        stacked_item_fit$subject
      )
    ),
    "subjects\n"
  )

  rm(mmlu_matrix)
  invisible(gc())
}

# ------------------------------------------------------------
# 7. TIMING AND SCREENING SUMMARY
# ------------------------------------------------------------

timing_summary <- rbindlist(
  timing_records,
  fill = TRUE
)

fwrite(
  timing_summary,
  file.path(
    "results",
    "rq1_fit_summary.csv"
  )
)

overall_end <- Sys.time()

cat(
  "\n================================================\n"
)

cat(
  "Matrices fit:",
  nrow(timing_summary),
  "\n"
)

cat(
  "Total elapsed minutes:",
  round(
    as.numeric(
      difftime(
        overall_end,
        overall_start,
        units = "mins"
      )
    ),
    2
  ),
  "\n"
)

cat(
  "Total extreme-score models detected (all retained):",
  sum(
    timing_summary$n_extreme_models
  ),
  "\n"
)

cat(
  "Total constant items removed:",
  sum(
    timing_summary$n_constant_removed
  ),
  "\n"
)

cat(
  "\nPASS: RQ1 fits and item-fit audits completed.\n"
)
