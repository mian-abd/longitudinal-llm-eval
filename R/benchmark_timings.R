# Measure real Rasch-model fitting time for one benchmark.
#
# Usage:
#   Rscript R/benchmark_timings.R arc
#   Rscript R/benchmark_timings.R mmlu

suppressPackageStartupMessages({
  library(data.table)
  library(mirt)
})

# ------------------------------------------------------------
# 1. READ THE COMMAND-LINE ARGUMENT
# ------------------------------------------------------------

arguments <- commandArgs(
  trailingOnly = TRUE
)

if (length(arguments) != 1) {
  stop(
    paste(
      "Supply exactly one benchmark name.",
      "Example: Rscript R/benchmark_timings.R arc"
    )
  )
}

benchmark_name <- tolower(
  arguments[[1]]
)

csv_path <- file.path(
  "csv",
  paste0(
    benchmark_name,
    ".csv"
  )
)

if (!file.exists(csv_path)) {
  stop(
    "Could not find benchmark CSV: ",
    csv_path
  )
}

dir.create(
  "results",
  recursive = TRUE,
  showWarnings = FALSE
)

dir.create(
  file.path(
    "results",
    "fits"
  ),
  recursive = TRUE,
  showWarnings = FALSE
)

dir.create(
  "notes",
  recursive = TRUE,
  showWarnings = FALSE
)

# ------------------------------------------------------------
# 2. LOAD THE RESPONSE MATRIX
# ------------------------------------------------------------

cat(
  "\nLoading benchmark:",
  benchmark_name,
  "\n"
)

cat(
  "CSV path:",
  csv_path,
  "\n"
)

benchmark_table <- fread(
  csv_path,
  showProgress = TRUE
)

if (ncol(benchmark_table) < 2) {
  stop(
    "The CSV must contain a model-name column and at least one item."
  )
}

model_names <- benchmark_table[[1]]

response_table <- benchmark_table[
  ,
  -1,
  with = FALSE
]

response_matrix <- as.matrix(
  response_table
)

storage.mode(
  response_matrix
) <- "double"

rownames(
  response_matrix
) <- make.unique(
  as.character(
    model_names
  )
)

rm(
  benchmark_table,
  response_table
)

invisible(
  gc()
)

cat(
  "Original dimensions:",
  nrow(response_matrix),
  "models x",
  ncol(response_matrix),
  "items\n"
)

# ------------------------------------------------------------
# 3. VALIDATE THE DATA
# ------------------------------------------------------------

if (anyNA(response_matrix)) {
  stop(
    benchmark_name,
    " contains missing values."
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
    benchmark_name,
    " contains values outside 0 and 1: ",
    paste(
      observed_values,
      collapse = ", "
    )
  )
}

cat(
  "Observed response values:",
  paste(
    observed_values,
    collapse = ", "
  ),
  "\n"
)

# ------------------------------------------------------------
# 4. REMOVE CONSTANT ITEMS
# ------------------------------------------------------------

item_totals <- colSums(
  response_matrix
)

keep_item <- (
  item_totals > 0
  &
  item_totals < nrow(response_matrix)
)

removed_item_names <- colnames(
  response_matrix
)[
  !keep_item
]

constant_item_report <- data.table(
  benchmark = benchmark_name,
  item = removed_item_names,
  reason = "All responses were identical"
)

constant_item_path <- file.path(
  "results",
  paste0(
    benchmark_name,
    "_constant_items.csv"
  )
)

fwrite(
  constant_item_report,
  constant_item_path
)

response_matrix <- response_matrix[
  ,
  keep_item,
  drop = FALSE
]

cat(
  "Constant items removed:",
  length(removed_item_names),
  "\n"
)

cat(
  "Retained dimensions:",
  nrow(response_matrix),
  "models x",
  ncol(response_matrix),
  "items\n"
)

if (ncol(response_matrix) < 2) {
  stop(
    "Too few nonconstant items remain for model fitting."
  )
}

# ------------------------------------------------------------
# 5. FIT THE RASCH MODEL
# ------------------------------------------------------------

set.seed(
  2026
)

cat(
  "\nStarting Rasch fit with SE = FALSE...\n"
)

fit_timing <- system.time({
  rasch_fit <- mirt(
    data = response_matrix,
    model = 1,
    itemtype = "Rasch",
    SE = FALSE,
    verbose = FALSE
  )
})

converged <- tryCatch(
  {
    as.logical(
      extract.mirt(
        rasch_fit,
        "converged"
      )
    )[[1]]
  },
  error = function(error_condition) {
    NA
  }
)

if (is.na(converged)) {
  converged <- tryCatch(
    {
      isTRUE(
        rasch_fit@OptimInfo$converged
      )
    },
    error = function(error_condition) {
      NA
    }
  )
}

cat(
  "Converged:",
  converged,
  "\n"
)

cat(
  "Elapsed seconds:",
  unname(
    fit_timing[["elapsed"]]
  ),
  "\n"
)

# ------------------------------------------------------------
# 6. SAVE THE FITTED MODEL
# ------------------------------------------------------------

model_path <- file.path(
  "results",
  "fits",
  paste0(
    benchmark_name,
    "_rasch.rds"
  )
)

saveRDS(
  rasch_fit,
  model_path,
  compress = FALSE
)

model_size_mb <- file.info(
  model_path
)$size / (1024 ^ 2)

cat(
  "Saved model:",
  model_path,
  "\n"
)

cat(
  "Saved model size:",
  round(
    model_size_mb,
    2
  ),
  "MB\n"
)

# ------------------------------------------------------------
# 7. SAVE A MACHINE-READABLE TIMING RECORD
# ------------------------------------------------------------

timing_record <- data.table(
  timestamp = format(
    Sys.time(),
    "%Y-%m-%d %H:%M:%S %Z"
  ),
  benchmark = benchmark_name,
  models = nrow(response_matrix),
  original_items = length(keep_item),
  retained_items = ncol(response_matrix),
  constant_items_removed = sum(!keep_item),
  standard_errors_requested = FALSE,
  converged = converged,
  user_seconds = unname(
    fit_timing[["user.self"]]
  ),
  system_seconds = unname(
    fit_timing[["sys.self"]]
  ),
  elapsed_seconds = unname(
    fit_timing[["elapsed"]]
  ),
  model_size_mb = model_size_mb,
  model_file = model_path
)

timing_summary_path <- file.path(
  "results",
  "benchmark_timings.csv"
)

if (file.exists(timing_summary_path)) {
  fwrite(
    timing_record,
    timing_summary_path,
    append = TRUE,
    col.names = FALSE
  )
} else {
  fwrite(
    timing_record,
    timing_summary_path
  )
}

# ------------------------------------------------------------
# 8. APPEND A HUMAN-READABLE NOTE
# ------------------------------------------------------------

timing_note <- c(
  "",
  paste0(
    "## Rasch timing: ",
    toupper(benchmark_name)
  ),
  "",
  paste0(
    "- Date: ",
    timing_record$timestamp
  ),
  paste0(
    "- Matrix used: ",
    timing_record$models,
    " models × ",
    timing_record$retained_items,
    " nonconstant items"
  ),
  paste0(
    "- Constant items removed: ",
    timing_record$constant_items_removed
  ),
  "- Standard errors requested: FALSE",
  paste0(
    "- Converged: ",
    timing_record$converged
  ),
  paste0(
    "- Elapsed time: ",
    round(
      timing_record$elapsed_seconds,
      3
    ),
    " seconds"
  ),
  paste0(
    "- Saved model: `",
    timing_record$model_file,
    "`"
  ),
  paste0(
    "- Saved model size: ",
    round(
      timing_record$model_size_mb,
      2
    ),
    " MB"
  ),
  ""
)

cat(
  paste(
    timing_note,
    collapse = "\n"
  ),
  file = "notes/timings.md",
  append = TRUE
)

if (identical(converged, FALSE)) {
  stop(
    "The Rasch model finished but did not converge."
  )
}

cat(
  "\nPASS:",
  toupper(benchmark_name),
  "Rasch timing and cached model were saved.\n"
)
