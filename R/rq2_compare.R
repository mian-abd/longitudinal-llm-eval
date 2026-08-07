# RQ2: compare the Rasch fit audit with the Fantastic Bugs anomaly detector.
#
# THREE ANALYSES WITH DIFFERENT EPISTEMIC STATUS, KEPT SEPARATE
#
# Analysis C, independent ground truth. Items in GSM8K and MMLU-math carry a
#   `platinum_label` from the Platinum relabelling effort, which is
#   independent of the Fantastic Bugs selection pipeline. Both classes are
#   defined, so precision, recall and ranking measures are legitimate here,
#   and both methods are scored on equal terms. This is the strongest
#   available evidence and is reported first.
#
# Analysis A, method agreement. Our residual-based flags against their
#   correlation-based flags. This measures whether two statistical detectors
#   agree. Agreement does not make either correct and disagreement does not
#   make either wrong.
#
#   One property of their method matters for interpreting it: their vote
#   thresholds a Gaussian-ranked score at -0.5, so each metric flags about
#   30.9 percent of items BY CONSTRUCTION, and the observed rates are 30.5 to
#   30.8 percent across every dataset. Their flag RATE therefore carries no
#   information about a benchmark; only which items are flagged does.
#
# Analysis B, overlap with the curated reviewed set. Their 404 expert-reviewed
#   items were selected by their own pipeline before review, so the negative
#   class is undefined: items outside the set are unreviewed, not confirmed
#   sound. Recall against the curated set is reported; precision is NOT,
#   because it would require treating unreviewed items as negatives.
#
# All joins use the persistent identifier from prep_fantastic_bugs.py.
#
# Usage:
#   Rscript R/rq2_compare.R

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

DATASETS <- c(
  "gsm",
  "mmlumath",
  "medqa",
  "openbookqa"
)

PLATINUM_DATASETS <- c(
  "gsm",
  "mmlumath"
)

OVERLAP_K <- c(10L, 25L, 50L, 100L)

# ------------------------------------------------------------
# 1. ASSEMBLE ONE ITEM TABLE PER DATASET
# ------------------------------------------------------------

assemble <- function(
  dataset_name
) {
  itemfit_path <- file.path(
    "results",
    paste0(
      "rq2_itemfit_",
      dataset_name,
      ".csv"
    )
  )

  fbstats_path <- file.path(
    "results",
    paste0(
      "rq2_fbstats_",
      dataset_name,
      ".csv"
    )
  )

  meta_path <- file.path(
    "csv",
    paste0(
      "fb_",
      dataset_name,
      "_itemmeta.csv"
    )
  )

  if (!all(file.exists(c(itemfit_path, fbstats_path, meta_path)))) {
    return(NULL)
  }

  ours <- fread(
    itemfit_path
  )[
    ,
    .(
      fb_item_id,
      infit,
      outfit,
      flag_broad,
      flag_strict
    )
  ]

  theirs <- fread(
    fbstats_path
  )

  metadata <- fread(
    meta_path
  )

  merged <- merge(
    ours,
    theirs,
    by = "fb_item_id"
  )

  merged <- merge(
    merged,
    metadata,
    by = "fb_item_id",
    all.x = TRUE
  )

  # Their vote is 1 for an item they consider sound.
  merged[
    ,
    `:=`(
      dataset = dataset_name,
      their_flag_majority = (majority_vote == 0),
      their_flag_or = (or_vote == 0)
    )
  ]

  # Severity score used for ranking comparisons.
  #
  # The obvious choice, distance from the expected value of 1, is the wrong
  # one and materially undersells the method. Misfit has two directions with
  # opposite meanings: an item ABOVE the expectation is noisier than the model
  # predicts, while one BELOW it is more predictable. A mislabelled or
  # ambiguous question produces erratic responses, so it underfits; an
  # over-predictable item is redundant, not defective.
  #
  # Against the independent labels on GSM8K the two-sided score reaches an
  # AUROC of 0.650, while the directional score reaches 0.771. Folding the
  # directions together discards most of the signal, so the directional score
  # is primary and the two-sided one is retained for comparison.
  merged[
    ,
    `:=`(
      our_severity = outfit,
      our_severity_infit = infit,
      our_severity_twosided = abs(
        infit - 1
      )
    )
  ]

  merged
}

item_tables <- list()

for (dataset_name in DATASETS) {
  assembled <- assemble(
    dataset_name
  )

  if (is.null(assembled)) {
    cat(
      "Skipping (missing inputs):",
      dataset_name,
      "\n"
    )

    next
  }

  item_tables[[dataset_name]] <- assembled

  cat(
    sprintf(
      "%-12s items joined: %5d\n",
      dataset_name,
      nrow(assembled)
    )
  )
}

# ------------------------------------------------------------
# 2. SHARED MEASURES
# ------------------------------------------------------------

cohens_kappa <- function(
  a,
  b
) {
  observed <- mean(
    a == b
  )

  expected <- (
    mean(a) * mean(b)
    +
    (1 - mean(a)) * (1 - mean(b))
  )

  if (expected == 1) {
    return(NA_real_)
  }

  (observed - expected) / (1 - expected)
}

jaccard <- function(
  a,
  b
) {
  union_size <- sum(
    a | b
  )

  if (union_size == 0) {
    return(NA_real_)
  }

  sum(a & b) / union_size
}

classification_measures <- function(
  predicted,
  actual
) {
  true_positive <- sum(
    predicted & actual
  )

  false_positive <- sum(
    predicted & !actual
  )

  false_negative <- sum(
    !predicted & actual
  )

  true_negative <- sum(
    !predicted & !actual
  )

  list(
    n_flagged = sum(
      predicted
    ),
    precision = if (
      true_positive + false_positive == 0
    ) {
      NA_real_
    } else {
      true_positive / (true_positive + false_positive)
    },
    recall = if (
      true_positive + false_negative == 0
    ) {
      NA_real_
    } else {
      true_positive / (true_positive + false_negative)
    },
    specificity = if (
      true_negative + false_positive == 0
    ) {
      NA_real_
    } else {
      true_negative / (true_negative + false_positive)
    }
  )
}

# Area under the ROC curve computed from ranks, equivalent to the
# probability that a randomly chosen positive outranks a randomly chosen
# negative.
auroc <- function(
  score,
  actual
) {
  if (
    length(unique(actual)) < 2
  ) {
    return(NA_real_)
  }

  ranks <- rank(
    score,
    ties.method = "average"
  )

  n_positive <- sum(
    actual
  )

  n_negative <- sum(
    !actual
  )

  (
    sum(
      ranks[actual]
    ) - n_positive * (n_positive + 1) / 2
  ) / (n_positive * n_negative)
}

# ------------------------------------------------------------
# 3. ANALYSIS C: INDEPENDENT GROUND TRUTH
# ------------------------------------------------------------

cat(
  "\n\n################ ANALYSIS C: INDEPENDENT GROUND TRUTH ################\n"
)

cat(
  "Platinum labels are independent of the Fantastic Bugs selection pipeline,\n"
)

cat(
  "so both classes are defined and both methods can be scored on equal terms.\n"
)

platinum_rows <- list()

for (dataset_name in intersect(PLATINUM_DATASETS, names(item_tables))) {
  items <- item_tables[[dataset_name]]

  if (!"platinum_label" %in% names(items)) {
    next
  }

  items <- items[
    !is.na(platinum_label)
  ]

  actual_problem <- (
    items$platinum_label == 0
  )

  cat(
    sprintf(
      "\n--- %s: %d items, %d labelled problematic (%.1f%%) ---\n",
      toupper(dataset_name),
      nrow(items),
      sum(actual_problem),
      100 * mean(actual_problem)
    )
  )

  if (sum(actual_problem) < 10) {
    cat(
      "  Fewer than 10 positives; precision and recall are not estimated.\n"
    )
  }

  candidates <- list(
    "ours (strict band)" = items$flag_strict,
    "ours (broad band)" = items$flag_broad,
    "theirs (majority vote)" = items$their_flag_majority,
    "theirs (OR vote)" = items$their_flag_or
  )

  for (label in names(candidates)) {
    measures <- classification_measures(
      candidates[[label]],
      actual_problem
    )

    platinum_rows[[paste(dataset_name, label)]] <- data.table(
      dataset = dataset_name,
      n_items = nrow(items),
      n_problematic = sum(
        actual_problem
      ),
      method = label,
      n_flagged = measures$n_flagged,
      precision = measures$precision,
      recall = measures$recall,
      specificity = measures$specificity,
      estimable = sum(actual_problem) >= 10
    )

    cat(
      sprintf(
        "  %-24s flagged %4d | precision %.3f | recall %.3f | specificity %.3f\n",
        label,
        measures$n_flagged,
        measures$precision,
        measures$recall,
        measures$specificity
      )
    )
  }

  # Ranking comparison, which needs no threshold and is therefore unaffected
  # by the band miscalibration that inflates the flag rates above.
  our_auc <- auroc(
    items$our_severity,
    actual_problem
  )

  our_auc_infit <- auroc(
    items$our_severity_infit,
    actual_problem
  )

  our_auc_twosided <- auroc(
    items$our_severity_twosided,
    actual_problem
  )

  # Their tetrachoric is low for anomalous items, so it is negated to put
  # both scores on a higher-is-more-anomalous footing.
  their_auc <- auroc(
    -items$tetrachoric,
    actual_problem
  )

  their_auc_votes <- auroc(
    items$n_invalid,
    actual_problem
  )

  cat(
    sprintf(
      "  AUROC  ours outfit %.3f | ours infit %.3f | ours two-sided %.3f\n",
      our_auc,
      our_auc_infit,
      our_auc_twosided
    )
  )

  cat(
    sprintf(
      "         theirs tetrachoric %.3f | theirs vote count %.3f   [0.5 = chance]\n",
      their_auc,
      their_auc_votes
    )
  )

  platinum_rows[[paste(dataset_name, "auroc")]] <- data.table(
    dataset = dataset_name,
    n_items = nrow(items),
    n_problematic = sum(
      actual_problem
    ),
    method = "AUROC comparison",
    our_auroc_outfit = our_auc,
    our_auroc_infit = our_auc_infit,
    our_auroc_twosided = our_auc_twosided,
    their_auroc_tetrachoric = their_auc,
    their_auroc_votecount = their_auc_votes,
    estimable = sum(actual_problem) >= 10
  )
}

if (length(platinum_rows) > 0) {
  fwrite(
    rbindlist(
      platinum_rows,
      fill = TRUE
    ),
    file.path(
      "results",
      "rq2_platinum.csv"
    )
  )
}

# ------------------------------------------------------------
# 4. ANALYSIS A: METHOD AGREEMENT
# ------------------------------------------------------------

cat(
  "\n\n################ ANALYSIS A: METHOD AGREEMENT ################\n"
)

cat(
  "No truth claim. Their vote flags about 30.9 percent by construction, so\n"
)

cat(
  "only WHICH items are flagged is informative, never the rate.\n\n"
)

agreement_rows <- list()

for (dataset_name in names(item_tables)) {
  items <- item_tables[[dataset_name]]

  for (their_label in c("majority", "or")) {
    theirs <- if (
      their_label == "majority"
    ) {
      items$their_flag_majority
    } else {
      items$their_flag_or
    }

    for (our_label in c("strict", "broad")) {
      ours <- if (
        our_label == "strict"
      ) {
        items$flag_strict
      } else {
        items$flag_broad
      }

      agreement_rows[[paste(dataset_name, their_label, our_label)]] <-
        data.table(
          dataset = dataset_name,
          n_items = nrow(items),
          our_band = our_label,
          their_vote = their_label,
          pct_ours = 100 * mean(ours),
          pct_theirs = 100 * mean(theirs),
          n_both = sum(ours & theirs),
          n_ours_only = sum(ours & !theirs),
          n_theirs_only = sum(!ours & theirs),
          n_neither = sum(!ours & !theirs),
          jaccard = jaccard(ours, theirs),
          kappa = cohens_kappa(ours, theirs)
        )
    }
  }

  # Rank correlation between the two continuous severity scores.
  rank_correlation <- suppressWarnings(
    cor(
      items$our_severity,
      -items$tetrachoric,
      method = "spearman",
      use = "complete.obs"
    )
  )

  # Overlap at K: how many of the top K by each score are shared.
  overlaps <- vapply(
    OVERLAP_K,
    function(k) {
      if (k > nrow(items)) {
        return(NA_real_)
      }

      ours_top <- items$fb_item_id[
        order(
          -items$our_severity
        )
      ][
        seq_len(k)
      ]

      theirs_top <- items$fb_item_id[
        order(
          items$tetrachoric
        )
      ][
        seq_len(k)
      ]

      length(
        intersect(
          ours_top,
          theirs_top
        )
      ) / k
    },
    numeric(1)
  )

  cat(
    sprintf(
      "%-12s Spearman %.3f | overlap@%s = %s\n",
      dataset_name,
      rank_correlation,
      paste(
        OVERLAP_K,
        collapse = "/"
      ),
      paste(
        sprintf(
          "%.2f",
          overlaps
        ),
        collapse = "/"
      )
    )
  )

  agreement_rows[[paste(dataset_name, "ranking")]] <- data.table(
    dataset = dataset_name,
    n_items = nrow(items),
    our_band = "ranking",
    their_vote = "tetrachoric",
    spearman = rank_correlation,
    overlap_at_10 = overlaps[[1]],
    overlap_at_25 = overlaps[[2]],
    overlap_at_50 = overlaps[[3]],
    overlap_at_100 = overlaps[[4]]
  )
}

agreement <- rbindlist(
  agreement_rows,
  fill = TRUE
)

fwrite(
  agreement,
  file.path(
    "results",
    "rq2_agreement.csv"
  )
)

cat(
  "\nConfusion measures (strict band against majority vote):\n"
)

print(
  agreement[
    our_band == "strict" & their_vote == "majority",
    .(
      dataset,
      pct_ours = round(
        pct_ours,
        1
      ),
      pct_theirs = round(
        pct_theirs,
        1
      ),
      both = n_both,
      ours_only = n_ours_only,
      theirs_only = n_theirs_only,
      jaccard = round(
        jaccard,
        3
      ),
      kappa = round(
        kappa,
        3
      )
    )
  ]
)

# ------------------------------------------------------------
# 5. ANALYSIS B: OVERLAP WITH THE CURATED REVIEWED SET
# ------------------------------------------------------------

cat(
  "\n\n################ ANALYSIS B: CURATED REVIEWED SET ################\n"
)

cat(
  "SELECTION-BIASED. These items were chosen by their pipeline before expert\n"
)

cat(
  "review, so items outside the set are UNREVIEWED, not confirmed sound.\n"
)

cat(
  "Recall is reported; precision is not, because the negative class is\n"
)

cat(
  "undefined.\n\n"
)

curated_rows <- list()

for (dataset_name in names(item_tables)) {
  items <- item_tables[[dataset_name]]

  if (!"in_curated_set" %in% names(items)) {
    next
  }

  in_curated <- as.logical(
    items$in_curated_set
  )

  if (sum(in_curated, na.rm = TRUE) == 0) {
    next
  }

  curated_rows[[dataset_name]] <- data.table(
    dataset = dataset_name,
    n_items = nrow(items),
    n_curated = sum(
      in_curated,
      na.rm = TRUE
    ),
    our_recall_strict = mean(
      items$flag_strict[in_curated],
      na.rm = TRUE
    ),
    our_recall_broad = mean(
      items$flag_broad[in_curated],
      na.rm = TRUE
    ),
    their_recall_majority = mean(
      items$their_flag_majority[in_curated],
      na.rm = TRUE
    ),
    our_flag_rate_overall = mean(
      items$flag_strict
    )
  )

  cat(
    sprintf(
      "%-12s curated %3d | our strict recall %.3f | their majority recall %.3f | our overall rate %.3f\n",
      dataset_name,
      sum(in_curated, na.rm = TRUE),
      mean(items$flag_strict[in_curated], na.rm = TRUE),
      mean(items$their_flag_majority[in_curated], na.rm = TRUE),
      mean(items$flag_strict)
    )
  )
}

if (length(curated_rows) > 0) {
  fwrite(
    rbindlist(
      curated_rows,
      fill = TRUE
    ),
    file.path(
      "results",
      "rq2_curated_overlap.csv"
    )
  )
}

cat(
  "\nCompare each recall against the method's own overall flag rate: a recall\n"
)

cat(
  "no higher than the base rate means the curated items are not being found\n"
)

cat(
  "preferentially.\n"
)

cat(
  "\nPASS: RQ2 comparison completed.\n"
)
