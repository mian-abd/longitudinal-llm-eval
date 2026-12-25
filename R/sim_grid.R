# Run the Simulation Insurance experiment over a parameter grid.
#
# Smoke test:
#   Rscript R/sim_grid.R smoke
#
# Full experiment:
#   Rscript R/sim_grid.R full

suppressPackageStartupMessages({
  library(mirt)
  library(equateIRT)
  library(data.table)
  library(future)
  library(future.apply)
  library(ggplot2)
})

arguments <- commandArgs(
  trailingOnly = TRUE
)

run_mode <- if (
  length(arguments) == 0
) {
  "smoke"
} else {
  tolower(
    arguments[[1]]
  )
}

if (!run_mode %in% c("smoke", "full", "threshold")) {
  stop(
    "Run mode must be 'smoke', 'full', or 'threshold'."
  )
}

n_repetitions <- if (
  run_mode == "smoke"
) {
  3L
} else {
  200L
}

dir.create(
  "results",
  recursive = TRUE,
  showWarnings = FALSE
)

dir.create(
  "figures",
  recursive = TRUE,
  showWarnings = FALSE
)

dir.create(
  "notes",
  recursive = TRUE,
  showWarnings = FALSE
)

# ------------------------------------------------------------
# 1. HELPER FOR CONVERGENCE
# ------------------------------------------------------------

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

# ------------------------------------------------------------
# 2. ONE COMPLETE REPLICATION
# ------------------------------------------------------------

run_one <- function(
  n_anchor,
  N_models,
  mu_shift,
  sd_group_B = 1,
  n_unique = 20,
  item_seed,
  response_seed
) {
  # Generate item parameters from a fixed seed.
  #
  # If response resampling is necessary, these item parameters
  # stay unchanged. Only the sampled responses change.
  set.seed(
    item_seed
  )

  anchor_difficulties <- sort(
    rnorm(
      n_anchor
    )
  )

  unique_A_difficulties <- rnorm(
    n_unique
  )

  unique_B_difficulties <- rnorm(
    n_unique
  )

  slopes_A <- matrix(
    1,
    nrow = n_anchor + n_unique,
    ncol = 1
  )

  slopes_B <- matrix(
    1,
    nrow = n_anchor + n_unique,
    ncol = 1
  )

  intercepts_A <- matrix(
    -c(
      anchor_difficulties,
      unique_A_difficulties
    ),
    ncol = 1
  )

  intercepts_B <- matrix(
    -c(
      anchor_difficulties,
      unique_B_difficulties
    ),
    ncol = 1
  )

  # Use a separate seed for response generation.
  set.seed(
    response_seed
  )

  data_A <- simdata(
    a = slopes_A,
    d = intercepts_A,
    N = N_models,
    itemtype = "dich",
    mu = 0,
    sigma = matrix(1)
  )

  # simdata() in mirt 1.46.1 draws responses without advancing R's random
  # number state, so a second call would reuse the first call's random numbers
  # and correlate the two groups. Group B therefore gets its own seed.
  # See log.md, X-004.
  set.seed(
    response_seed + 1000000000L
  )

  data_B <- simdata(
    a = slopes_B,
    d = intercepts_B,
    N = N_models,
    itemtype = "dich",
    mu = mu_shift,
    sigma = matrix(
      sd_group_B ^ 2
    )
  )

  anchor_names <- paste0(
    "A",
    seq_len(n_anchor)
  )

  colnames(data_A) <- c(
    anchor_names,
    paste0(
      "U",
      seq_len(n_unique)
    )
  )

  colnames(data_B) <- c(
    anchor_names,
    paste0(
      "V",
      seq_len(n_unique)
    )
  )

  # Check for items answered identically by every simulated model.
  #
  # mirt cannot estimate an item when all responses are 0
  # or when all responses are 1.
  totals_A <- colSums(
    data_A
  )

  totals_B <- colSums(
    data_B
  )

  constant_A <- colnames(
    data_A
  )[
    totals_A == 0
    |
    totals_A == nrow(data_A)
  ]

  constant_B <- colnames(
    data_B
  )[
    totals_B == 0
    |
    totals_B == nrow(data_B)
  ]

  if (
    length(constant_A) > 0
    ||
    length(constant_B) > 0
  ) {
    stop(
      paste0(
        "NONESTIMABLE_CONSTANT_ITEMS: ",
        "Form A = [",
        paste(
          constant_A,
          collapse = ", "
        ),
        "]; Form B = [",
        paste(
          constant_B,
          collapse = ", "
        ),
        "]"
      )
    )
  }

  # Standard errors are intentionally omitted in the grid.
  # The grid needs point estimates of A and B, not link SEs.
  model_A <- mirt(
    data_A,
    1,
    itemtype = "Rasch",
    SE = FALSE,
    verbose = FALSE
  )

  model_B <- mirt(
    data_B,
    1,
    itemtype = "Rasch",
    SE = FALSE,
    verbose = FALSE
  )

  converged_A <- model_converged(
    model_A
  )

  converged_B <- model_converged(
    model_B
  )

  if (identical(converged_A, FALSE)) {
    stop(
      "Form A model did not converge."
    )
  }

  if (identical(converged_B, FALSE)) {
    stop(
      "Form B model did not converge."
    )
  }

  linking_models <- modIRT(
    est.mods = list(
      model_A,
      model_B
    ),
    names = c(
      "formA",
      "formB"
    ),
    display = FALSE
  )

  link_SL <- direc(
    mods = linking_models,
    which = c(
      "formA",
      "formB"
    ),
    method = "Stocking-Lord"
  )

  link_HB <- direc(
    mods = linking_models,
    which = c(
      "formA",
      "formB"
    ),
    method = "Haebara"
  )

  data.table(
    success = TRUE,
    error = NA_character_,
    requested_seed = item_seed,
    response_seed = response_seed,
    n_anchor = n_anchor,
    N_models = N_models,
    mu_shift = mu_shift,
    sd_group_B = sd_group_B,
    n_unique = n_unique,
    converged_A = converged_A,
    converged_B = converged_B,
    A_true = 1,
    B_true = -mu_shift,
    A_SL = link_SL$A,
    B_SL = link_SL$B,
    A_HB = link_HB$A,
    B_HB = link_HB$B
  )
}

# ------------------------------------------------------------
# 3. SAFE WRAPPER WITH CONTROLLED RESPONSE RESAMPLING
# ------------------------------------------------------------

safe_run_one <- function(
  n_anchor,
  N_models,
  mu_shift,
  repetition,
  seed,
  max_attempts = 50L
) {
  last_error <- NA_character_
  last_response_seed <- NA_integer_

  for (
    attempt_number in seq_len(max_attempts)
  ) {
    # The requested seed fixes the item parameters.
    #
    # Each retry uses a distinct response seed while leaving
    # the item parameters and experimental condition unchanged.
    response_seed <- (
      seed
      +
      (
        attempt_number - 1L
      ) * 100000L
    )

    last_response_seed <- response_seed

    outcome <- tryCatch(
      {
        run_one(
          n_anchor = n_anchor,
          N_models = N_models,
          mu_shift = mu_shift,
          item_seed = seed,
          response_seed = response_seed
        )
      },
      error = function(error_condition) {
        error_condition
      }
    )

    if (!inherits(outcome, "error")) {
      outcome[
        ,
        repetition := repetition
      ]

      outcome[
        ,
        attempts := attempt_number
      ]

      outcome[
        ,
        resampled_for_constant_items := (
          attempt_number > 1L
        )
      ]

      return(
        outcome
      )
    }

    last_error <- conditionMessage(
      outcome
    )

    recoverable_constant_item_error <- startsWith(
      last_error,
      "NONESTIMABLE_CONSTANT_ITEMS:"
    )

    # Only the known finite-sample constant-item condition
    # is eligible for automatic response resampling.
    #
    # Programming errors, linking errors, and other failures
    # are returned immediately rather than hidden.
    if (!recoverable_constant_item_error) {
      return(
        data.table(
          success = FALSE,
          error = last_error,
          requested_seed = seed,
          response_seed = response_seed,
          attempts = attempt_number,
          resampled_for_constant_items = (
            attempt_number > 1L
          ),
          n_anchor = n_anchor,
          N_models = N_models,
          mu_shift = mu_shift,
          sd_group_B = 1,
          n_unique = 20,
          converged_A = NA,
          converged_B = NA,
          A_true = 1,
          B_true = -mu_shift,
          A_SL = NA_real_,
          B_SL = NA_real_,
          A_HB = NA_real_,
          B_HB = NA_real_,
          repetition = repetition
        )
      )
    }
  }

  # Reaching here means every response draw contained at least
  # one nonestimable item.
  data.table(
    success = FALSE,
    error = paste0(
      "Exceeded ",
      max_attempts,
      " response-generation attempts. Last error: ",
      last_error
    ),
    requested_seed = seed,
    response_seed = last_response_seed,
    attempts = max_attempts,
    resampled_for_constant_items = TRUE,
    n_anchor = n_anchor,
    N_models = N_models,
    mu_shift = mu_shift,
    sd_group_B = 1,
    n_unique = 20,
    converged_A = NA,
    converged_B = NA,
    A_true = 1,
    B_true = -mu_shift,
    A_SL = NA_real_,
    B_SL = NA_real_,
    A_HB = NA_real_,
    B_HB = NA_real_,
    repetition = repetition
  )
}

# ------------------------------------------------------------
# 4. CREATE THE GRID
# ------------------------------------------------------------

simulation_grid <- if (
  run_mode == "threshold"
) {
  CJ(
    n_anchor = c(
      5L,
      10L,
      20L,
      40L
    ),
    N_models = c(
      600L,
      800L,
      1000L,
      1600L
    ),
    mu_shift = 0.5,
    repetition = seq_len(
      n_repetitions
    )
  )
} else {
  CJ(
    n_anchor = c(
      5L,
      10L,
      20L,
      40L
    ),
    N_models = c(
      50L,
      100L,
      395L
    ),
    mu_shift = c(
      0.0,
      0.5,
      1.0
    ),
    repetition = seq_len(
      n_repetitions
    )
  )
}

simulation_grid[
  ,
  seed := 20260000L + .I
]

cat(
  "\nRun mode:",
  run_mode,
  "\n"
)

cat(
  "Repetitions per cell:",
  n_repetitions,
  "\n"
)

cat(
  "Total replications:",
  nrow(simulation_grid),
  "\n"
)

cat(
  "Total Rasch model fits:",
  2 * nrow(simulation_grid),
  "\n"
)

# ------------------------------------------------------------
# 5. CONFIGURE PARALLEL WORKERS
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
  "Parallel workers:",
  worker_count,
  "\n"
)

future::plan(
  future::multisession,
  workers = worker_count
)

overall_start <- Sys.time()

result_list <- future_lapply(
  seq_len(
    nrow(simulation_grid)
  ),
  function(row_number) {
    grid_row <- simulation_grid[
      row_number
    ]

    safe_run_one(
      n_anchor = grid_row$n_anchor[[1]],
      N_models = grid_row$N_models[[1]],
      mu_shift = grid_row$mu_shift[[1]],
      repetition = grid_row$repetition[[1]],
      seed = grid_row$seed[[1]]
    )
  },
  future.seed = TRUE
)

future::plan(
  future::sequential
)

overall_end <- Sys.time()

raw_results <- rbindlist(
  result_list,
  fill = TRUE
)

elapsed_minutes <- as.numeric(
  difftime(
    overall_end,
    overall_start,
    units = "mins"
  )
)

cat(
  "Total elapsed minutes:",
  round(
    elapsed_minutes,
    3
  ),
  "\n"
)

# ------------------------------------------------------------
# 6. SAVE RAW RESULTS AND CHECK FAILURES
# ------------------------------------------------------------

raw_result_path <- file.path(
  "results",
  paste0(
    "simulation_grid_",
    run_mode,
    "_raw.csv"
  )
)

fwrite(
  raw_results,
  raw_result_path
)

failure_results <- raw_results[
  success == FALSE
]

failure_path <- file.path(
  "results",
  paste0(
    "simulation_grid_",
    run_mode,
    "_failures.csv"
  )
)

fwrite(
  failure_results,
  failure_path
)

cat(
  "Failed replications:",
  nrow(failure_results),
  "\n"
)

if (nrow(failure_results) > 0) {
  print(
    failure_results
  )

  stop(
    "At least one simulation replication failed. Do not run the full grid."
  )
}

# ------------------------------------------------------------
# 7. PUT STOCKING-LORD AND HAEBARA IN LONG FORMAT
# ------------------------------------------------------------

results_SL <- raw_results[
  ,
  .(
    method = "Stocking-Lord",
    requested_seed,
    response_seed,
    attempts,
    resampled_for_constant_items,
    repetition,
    n_anchor,
    N_models,
    mu_shift,
    sd_group_B,
    A_true,
    B_true,
    A_hat = A_SL,
    B_hat = B_SL
  )
]

results_HB <- raw_results[
  ,
  .(
    method = "Haebara",
    requested_seed,
    response_seed,
    attempts,
    resampled_for_constant_items,
    repetition,
    n_anchor,
    N_models,
    mu_shift,
    sd_group_B,
    A_true,
    B_true,
    A_hat = A_HB,
    B_hat = B_HB
  )
]

long_results <- rbindlist(
  list(
    results_SL,
    results_HB
  )
)

# ------------------------------------------------------------
# 8. CALCULATE BIAS, RMSE, AND ESTIMABILITY DIAGNOSTICS
# ------------------------------------------------------------

cell_diagnostics <- raw_results[
  ,
  .(
    requested_replications = .N,
    replications_resampled = sum(
      resampled_for_constant_items
    ),
    resampling_rate = mean(
      resampled_for_constant_items
    ),
    mean_attempts = mean(
      attempts
    ),
    maximum_attempts_used = max(
      attempts
    )
  ),
  by = .(
    n_anchor,
    N_models,
    mu_shift,
    sd_group_B
  )
]

summary_results <- long_results[
  ,
  .(
    replications = .N,
    mean_A_hat = mean(A_hat),
    mean_B_hat = mean(B_hat),
    bias_A = mean(
      A_hat - A_true
    ),
    rmse_A = sqrt(
      mean(
        (
          A_hat - A_true
        ) ^ 2
      )
    ),
    bias_B = mean(
      B_hat - B_true
    ),
    rmse_B = sqrt(
      mean(
        (
          B_hat - B_true
        ) ^ 2
      )
    )
  ),
  by = .(
    method,
    n_anchor,
    N_models,
    mu_shift,
    sd_group_B
  )
]

summary_results <- merge(
  summary_results,
  cell_diagnostics,
  by = c(
    "n_anchor",
    "N_models",
    "mu_shift",
    "sd_group_B"
  ),
  all.x = TRUE
)

setorder(
  summary_results,
  method,
  mu_shift,
  n_anchor,
  N_models
)

summary_path <- file.path(
  "results",
  paste0(
    "simulation_grid_",
    run_mode,
    "_summary.csv"
  )
)

fwrite(
  summary_results,
  summary_path
)

cat(
  "\nResponse-resampling diagnostics:\n"
)

cat(
  "Replications requiring at least one retry:",
  sum(
    raw_results$resampled_for_constant_items
  ),
  "\n"
)

cat(
  "Maximum attempts used by any replication:",
  max(
    raw_results$attempts
  ),
  "\n"
)

cat(
  "\nSimulation summary:\n"
)

print(
  summary_results
)

# ------------------------------------------------------------
# 9. CREATE FIGURE 4
# ------------------------------------------------------------

figure_data <- summary_results[
  method == "Stocking-Lord"
  &
  mu_shift == 0.5
]

figure_object <- ggplot(
  figure_data,
  aes(
    x = factor(n_anchor),
    y = factor(N_models),
    fill = rmse_B
  )
) +
  geom_tile() +
  geom_text(
    aes(
      label = round(
        rmse_B,
        3
      )
    )
  ) +
  scale_fill_viridis_c(
    direction = -1
  ) +
  labs(
    x = "Anchor items",
    y = "Number of models",
    fill = "RMSE(B)",
    title = paste0(
      "Simulation Insurance: RMSE of B, mu = 0.5 (",
      run_mode,
      ")"
    )
  ) +
  theme_minimal()

figure_path <- switch(
  run_mode,
  smoke = "figures/fig4_rmse_B_smoke.png",
  full = "figures/fig4_rmse_B.png",
  threshold = "figures/fig4b_threshold_rmse_B.png"
)

ggsave(
  filename = figure_path,
  plot = figure_object,
  width = 7,
  height = 5,
  dpi = 150
)

cat(
  "Saved figure:",
  figure_path,
  "\n"
)

# ------------------------------------------------------------
# 10. FIND CELLS BELOW THE TARGET RMSE
# ------------------------------------------------------------

target_rmse <- 0.05

qualified_cells <- summary_results[
  method == "Stocking-Lord"
  &
  mu_shift == 0.5
  &
  rmse_B < target_rmse
][
  order(
    n_anchor,
    N_models
  )
]

recommendation_path <- file.path(
  "results",
  paste0(
    "simulation_grid_",
    run_mode,
    "_qualified_cells.txt"
  )
)

if (nrow(qualified_cells) == 0) {
  recommendation_text <- paste(
    "No Stocking-Lord cell with mu_shift = 0.5",
    "achieved RMSE(B) below",
    target_rmse
  )
} else {
  recommendation_text <- paste(
    capture.output(
      print(
        qualified_cells
      )
    ),
    collapse = "\n"
  )
}

writeLines(
  recommendation_text,
  recommendation_path
)

cat(
  "\nCells with RMSE(B) below",
  target_rmse,
  ":\n"
)

print(
  qualified_cells
)

cat(
  "\nPASS:",
  toupper(run_mode),
  "simulation grid completed without failed replications.\n"
)
