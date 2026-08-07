# Can MMLU be fit as a single unidimensional Rasch model?
#
# The per-subject design in R/fit_rq1.R was chosen on substantive grounds: one
# latent trait spanning abstract algebra, moral scenarios, professional law,
# and virology is not a defensible measurement claim. The intended sensitivity
# analysis was to fit the pooled 14,035-item matrix anyway and report what the
# indefensible assumption would have produced.
#
# That sensitivity cannot be run, and the reason is worth recording precisely,
# because it generalises beyond this project.
#
# Marginal maximum likelihood integrates over the person distribution, and
# each person's contribution to the likelihood is a product of one probability
# per item. At 14,035 items that product underflows to zero in double
# precision. The likelihood becomes uncomputable, the M-step cannot determine
# a direction, and EM terminates after a single iteration with every parameter
# still at its starting value. Critically, mirt reports converged = TRUE, and
# the returned object looks entirely normal: it has the right dimensions,
# plausible-looking item parameters, and no error.
#
# The diagnostic is to start the estimator from two different variances. A
# model that genuinely converged reaches the same solution from both. A model
# that never moved returns whatever it was given.
#
# This script runs that test and writes the result, so the claim in the paper
# rests on a reproducible artifact rather than an assertion.
#
# Usage:
#   Rscript R/mmlu_pooled_feasibility.R

suppressPackageStartupMessages({
  library(mirt)
  library(data.table)
})

for (output_directory in c("results", "notes")) {
  dir.create(
    output_directory,
    recursive = TRUE,
    showWarnings = FALSE
  )
}

STARTING_VARIANCES <- c(
  1.0,
  3.0
)

csv_path <- file.path(
  "csv",
  "mmlu.csv"
)

if (!file.exists(csv_path)) {
  stop(
    "Missing csv/mmlu.csv. Run python/prep_tinybenchmarks.py first."
  )
}

cat(
  "\nLoading the pooled MMLU matrix...\n"
)

mmlu_table <- fread(
  csv_path,
  showProgress = FALSE
)

response_matrix <- as.matrix(
  mmlu_table[
    ,
    -1,
    with = FALSE
  ]
)

storage.mode(response_matrix) <- "double"

rm(mmlu_table)
invisible(gc())

item_totals <- colSums(
  response_matrix
)

keep_item <- (
  item_totals > 0
  &
  item_totals < nrow(response_matrix)
)

response_matrix <- response_matrix[
  ,
  keep_item,
  drop = FALSE
]

cat(
  "Pooled matrix:",
  nrow(response_matrix),
  "models x",
  ncol(response_matrix),
  "items\n\n"
)

# ------------------------------------------------------------
# THE TEST
# ------------------------------------------------------------

attempt_from <- function(
  starting_variance
) {
  starting_values <- mirt(
    response_matrix,
    1,
    itemtype = "Rasch",
    pars = "values"
  )

  starting_values$value[
    starting_values$name == "COV_11"
  ] <- starting_variance

  started <- Sys.time()

  fitted_model <- suppressWarnings(
    mirt(
      response_matrix,
      1,
      itemtype = "Rasch",
      pars = starting_values,
      SE = FALSE,
      verbose = FALSE
    )
  )

  elapsed <- as.numeric(
    difftime(
      Sys.time(),
      started,
      units = "secs"
    )
  )

  parameter_table <- mod2values(
    fitted_model
  )

  final_variance <- parameter_table$value[
    parameter_table$name == "COV_11"
  ]

  result <- data.table(
    n_models = nrow(
      response_matrix
    ),
    n_items = ncol(
      response_matrix
    ),
    starting_variance = starting_variance,
    final_variance = final_variance,
    iterations = extract.mirt(
      fitted_model,
      "iterations"
    ),
    reported_converged = extract.mirt(
      fitted_model,
      "converged"
    ),
    log_likelihood = extract.mirt(
      fitted_model,
      "logLik"
    ),
    elapsed_seconds = elapsed
  )

  cat(
    sprintf(
      "start %.1f -> variance %.4f | iterations %d | mirt reports converged = %s | logLik %s | %.1fs\n",
      starting_variance,
      final_variance,
      result$iterations,
      result$reported_converged,
      format(
        round(
          result$log_likelihood,
          1
        )
      ),
      elapsed
    )
  )

  rm(fitted_model)
  invisible(gc())

  result
}

attempts <- rbindlist(
  lapply(
    STARTING_VARIANCES,
    attempt_from
  )
)

# The estimate is stuck if it simply returned each starting value.
stuck_at_start <- all(
  abs(
    attempts$final_variance - attempts$starting_variance
  ) < 1e-6
)

solutions_agree <- (
  diff(
    range(
      attempts$final_variance
    )
  ) < 0.05
)

attempts[
  ,
  verdict := fifelse(
    stuck_at_start,
    "NOT ESTIMABLE: parameters remained at their starting values",
    fifelse(
      solutions_agree,
      "estimable: both starts reached the same solution",
      "inconclusive: starts disagree but neither is stuck"
    )
  )
]

fwrite(
  attempts,
  file.path(
    "results",
    "rq1_mmlu_pooled_feasibility.csv"
  )
)

cat(
  "\n----------------------------------------------------------\n"
)

cat(
  "VERDICT:",
  attempts$verdict[[1]],
  "\n"
)

cat(
  "----------------------------------------------------------\n"
)

if (stuck_at_start) {
  cat(
    paste(
      "\nThe pooled MMLU model cannot be estimated with marginal maximum",
      "\nlikelihood at this item count. Note that mirt reported convergence",
      "\nin both attempts, so a pipeline that trusted the convergence flag",
      "\nwould have carried these starting values forward as if they were",
      "\nestimates. The per-subject design is therefore not merely preferable",
      "\non substantive grounds; it is the only one that can be computed.\n"
    )
  )
} else {
  cat(
    "\nThe pooled fit was estimable. Re-examine whether the per-subject",
    "\ndesign still needs to be the primary analysis on numerical grounds",
    "\n(the substantive argument is unaffected).\n"
  )
}

cat(
  "\nPASS: pooled MMLU feasibility test completed.\n"
)
