# Analysis rules, frozen

**Frozen 2026-12-25**, before any comparison of changed with unchanged questions.
Until now only total scores and data quality have been looked at (40 pilot models). Later
changes are allowed only as dated entries in section 8, and anything not listed here is
reported as **exploratory**.

## 1. Models

- **Main set (C0):** usable models scoring at least 35 on MMLU: 134 models, 19 families
  (`results/model_families_v2.csv`).
- The cut uses MMLU only, never MMLU-Pro.

## 2. Questions

- The 6,755 clean matched questions (`results/mmlu_pro_item_map.csv`), in groups **U**
  (same options, same order), **O** (now 10 options) and **P** (everything else).
- When one MMLU question appears twice in MMLU-Pro, one copy is kept by a seeded draw.
- A tied answer counts as the leaderboard scored it.

## 3. Estimation

- Rasch model, marginal maximum likelihood, normal ability, free variance, all questions
  of a test calibrated together. Own R code, checked against `mirt` and `equateIRT`.
- **Links** drop anchors that everyone or no one in a calibration group got right, as
  standard software does. **Shifts (Q1)** keep them, using the usual edge correction
  (total s of n becomes s(n − 1)/n + 0.5), because dropping them would remove the
  questions that became hardest.
- Linking constants: **Stocking–Lord** (primary), Haebara and mean-mean (checks).

## 4. Q1: how far did questions move?

- Shift of a question = Rasch difficulty in MMLU-Pro minus difficulty in MMLU, both
  estimated on the same models with their mean ability set to zero.
- **Main test (C5, H1):** the O minus U difference in shift, from a regression of shift on
  group with a separate level for every combination of the 14 subjects and 5 equal bands
  of MMLU difficulty.
- **H1 is supported** if the difference is above 0.10 logits and its 95% interval is above
  zero. **G5** passes under the same condition.
- **H2:** for each model, its own O shift and U shift are solved from its scores, given its
  MMLU ability. H2 is supported if the O minus U difference falls as ability rises, with
  the interval of the slope below zero.

## 5. Q2 and Q3: link error

- The **old** group is treated as having taken only MMLU, the **new** group only MMLU-Pro.
- **Answer key:** the new group's ability on the old group's MMLU scale, from its real MMLU
  answers.
- **Error** = linked gap − true gap, where gap is new minus old. Negative means models on
  the new version look worse than they are.
- **Splits.** *Date:* at the median Hugging Face creation date, older models in the old
  group. *Family:* 100 seeded random divisions of whole families, each side holding at
  least 40% of the models. *Random:* 100 seeded random halves.
- Error is also given in **MMLU points**: predicted minus actual mean MMLU score of the new
  group.

| Method | Definition |
|---|---|
| M0 | MMLU-Pro score read as if it were an MMLU score |
| M1 | All matched questions as anchors |
| M2 | M1, then repeatedly drop anchors whose difficulty change is more than 1.645 robust standard deviations from the median |
| M3 | M1 without anchors outside the 0.5 to 1.5 band on infit or outfit in either group; also with the 0.8 to 1.2 band |
| M4 | As many anchors as M2 (and M3) keep, chosen at random; mean of 200 draws |
| M5 | Group U only |
| M6 | M1 with a guessing floor of 1 / number of options in both calibrations |
| M7 | Straight line from MMLU-Pro score to MMLU score, fitted on k old models run on both |
| M8 | k old models rerun on MMLU-Pro; their mean ability difference sets the link |

M7 and M8 use k = 3, 5, 10, averaged over 200 seeded draws. Their error is reported as the
typical size over draws (RMSE), since a user makes only one draw.

## 6. What counts as a result

| | Rule |
|---|---|
| **C1** | An error matters if it is above 0.10 logits in size and its 95% interval excludes zero. For a question that half the models get right, 0.10 logits is 2.5 percentage points |
| **C2** | A method works if its error is within 0.10 logits on the date split and its RMSE over family divisions is within 0.10 |
| **C3** | A screen adds something if its error is smaller than that of random removal (M4) on both |
| **C4** | Intervals: 95% percentile, resampling whole families, 1,000 resamples |
| **H3** | Supported if M1 on the date split is below −0.10 with its interval below zero |
| **H4** | Supported if M2 and M3 both fail C2 |
| **H5** | Supported if M8 with k = 10 has a smaller typical error than M2 and M3 on both splits |

## 7. Sensitivity checks, all reported

All 179 models; cut at 40; same precision on both tests; without models that tied on more
than 10% of MMLU-Pro answers; without the 20 questions corrected later; without MMLU-Pro's
non-MMLU questions; one subject at a time; guessing floor in Q1; strongest family
(Mistral 7B) left out; other bands and weights for the main test.

## 8. Changes after freezing

| Date | Change | Reason | Before the comparison was run? |
|---|---|---|---|
| 2026-12-25 | Joint instead of marginal maximum likelihood | With 12,000 or more questions per model, abilities are known to about 0.02 logits. The fixed grid used by marginal estimation is ten times coarser than that. At this length the two methods agree | Yes |
| 2026-12-25 | M6 compares anchor curves with the guessing floor taken out | The floor differs between versions by design, so leaving it in would put the change back | Yes |
| 2026-12-25 | M0 and M7 are turned into logits through the old group's MMLU curve | So that every method has an error on both scales | Yes |
| 2026-12-25 | Removed a remark that 0.10 logits is about the gap between neighbouring models | It was not backed by a source | Yes |
| 2026-12-25 | Linking uses a shift only (A = 1); a free scale constant is an extra check | In a Rasch model all slopes are 1, and `equateIRT` fixes A for that reason | Yes |
