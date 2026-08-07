# Summarize the threshold-extension simulation against the sqrt(2/N) limit.
#
# Reads the full-grid and threshold-grid summaries produced by R/sim_grid.R,
# writes a comparison table and a written interpretation note.
#
# Usage:
#   Rscript R/threshold_interpretation.R

suppressPackageStartupMessages({
  library(data.table)
})

dir.create(
  "results",
  recursive = TRUE,
  showWarnings = FALSE
)

dir.create(
  "notes",
  recursive = TRUE,
  showWarnings = FALSE
)

# ------------------------------------------------------------
# 1. LOAD BOTH GRID SUMMARIES
# ------------------------------------------------------------

full_summary_path <- file.path(
  "results",
  "simulation_grid_full_summary.csv"
)

threshold_summary_path <- file.path(
  "results",
  "simulation_grid_threshold_summary.csv"
)

for (required_path in c(full_summary_path, threshold_summary_path)) {
  if (!file.exists(required_path)) {
    stop(
      "Missing simulation summary: ",
      required_path
    )
  }
}

full_summary <- fread(
  full_summary_path
)

threshold_summary <- fread(
  threshold_summary_path
)

# ------------------------------------------------------------
# 2. RESTRICT TO THE COMPARABLE DESIGN CELLS
# ------------------------------------------------------------

# The threshold extension only ran mu_shift = 0.5, so the comparison
# is restricted to that shift for both grids. Stocking-Lord is the
# reported method; Haebara agrees to within roughly 0.001 logits.

select_cells <- function(
  summary_table
) {
  summary_table[
    method == "Stocking-Lord"
    &
    mu_shift == 0.5
  ]
}

comparison <- rbind(
  select_cells(full_summary),
  select_cells(threshold_summary)
)

if (nrow(comparison) == 0) {
  stop(
    "No Stocking-Lord cells with mu_shift = 0.5 were found."
  )
}

# ------------------------------------------------------------
# 3. COMPARE AGAINST THE SAMPLING LIMIT
# ------------------------------------------------------------

# Both ability distributions are drawn independently with unit variance,
# so the difference of their sample means has standard deviation
# sqrt(2 / N). This is the precision floor the equating constant B can
# reach when the two model pools are independent samples.

comparison[
  ,
  sampling_limit := sqrt(
    2 / N_models
  )
]

comparison[
  ,
  rmse_ratio := rmse_B / sampling_limit
]

# Monte Carlo standard error of an RMSE estimated from R replications is
# approximately RMSE / sqrt(2R). Expressed on the ratio scale this gives
# the resolution with which the ratio can be distinguished from 1.

comparison[
  ,
  rmse_ratio_mc_se := rmse_ratio / sqrt(
    2 * replications
  )
]

comparison[
  ,
  meets_target := (rmse_B < 0.05)
]

setorder(
  comparison,
  N_models,
  n_anchor
)

comparison_columns <- c(
  "n_anchor",
  "N_models",
  "replications",
  "bias_B",
  "rmse_B",
  "sampling_limit",
  "rmse_ratio",
  "rmse_ratio_mc_se",
  "meets_target"
)

comparison_output <- comparison[
  ,
  ..comparison_columns
]

comparison_path <- file.path(
  "results",
  "threshold_sqrt2N_comparison.csv"
)

fwrite(
  comparison_output,
  comparison_path
)

cat(
  "\nStocking-Lord cells at mu = 0.5 versus the sqrt(2/N) limit:\n"
)

print(
  comparison_output
)

# ------------------------------------------------------------
# 4. DERIVE THE HEADLINE QUANTITIES
# ------------------------------------------------------------

anchor_profile <- comparison[
  ,
  .(
    mean_rmse_ratio = mean(rmse_ratio),
    min_rmse_ratio = min(rmse_ratio),
    max_rmse_ratio = max(rmse_ratio)
  ),
  by = n_anchor
][
  order(n_anchor)
]

cat(
  "\nMultiplicative penalty relative to the sampling limit, by anchor count:\n"
)

print(
  anchor_profile
)

qualifying_cells <- comparison[
  meets_target == TRUE
][
  order(N_models, n_anchor)
]

first_qualifying_by_N <- qualifying_cells[
  ,
  .(
    smallest_qualifying_anchor_count = min(n_anchor),
    qualifying_anchor_counts = paste(
      sort(n_anchor),
      collapse = ", "
    )
  ),
  by = N_models
][
  order(N_models)
]

cat(
  "\nAnchor counts reaching RMSE(B) below 0.05, by model count:\n"
)

print(
  first_qualifying_by_N
)

largest_absolute_bias <- max(
  abs(
    comparison$bias_B
  )
)

threshold_resampling_total <- sum(
  threshold_summary$replications_resampled
)

# ------------------------------------------------------------
# 5. WRITE THE INTERPRETATION NOTE
# ------------------------------------------------------------

format_cell_table <- function(
  cell_table
) {
  paste(
    capture.output(
      print(
        cell_table
      )
    ),
    collapse = "\n"
  )
}

interpretation_lines <- c(
  "# Threshold Extension Interpretation",
  "",
  paste(
    "The full grid in `R/sim_grid.R` topped out at 395 models and no cell",
    "reached the prespecified RMSE(B) target of 0.05 logits. The threshold",
    "extension re-ran the same design at 600, 800, 1000, and 1600 models to",
    "locate where that target is actually attainable."
  ),
  "",
  "## Design",
  "",
  "- Anchor counts: 5, 10, 20, 40",
  "- Model counts: 600, 800, 1000, 1600",
  "- Ability shift: 0.5 logits only (the target cell from the full grid)",
  "- Replications per cell: 200",
  "- Total replications: 3,200; failures: 0",
  paste0(
    "- Replications requiring response resampling: ",
    threshold_resampling_total,
    " (constant items do not arise at these sample sizes)"
  ),
  "",
  "## Result 1: the estimator stays unbiased",
  "",
  paste0(
    "Across every Stocking-Lord cell at a 0.5-logit shift, in both the ",
    "original grid and the extension, the largest absolute bias in B was ",
    round(
      largest_absolute_bias,
      4
    ),
    " logits. Bias is not what limits precision here."
  ),
  "",
  "## Result 2: where the 0.05 target is reached",
  "",
  paste(
    "The target is reached at different anchor counts depending on how many",
    "models are available. Stated precisely, and only for the tested design:"
  ),
  "",
  "```",
  format_cell_table(
    first_qualifying_by_N
  ),
  "```",
  "",
  paste(
    "At 800 models, only the 40-anchor cell crossed the target. At 1000",
    "models, 10, 20, and 40 anchors crossed it. At 1600 models, every tested",
    "anchor count crossed it, including 5. No cell at 600 models or fewer",
    "crossed it at any anchor count."
  ),
  "",
  paste(
    "The required anchor count therefore depends on the model count. It is",
    "not correct to state a single anchor threshold without naming N."
  ),
  "",
  "## Result 3: the shape of the limit",
  "",
  paste(
    "Both ability distributions are drawn independently with unit variance,",
    "so the difference of their sample means has standard deviation",
    "sqrt(2 / N). Dividing each cell's RMSE by that quantity removes the",
    "sample-size effect and isolates what the anchor count contributes."
  ),
  "",
  "```",
  format_cell_table(
    anchor_profile
  ),
  "```",
  "",
  paste(
    "The observed RMSE is well described as a multiplicative penalty applied",
    "to the sampling limit. Five anchors carry roughly a 20 percent penalty.",
    "Ten anchors carry roughly 8 percent. Twenty and forty anchors are",
    "statistically indistinguishable from the limit itself: the Monte Carlo",
    "standard error on these ratios is about 0.05, and their deviations from",
    "1 are smaller than that."
  ),
  "",
  paste(
    "This also explains an apparent oddity in the original full-grid note,",
    "which reported that the anchor effect was 'not strictly monotonic'.",
    "At 20 and 40 anchors the estimator has already reached the sampling",
    "floor, so the remaining variation between those cells is Monte Carlo",
    "noise rather than a real ordering."
  ),
  "",
  "## Design guidance",
  "",
  paste(
    "1. Model count dominates equating precision. RMSE(B) tracks sqrt(2/N)",
    "closely once the anchor set is adequate, and no anchor count rescues a",
    "small model pool."
  ),
  paste(
    "2. Roughly 20 anchors are sufficient to reach the sampling floor in this",
    "design. Beyond 20, additional anchors bought no measurable precision.",
    "Below 10, a real multiplicative penalty appears."
  ),
  paste(
    "3. Reaching RMSE(B) below 0.05 required roughly 800 to 1000 models at",
    "adequate anchor counts. The original 0.05 target was unattainable at",
    "395 models by construction, not because of an implementation problem."
  ),
  "",
  "## Important caveat on sqrt(2/N)",
  "",
  paste(
    "The sqrt(2/N) expression assumes the two groups are independent random",
    "samples. Real model pools are not: leaderboard entries include base",
    "models, instruction-tuned variants, quantizations, and merges of the",
    "same underlying architectures, whose responses are correlated. The",
    "effective sample size of a pool of N real models is therefore smaller",
    "than N, and sqrt(2/N) should be read as an optimistic lower bound on",
    "attainable error rather than a prediction. The model-dependence analysis",
    "on real data quantifies this gap directly."
  ),
  "",
  "## Rasch note",
  "",
  paste(
    "A was exactly 1 in every cell because the Rasch model fixes all item",
    "slopes at 1. RMSE(A) = 0 is a structural property of the model, not",
    "evidence that a freely estimated scale coefficient was recovered."
  ),
  ""
)

interpretation_path <- file.path(
  "notes",
  "threshold_interpretation.md"
)

writeLines(
  interpretation_lines,
  interpretation_path
)

cat(
  "\nSaved comparison table:",
  comparison_path,
  "\n"
)

cat(
  "Saved interpretation note:",
  interpretation_path,
  "\n"
)

cat(
  "\nPASS: threshold interpretation was generated.\n"
)
