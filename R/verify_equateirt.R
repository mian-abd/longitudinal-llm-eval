# Verify that mirt and equateIRT work together correctly.

# Load the required packages.
library(mirt)
library(equateIRT)

# Load the response datasets included with equateIRT.
data(
  "data2pl",
  package = "equateIRT"
)

# Fit one IRT model to each of the five test forms.
m1 <- mirt(
  data2pl[[1]],
  1,
  SE = TRUE,
  verbose = FALSE
)

m2 <- mirt(
  data2pl[[2]],
  1,
  SE = TRUE,
  verbose = FALSE
)

m3 <- mirt(
  data2pl[[3]],
  1,
  SE = TRUE,
  verbose = FALSE
)

m4 <- mirt(
  data2pl[[4]],
  1,
  SE = TRUE,
  verbose = FALSE
)

m5 <- mirt(
  data2pl[[5]],
  1,
  SE = TRUE,
  verbose = FALSE
)

# Store the five fitted models together.
model_list <- list(
  m1,
  m2,
  m3,
  m4,
  m5
)

# Give each form a stable name.
test_names <- paste0(
  "test",
  1:5
)

# Convert the fitted mirt models into an equateIRT object.
mod2pl <- modIRT(
  est.mods = model_list,
  names = test_names,
  display = FALSE
)

# Link test 1 onto the scale of test 2.
link_12 <- direc(
  mods = mod2pl,
  which = c(1, 2),
  method = "mean-mean"
)

# Print the complete result.
print(link_12)

# Print the coefficients clearly.
cat(
  "\nRecovered A =",
  link_12$A,
  "\n"
)

cat(
  "Recovered B =",
  link_12$B,
  "\n"
)

# Known tutorial values.
expected_A <- 1.21061
expected_B <- -0.14242

# Allow tiny differences in the last decimal places.
tolerance <- 0.001

# Stop with an error if the result is incorrect.
stopifnot(
  abs(link_12$A - expected_A) < tolerance
)

stopifnot(
  abs(link_12$B - expected_B) < tolerance
)

cat(
  "\nPASS: mirt and equateIRT are working correctly.\n"
)
