# Simulation Insurance:
# Validate Rasch item-fit and IRT linking against known ground truth.

suppressPackageStartupMessages({
  library(mirt)
  library(equateIRT)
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
# 1. DEFINE THE KNOWN SIMULATION DESIGN
# ------------------------------------------------------------

simulation_seed <- 2026
item_seed <- 11

n_anchor <- 20
n_unique <- 20

n_models_A <- 395
n_models_B <- 395

mu_shift <- 0.5
sd_group_B <- 1.0

# direc(formA, formB) converts Form A onto Form B's scale.
# Because Group B was shifted upward before being recentered
# during independent calibration, Form B's item difficulties
# are expected to be lower by approximately mu_shift.
A_true_AB <- 1.0
B_true_AB <- -mu_shift

# The reverse conversion should reverse the sign.
A_true_BA <- 1.0
B_true_BA <- mu_shift

cat(
  "\nKnown targets:\n"
)

cat(
  "Form A -> Form B: A =",
  A_true_AB,
  ", B =",
  B_true_AB,
  "\n"
)

cat(
  "Form B -> Form A: A =",
  A_true_BA,
  ", B =",
  B_true_BA,
  "\n"
)

# ------------------------------------------------------------
# 2. GENERATE TRUE ITEM DIFFICULTIES
# ------------------------------------------------------------

set.seed(
  item_seed
)

anchor_difficulties <- sort(
  rnorm(
    n_anchor,
    mean = 0,
    sd = 1
  )
)

unique_A_difficulties <- rnorm(
  n_unique,
  mean = 0,
  sd = 1
)

unique_B_difficulties <- rnorm(
  n_unique,
  mean = 0,
  sd = 1
)

# mirt::simdata uses the slope-intercept representation.
#
# For a Rasch item:
#   slope a = 1
#   intercept d = -difficulty

slopes_A <- matrix(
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

slopes_B <- matrix(
  1,
  nrow = n_anchor + n_unique,
  ncol = 1
)

intercepts_B <- matrix(
  -c(
    anchor_difficulties,
    unique_B_difficulties
  ),
  ncol = 1
)

# ------------------------------------------------------------
# 3. SIMULATE TWO NONEQUIVALENT GROUPS
# ------------------------------------------------------------

set.seed(
  simulation_seed
)

data_A <- simdata(
  a = slopes_A,
  d = intercepts_A,
  N = n_models_A,
  itemtype = "dich",
  mu = 0,
  sigma = matrix(1)
)

# simdata() in mirt 1.46.1 draws responses without advancing R's random
# number state, so a second call would reuse the first call's random numbers
# and correlate the two groups. Group B therefore gets its own seed.
# See log.md, X-004.
set.seed(
  simulation_seed + 1000000000L
)

data_B <- simdata(
  a = slopes_B,
  d = intercepts_B,
  N = n_models_B,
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

unique_A_names <- paste0(
  "U",
  seq_len(n_unique)
)

unique_B_names <- paste0(
  "V",
  seq_len(n_unique)
)

colnames(data_A) <- c(
  anchor_names,
  unique_A_names
)

colnames(data_B) <- c(
  anchor_names,
  unique_B_names
)

cat(
  "\nSimulated Form A dimensions:",
  nrow(data_A),
  "x",
  ncol(data_A),
  "\n"
)

cat(
  "Simulated Form B dimensions:",
  nrow(data_B),
  "x",
  ncol(data_B),
  "\n"
)

# ------------------------------------------------------------
# 4. FIT THE TWO RASCH MODELS
# ------------------------------------------------------------

cat(
  "\nFitting Form A Rasch model...\n"
)

timing_A <- system.time({
  model_A <- mirt(
    data_A,
    1,
    itemtype = "Rasch",
    SE = TRUE,
    verbose = FALSE
  )
})

cat(
  "Form A elapsed seconds:",
  timing_A[["elapsed"]],
  "\n"
)

cat(
  "\nFitting Form B Rasch model...\n"
)

timing_B <- system.time({
  model_B <- mirt(
    data_B,
    1,
    itemtype = "Rasch",
    SE = TRUE,
    verbose = FALSE
  )
})

cat(
  "Form B elapsed seconds:",
  timing_B[["elapsed"]],
  "\n"
)

# ------------------------------------------------------------
# 5. STAGE 1: EXPLICIT INFIT AND OUTFIT
# ------------------------------------------------------------

cat(
  "\nCalculating Form A infit and outfit...\n"
)

item_fit_A <- itemfit(
  model_A,
  fit_stats = "infit"
)

cat(
  "Calculating Form B infit and outfit...\n"
)

item_fit_B <- itemfit(
  model_B,
  fit_stats = "infit"
)

fit_A_table <- as.data.table(
  item_fit_A
)

fit_B_table <- as.data.table(
  item_fit_B
)

required_fit_columns <- c(
  "infit",
  "outfit"
)

if (!all(required_fit_columns %in% names(fit_A_table))) {
  stop(
    "Form A item-fit output does not contain infit and outfit."
  )
}

if (!all(required_fit_columns %in% names(fit_B_table))) {
  stop(
    "Form B item-fit output does not contain infit and outfit."
  )
}

fit_A_table[
  ,
  productive_broad := (
    between(
      infit,
      0.5,
      1.5
    )
    &
    between(
      outfit,
      0.5,
      1.5
    )
  )
]

fit_B_table[
  ,
  productive_broad := (
    between(
      infit,
      0.5,
      1.5
    )
    &
    between(
      outfit,
      0.5,
      1.5
    )
  )
]

productive_A <- mean(
  fit_A_table$productive_broad
)

productive_B <- mean(
  fit_B_table$productive_broad
)

cat(
  "\nForm A proportion in broad 0.5-1.5 band:",
  round(productive_A, 3),
  "\n"
)

cat(
  "Form B proportion in broad 0.5-1.5 band:",
  round(productive_B, 3),
  "\n"
)

fwrite(
  fit_A_table,
  "results/sim_itemfit_formA.csv"
)

fwrite(
  fit_B_table,
  "results/sim_itemfit_formB.csv"
)

# ------------------------------------------------------------
# 6. BUILD THE equateIRT OBJECT
# ------------------------------------------------------------

models_for_linking <- modIRT(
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

# ------------------------------------------------------------
# 7. CALCULATE BOTH METHODS IN BOTH DIRECTIONS
# ------------------------------------------------------------

link_AB_SL <- direc(
  mods = models_for_linking,
  which = c(
    "formA",
    "formB"
  ),
  method = "Stocking-Lord"
)

link_AB_HB <- direc(
  mods = models_for_linking,
  which = c(
    "formA",
    "formB"
  ),
  method = "Haebara"
)

link_BA_SL <- direc(
  mods = models_for_linking,
  which = c(
    "formB",
    "formA"
  ),
  method = "Stocking-Lord"
)

link_BA_HB <- direc(
  mods = models_for_linking,
  which = c(
    "formB",
    "formA"
  ),
  method = "Haebara"
)

# ------------------------------------------------------------
# 8. EXTRACT COEFFICIENTS AND STANDARD ERRORS
# ------------------------------------------------------------

is_within_two_se <- function(
  estimate,
  truth,
  standard_error
) {
  if (is.na(standard_error)) {
    return(NA)
  }

  if (standard_error == 0) {
    return(
      abs(
        estimate - truth
      ) < 1e-8
    )
  }

  abs(
    estimate - truth
  ) <= 2 * standard_error
}

link_to_row <- function(
  link_object,
  direction_name,
  method_name,
  true_A,
  true_B
) {
  standard_errors <- c(
    A = NA_real_,
    B = NA_real_
  )

  if (
    !is.null(link_object$varAB)
    &&
    all(
      dim(link_object$varAB) == c(2, 2)
    )
  ) {
    standard_errors <- sqrt(
      pmax(
        diag(link_object$varAB),
        0
      )
    )

    names(
      standard_errors
    ) <- c(
      "A",
      "B"
    )
  }

  data.table(
    direction = direction_name,
    method = method_name,
    A_hat = link_object$A,
    B_hat = link_object$B,
    A_true = true_A,
    B_true = true_B,
    se_A = standard_errors[["A"]],
    se_B = standard_errors[["B"]],
    error_A = link_object$A - true_A,
    error_B = link_object$B - true_B,
    pass_A_within_2SE = is_within_two_se(
      link_object$A,
      true_A,
      standard_errors[["A"]]
    ),
    pass_B_within_2SE = is_within_two_se(
      link_object$B,
      true_B,
      standard_errors[["B"]]
    )
  )
}

link_results <- rbindlist(
  list(
    link_to_row(
      link_AB_SL,
      "formA_to_formB",
      "Stocking-Lord",
      A_true_AB,
      B_true_AB
    ),
    link_to_row(
      link_AB_HB,
      "formA_to_formB",
      "Haebara",
      A_true_AB,
      B_true_AB
    ),
    link_to_row(
      link_BA_SL,
      "formB_to_formA",
      "Stocking-Lord",
      A_true_BA,
      B_true_BA
    ),
    link_to_row(
      link_BA_HB,
      "formB_to_formA",
      "Haebara",
      A_true_BA,
      B_true_BA
    )
  )
)

cat(
  "\nLinking results:\n"
)

print(
  link_results
)

cat(
  "\nDetailed Form A -> Form B Stocking-Lord summary:\n"
)

print(
  summary(
    link_AB_SL
  )
)

# ------------------------------------------------------------
# 9. CONVERT FORM A PARAMETERS TO FORM B'S SCALE
# ------------------------------------------------------------

converted_A_to_B <- convert(
  A = link_AB_SL$A,
  B = link_AB_SL$B,
  coef = coef(
    models_for_linking$formA
  )
)

cat(
  "\nFirst converted Form A parameters:\n"
)

print(
  head(
    converted_A_to_B
  )
)

# ------------------------------------------------------------
# 10. SAVE ALL IMPORTANT OBJECTS
# ------------------------------------------------------------

fwrite(
  link_results,
  "results/sim_link_results.csv"
)

saveRDS(
  list(
    design = list(
      n_anchor = n_anchor,
      n_unique = n_unique,
      n_models_A = n_models_A,
      n_models_B = n_models_B,
      mu_shift = mu_shift,
      sd_group_B = sd_group_B,
      A_true_AB = A_true_AB,
      B_true_AB = B_true_AB,
      A_true_BA = A_true_BA,
      B_true_BA = B_true_BA
    ),
    data_A = data_A,
    data_B = data_B,
    model_A = model_A,
    model_B = model_B,
    item_fit_A = fit_A_table,
    item_fit_B = fit_B_table,
    models_for_linking = models_for_linking,
    link_AB_SL = link_AB_SL,
    link_AB_HB = link_AB_HB,
    link_BA_SL = link_BA_SL,
    link_BA_HB = link_BA_HB,
    converted_A_to_B = converted_A_to_B,
    link_results = link_results
  ),
  "results/sim_insurance_objects.rds",
  compress = FALSE
)

# ------------------------------------------------------------
# 11. COMPLETION CHECKS
# ------------------------------------------------------------

failed_A <- link_results[
  pass_A_within_2SE == FALSE
]

failed_B <- link_results[
  pass_B_within_2SE == FALSE
]

if (nrow(failed_A) > 0) {
  stop(
    "At least one estimated A was not within two standard errors of truth."
  )
}

if (nrow(failed_B) > 0) {
  stop(
    "At least one estimated B was not within two standard errors of truth."
  )
}

agreement_AB_B <- abs(
  link_AB_SL$B
  -
  link_AB_HB$B
)

cat(
  "\nAbsolute Stocking-Lord vs Haebara difference for A->B B:",
  round(
    agreement_AB_B,
    6
  ),
  "\n"
)

cat(
  "\nPASS: Simulation Insurance recovered the known transformations.\n"
)
