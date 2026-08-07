# RQ1: build the misfit table and the fit scatter figure.
#
# Produces the paper's Table 1 and Figure 1.
#
# Three quantities are reported for every benchmark, and they answer different
# questions:
#
#   raw band rate   - the proportion of items outside a conventional
#                     mean-square band. Reported for comparability with
#                     published work. NOT interpretable on its own, because
#                     the bands assume item targeting that these benchmarks
#                     do not have.
#   reference rate  - the same proportion computed on data generated FROM the
#                     fitted model, where misfit is zero by construction. This
#                     is the false-positive rate of the procedure itself.
#   calibrated rate - the proportion of items falling outside their OWN null
#                     95% interval. Five percent under the null by
#                     construction, so any excess is interpretable as misfit.
#                     This is the primary quantity.
#
# MMLU is summarised three ways because its subjects range from 100 to 1,534
# items: item-weighted, subject-weighted, and as a single pooled fit reported
# only as a sensitivity analysis.
#
# Usage:
#   Rscript R/rq1_summarize.R

suppressPackageStartupMessages({
  library(data.table)
  library(ggplot2)
})

for (output_directory in c("results", "figures", "notes")) {
  dir.create(
    output_directory,
    recursive = TRUE,
    showWarnings = FALSE
  )
}

BENCHMARKS <- c(
  "arc",
  "gsm8k",
  "winogrande",
  "truthfulqa",
  "hellaswag",
  "mmlu"
)

# Wright and Linacre's 0.8 to 1.2 guidance is explicitly motivated by
# well-controlled multiple-choice formats. GSM8K is free-response numeric, so
# the broad band is primary there and the strict band is a sensitivity.
PRIMARY_BAND <- c(
  arc = "strict",
  gsm8k = "broad",
  winogrande = "strict",
  truthfulqa = "strict",
  hellaswag = "strict",
  mmlu = "strict"
)

# Minimum null replications required before an item's 95% reference interval
# is trusted. An item that is constant in most replications generated from the
# fitted model is one the model itself says carries almost no information at
# this sample size; its quantiles would be estimated from a handful of values.
# Such items are reported as not calibratable rather than given an unreliable
# flag. Between zero and five percent of items fall here, concentrated in the
# benchmarks with the most extreme item difficulties.
MIN_NULL_REPLICATIONS <- 50L

RESPONSE_FORMAT <- c(
  arc = "multiple choice",
  gsm8k = "free-response numeric",
  winogrande = "binary choice",
  truthfulqa = "multiple choice",
  hellaswag = "multiple choice",
  mmlu = "multiple choice"
)

# ------------------------------------------------------------
# 1. SATURATION: HOW MANY ITEMS STILL DISCRIMINATE?
# ------------------------------------------------------------

# An item answered correctly by essentially every model, or by essentially
# none, carries almost no information about differences between current
# models. This is reported as a result in its own right, because it bears on
# whether a benchmark can still separate the models being compared.

cat(
  "\nComputing item saturation from the response matrices...\n"
)

saturation_rows <- list()

for (benchmark_name in setdiff(BENCHMARKS, "mmlu")) {
  csv_path <- file.path(
    "csv",
    paste0(
      benchmark_name,
      ".csv"
    )
  )

  benchmark_table <- fread(
    csv_path,
    showProgress = FALSE
  )

  response_matrix <- as.matrix(
    benchmark_table[
      ,
      -1,
      with = FALSE
    ]
  )

  storage.mode(response_matrix) <- "double"

  item_totals <- colSums(
    response_matrix
  )

  n_models <- nrow(
    response_matrix
  )

  is_constant <- (
    item_totals == 0
    |
    item_totals == n_models
  )

  proportion_correct <- item_totals[
    !is_constant
  ] / n_models

  saturation_rows[[benchmark_name]] <- data.table(
    benchmark = benchmark_name,
    n_items_original = ncol(
      response_matrix
    ),
    n_constant = sum(
      is_constant
    ),
    n_all_correct = sum(
      item_totals == n_models
    ),
    n_all_incorrect = sum(
      item_totals == 0
    ),
    n_near_extreme = sum(
      proportion_correct < 0.02
      |
      proportion_correct > 0.98
    ),
    median_p = median(
      proportion_correct
    )
  )

  rm(benchmark_table, response_matrix)
  invisible(gc())
}

# MMLU is assembled from its subject blocks, using the same screening rule
# applied per subject that the fitting script uses.
mmlu_table <- fread(
  file.path(
    "csv",
    "mmlu.csv"
  ),
  showProgress = FALSE
)

mmlu_matrix <- as.matrix(
  mmlu_table[
    ,
    -1,
    with = FALSE
  ]
)

storage.mode(mmlu_matrix) <- "double"

mmlu_totals <- colSums(
  mmlu_matrix
)

mmlu_models <- nrow(
  mmlu_matrix
)

mmlu_constant <- (
  mmlu_totals == 0
  |
  mmlu_totals == mmlu_models
)

mmlu_p <- mmlu_totals[
  !mmlu_constant
] / mmlu_models

saturation_rows[["mmlu"]] <- data.table(
  benchmark = "mmlu",
  n_items_original = ncol(
    mmlu_matrix
  ),
  n_constant = sum(
    mmlu_constant
  ),
  n_all_correct = sum(
    mmlu_totals == mmlu_models
  ),
  n_all_incorrect = sum(
    mmlu_totals == 0
  ),
  n_near_extreme = sum(
    mmlu_p < 0.02
    |
    mmlu_p > 0.98
  ),
  median_p = median(
    mmlu_p
  )
)

rm(mmlu_table, mmlu_matrix)
invisible(gc())

saturation <- rbindlist(
  saturation_rows
)

saturation[
  ,
  n_nondiscriminating := n_constant + n_near_extreme
]

saturation[
  ,
  pct_nondiscriminating := 100 * n_nondiscriminating / n_items_original
]

fwrite(
  saturation,
  file.path(
    "results",
    "rq1_saturation.csv"
  )
)

cat(
  "\nItem saturation:\n"
)

print(
  saturation[
    ,
    .(
      benchmark,
      n_items_original,
      n_constant,
      n_near_extreme,
      pct_nondiscriminating = round(
        pct_nondiscriminating,
        1
      ),
      median_p = round(
        median_p,
        3
      )
    )
  ]
)

# ------------------------------------------------------------
# 2. LOAD ITEM FIT AND NULL CALIBRATION
# ------------------------------------------------------------

load_benchmark_items <- function(
  benchmark_name
) {
  calibrated_path <- file.path(
    "results",
    paste0(
      "rq1_nullcal_",
      benchmark_name,
      ".csv"
    )
  )

  observed_path <- file.path(
    "results",
    paste0(
      "rq1_itemfit_",
      benchmark_name,
      ".csv"
    )
  )

  if (file.exists(calibrated_path)) {
    items <- fread(
      calibrated_path
    )

    # Withdraw calibrated flags for items whose reference distribution rests
    # on too few replications to estimate a 95% interval.
    items[
      is.na(n_null) | n_null < MIN_NULL_REPLICATIONS,
      `:=`(
        flag_null_infit = NA,
        flag_null_outfit = NA,
        flag_null_either = NA,
        z_null_infit = NA_real_,
        z_null_outfit = NA_real_
      )
    ]

    items[
      ,
      has_null := !is.na(
        flag_null_either
      )
    ]

    return(items)
  }

  if (!file.exists(observed_path)) {
    stop(
      "Missing item fit for: ",
      benchmark_name
    )
  }

  items <- fread(
    observed_path
  )

  items[
    ,
    `:=`(
      has_null = FALSE,
      flag_null_infit = NA,
      flag_null_outfit = NA,
      flag_null_either = NA
    )
  ]

  items
}

all_items <- list()

for (benchmark_name in BENCHMARKS) {
  items <- load_benchmark_items(
    benchmark_name
  )

  items[
    ,
    benchmark := benchmark_name
  ]

  all_items[[benchmark_name]] <- items
}

items_long <- rbindlist(
  all_items,
  fill = TRUE
)

cat(
  "\nItems loaded:",
  nrow(items_long),
  "\n"
)

# ------------------------------------------------------------
# 3. SUMMARISE ONE GROUP OF ITEMS
# ------------------------------------------------------------

summarise_items <- function(
  items
) {
  data.table(
    n_items_fitted = nrow(
      items
    ),
    n_calibratable = sum(
      items$has_null,
      na.rm = TRUE
    ),
    pct_not_calibratable = 100 * mean(
      !items$has_null,
      na.rm = TRUE
    ),
    pct_raw_broad = 100 * mean(
      items$flag_broad
    ),
    pct_raw_strict = 100 * mean(
      items$flag_strict
    ),
    pct_above_broad = 100 * mean(
      items$above_broad
    ),
    pct_below_broad = 100 * mean(
      items$below_broad
    ),
    pct_above_strict = 100 * mean(
      items$above_strict
    ),
    pct_below_strict = 100 * mean(
      items$below_strict
    ),
    pct_calibrated = 100 * mean(
      items$flag_null_either,
      na.rm = TRUE
    ),
    pct_calibrated_infit = 100 * mean(
      items$flag_null_infit,
      na.rm = TRUE
    ),
    pct_calibrated_outfit = 100 * mean(
      items$flag_null_outfit,
      na.rm = TRUE
    ),
    # The headline quantity. An item counts only when its departure from the
    # model is BOTH larger than sampling noise explains (outside its own null
    # 95% interval) AND large enough to matter by the conventional standard
    # (outside the mean-square band). Either criterion alone is misleading
    # here: the bands have a 20 to 27 percent false-positive rate under a
    # correctly specified model, while the null test is powerful enough at 395
    # models to flag departures too small to care about. The intersection is
    # conservative and interpretable.
    pct_combined_strict = 100 * mean(
      items$flag_null_either & items$flag_strict,
      na.rm = TRUE
    ),
    pct_combined_broad = 100 * mean(
      items$flag_null_either & items$flag_broad,
      na.rm = TRUE
    ),
    median_infit = median(
      items$infit
    ),
    median_outfit = median(
      items$outfit
    ),
    median_abs_z_infit = median(
      abs(
        items$z_null_infit
      ),
      na.rm = TRUE
    ),
    median_abs_z_outfit = median(
      abs(
        items$z_null_outfit
      ),
      na.rm = TRUE
    )
  )
}

# ------------------------------------------------------------
# 4. BUILD THE MISFIT TABLE
# ------------------------------------------------------------

table_rows <- list()

for (benchmark_name in setdiff(BENCHMARKS, "mmlu")) {
  items <- items_long[
    benchmark == benchmark_name
  ]

  row <- summarise_items(
    items
  )

  row[
    ,
    `:=`(
      benchmark = benchmark_name,
      aggregation = "single fit",
      response_format = RESPONSE_FORMAT[[benchmark_name]],
      primary_band = PRIMARY_BAND[[benchmark_name]]
    )
  ]

  table_rows[[benchmark_name]] <- row
}

# MMLU, item-weighted: every item counts equally, so large subjects dominate.
mmlu_items <- items_long[
  benchmark == "mmlu"
]

mmlu_micro <- summarise_items(
  mmlu_items
)

mmlu_micro[
  ,
  `:=`(
    benchmark = "mmlu",
    aggregation = "item-weighted (micro)",
    response_format = RESPONSE_FORMAT[["mmlu"]],
    primary_band = PRIMARY_BAND[["mmlu"]]
  )
]

table_rows[["mmlu_micro"]] <- mmlu_micro

# MMLU, subject-weighted: each of the 57 subjects contributes equally.
mmlu_per_subject <- mmlu_items[
  ,
  summarise_items(
    .SD
  ),
  by = subject
]

mmlu_macro <- mmlu_per_subject[
  ,
  lapply(
    .SD,
    mean,
    na.rm = TRUE
  ),
  .SDcols = setdiff(
    names(mmlu_per_subject),
    c("subject", "n_items_fitted")
  )
]

# Counts are totals across subjects; only the RATES are averaged with equal
# weight per subject. Averaging a count would report the mean subject size,
# which is not a quantity anyone wants in this row.
mmlu_macro[
  ,
  `:=`(
    n_items_fitted = sum(
      mmlu_per_subject$n_items_fitted
    ),
    n_calibratable = sum(
      mmlu_per_subject$n_calibratable
    )
  )
]

mmlu_macro[
  ,
  `:=`(
    benchmark = "mmlu",
    aggregation = "subject-weighted (macro)",
    response_format = RESPONSE_FORMAT[["mmlu"]],
    primary_band = PRIMARY_BAND[["mmlu"]]
  )
]

table_rows[["mmlu_macro"]] <- mmlu_macro

fwrite(
  mmlu_per_subject,
  file.path(
    "results",
    "rq1_misfit_by_mmlu_subject.csv"
  )
)

# The intended sensitivity analysis was a single pooled MMLU fit, to show what
# ignoring subject structure would have produced. That model cannot be
# estimated: at 14,035 items the marginal likelihood underflows and estimation
# halts at its starting values while still reporting convergence. The
# infeasibility is recorded by R/mmlu_pooled_feasibility.R and reported in
# place of a numerical sensitivity row.
feasibility_path <- file.path(
  "results",
  "rq1_mmlu_pooled_feasibility.csv"
)

if (file.exists(feasibility_path)) {
  feasibility <- fread(
    feasibility_path
  )

  cat(
    "\nPooled MMLU sensitivity: ",
    feasibility$verdict[[1]],
    "\n",
    sep = ""
  )
} else {
  cat(
    "\nNote: pooled MMLU feasibility test not yet run",
    "(Rscript R/mmlu_pooled_feasibility.R).\n"
  )
}

misfit_table <- rbindlist(
  table_rows,
  fill = TRUE
)

# Attach the screening counts.
misfit_table <- merge(
  misfit_table,
  saturation[
    ,
    .(
      benchmark,
      n_items_original,
      n_constant,
      n_near_extreme,
      pct_nondiscriminating
    )
  ],
  by = "benchmark",
  all.x = TRUE
)

column_order <- c(
  "benchmark",
  "aggregation",
  "response_format",
  "primary_band",
  "n_items_original",
  "n_constant",
  "n_items_fitted",
  "n_calibratable",
  "pct_not_calibratable",
  "n_near_extreme",
  "pct_nondiscriminating",
  "pct_raw_broad",
  "pct_raw_strict",
  "pct_calibrated",
  "pct_calibrated_infit",
  "pct_calibrated_outfit",
  "pct_combined_broad",
  "pct_combined_strict",
  "pct_above_broad",
  "pct_below_broad",
  "pct_above_strict",
  "pct_below_strict",
  "median_infit",
  "median_outfit"
)

setcolorder(
  misfit_table,
  intersect(
    column_order,
    names(misfit_table)
  )
)

setorder(
  misfit_table,
  benchmark,
  aggregation
)

fwrite(
  misfit_table,
  file.path(
    "results",
    "rq1_misfit_table.csv"
  )
)

cat(
  "\n================ TABLE 1: RQ1 MISFIT ================\n\n"
)

print(
  misfit_table[
    ,
    .(
      benchmark,
      aggregation,
      band = primary_band,
      items = n_items_fitted,
      raw_broad = round(
        pct_raw_broad,
        1
      ),
      raw_strict = round(
        pct_raw_strict,
        1
      ),
      calibrated = round(
        pct_calibrated,
        1
      ),
      combined = round(
        fifelse(
          primary_band == "strict",
          pct_combined_strict,
          pct_combined_broad
        ),
        1
      )
    )
  ]
)

cat(
  "\nraw_*     = outside the conventional band (has a 20-27% false-positive",
  "rate here)\n"
)

cat(
  "calibrated = outside the item's own null 95% interval (5% under the null)\n"
)

cat(
  "combined   = both of the above, evaluated at the primary band -",
  "the headline quantity\n"
)

# ------------------------------------------------------------
# 5. FIGURE 1: INFIT AGAINST OUTFIT
# ------------------------------------------------------------

figure_items <- copy(
  items_long
)

figure_items[
  ,
  status := fifelse(
    is.na(flag_null_either),
    "not calibrated",
    fifelse(
      flag_null_either,
      "outside null 95% interval",
      "consistent with model"
    )
  )
]

# A handful of extreme values would otherwise compress every panel: MMLU
# subjects where models sit near chance produce infit values above 50. Both
# axes are clipped at each benchmark's own upper quantile so that the bulk of
# the distribution, and the bands it is being compared against, stay legible.
# Clipping is display only; nothing in the table is affected.
figure_items[
  ,
  `:=`(
    infit_plot = pmin(
      infit,
      quantile(
        infit,
        0.995,
        na.rm = TRUE
      )
    ),
    outfit_plot = pmin(
      outfit,
      quantile(
        outfit,
        0.995,
        na.rm = TRUE
      )
    )
  ),
  by = benchmark
]

n_clipped <- figure_items[
  ,
  sum(
    infit_plot < infit | outfit_plot < outfit,
    na.rm = TRUE
  )
]

cat(
  "\nPoints clipped for display:",
  n_clipped,
  "of",
  nrow(figure_items),
  sprintf(
    "(%.1f%%)\n",
    100 * n_clipped / nrow(figure_items)
  )
)

benchmark_labels <- c(
  arc = "ARC",
  gsm8k = "GSM8K",
  winogrande = "Winogrande",
  truthfulqa = "TruthfulQA",
  hellaswag = "HellaSwag",
  mmlu = "MMLU (per subject)"
)

figure_items[
  ,
  benchmark_label := factor(
    benchmark_labels[benchmark],
    levels = benchmark_labels
  )
]

fit_scatter <- ggplot(
  figure_items,
  aes(
    x = infit_plot,
    y = outfit_plot
  )
) +
  annotate(
    "rect",
    xmin = 0.5,
    xmax = 1.5,
    ymin = 0.5,
    ymax = 1.5,
    fill = "grey70",
    alpha = 0.25
  ) +
  annotate(
    "rect",
    xmin = 0.8,
    xmax = 1.2,
    ymin = 0.8,
    ymax = 1.2,
    fill = "grey40",
    alpha = 0.30
  ) +
  geom_point(
    aes(
      colour = status
    ),
    size = 0.35,
    alpha = 0.45
  ) +
  scale_colour_manual(
    values = c(
      "consistent with model" = "grey35",
      "outside null 95% interval" = "#c0392b",
      "not calibrated" = "#2980b9"
    )
  ) +
  facet_wrap(
    ~ benchmark_label,
    scales = "free"
  ) +
  labs(
    x = "Infit mean-square (upper 0.5% clipped for display)",
    y = "Outfit mean-square (upper 0.5% clipped for display)",
    colour = NULL,
    title = "Rasch item fit across six LLM benchmarks",
    subtitle = paste(
      "Shaded bands are the conventional 0.5-1.5 and 0.8-1.2 ranges.",
      "Points are coloured by the null-calibrated flag, not by the bands."
    )
  ) +
  theme_minimal(
    base_size = 9
  ) +
  theme(
    legend.position = "bottom",
    panel.grid.minor = element_blank()
  ) +
  guides(
    colour = guide_legend(
      override.aes = list(
        size = 2,
        alpha = 1
      )
    )
  )

figure_path <- file.path(
  "figures",
  "rq1_fit_scatter.png"
)

ggsave(
  filename = figure_path,
  plot = fit_scatter,
  width = 10,
  height = 6.5,
  dpi = 200
)

cat(
  "\nSaved figure:",
  figure_path,
  "\n"
)

# ------------------------------------------------------------
# 6. DECISION GATE
# ------------------------------------------------------------

# The plan set a review threshold: any benchmark whose PRIMARY-band raw rate
# exceeds 40 percent is examined before its numbers are used, because that
# level of apparent misfit usually indicates a problem with the procedure
# rather than the benchmark. The null calibration exists precisely because
# that threshold was crossed everywhere on the raw rates.

misfit_table[
  ,
  primary_raw_rate := fifelse(
    primary_band == "strict",
    pct_raw_strict,
    pct_raw_broad
  )
]

over_threshold <- misfit_table[
  primary_raw_rate > 40
]

cat(
  "\nBenchmarks over the 40% raw primary-band review threshold:",
  nrow(over_threshold),
  "of",
  nrow(misfit_table),
  "rows\n"
)

if (nrow(over_threshold) > 0) {
  print(
    over_threshold[
      ,
      .(
        benchmark,
        aggregation,
        primary_band,
        primary_raw_rate = round(
          primary_raw_rate,
          1
        ),
        calibrated = round(
          pct_calibrated,
          1
        )
      )
    ]
  )
}

cat(
  "\nPASS: RQ1 misfit table and figure written.\n"
)
