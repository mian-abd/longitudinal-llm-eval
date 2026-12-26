# Analysis Rules, Second Pair: GSM8K to GSM-Symbolic

Frozen 2026-12-25, before any model was asked anything. Changes go in the last section.

**Question.** GSM-Symbolic rewrites 100 GSM8K problems with new names and numbers. Do such
milder changes also break the link?

## Data

- 100 problems. Each is asked in its original form **twice** and in 5 renamed copies (seeded
  draw from 50). 700 answers per model and mode.
- The second asking of the original is the control: nothing changed, so any shift is noise.
- Models: every OpenRouter chat model that fits the rule in `python/pair2_models.py` (paid,
  text only, no reasoning mode, output price at most 2 dollars per million tokens, not a
  special-purpose tool). One fixed provider per model, temperature 0.
- Same prompt for both versions, so unlike the first pair there is no prompt difference.

## Two ways of asking

| Mode | Instruction |
|---|---|
| Direct | Reply with the final number only |
| Step by step | Work it out, then give the number |

The link breaks down when most problems are easy for most models: in simulation, at 88%
correct it shows an error of −0.29 with no change at all (`R/design_second_pair.R`).
**Rule:** a pilot asks 5 models the *original* problems in both modes. The mode with mean
accuracy closer to 50% is the main one. For the other mode only accuracy is reported.

A model is left out if it scores under 10% or over 90% on the originals in the main mode, or if
over 20% of its replies contain no number. At least 30 models must remain.

## Measures

- **Shift:** Rasch difficulty of the renamed copy (mean of 5) minus the original, all models
  together. Control: second asking minus first.
- **Link error:** as in `analysis_rules.md` section 5, for M1, M2, M4, M7 and M8 (k = 3, 5,
  10), on the date split (listing date) and 100 family splits. M3 is left out: with about 20
  models per side the fit statistics are too noisy. There is no M5, since no problem is
  unchanged.
- **Correction for easy problems:** the same link computed with the second asking in place of
  the copies has a true error of zero. Its value is reported beside every link error.
- Intervals: 95%, resampling model families and problems together, 1,000 resamples.

## Reading the result

| Outcome for M1 on the date split | Conclusion |
|---|---|
| Interval inside ±0.30 | Mild rewording is safe to that precision |
| Interval excludes zero and size above 0.10 | Mild rewording also distorts the link |
| Anything else | Cannot tell with 100 problems |

**Prediction:** the copies are harder, by much less than the 1.24 logits found for added
options. If the shift is above 0.6 (half of that), the prediction is wrong.

## Changes after freezing

| Date | Change | Reason | Before any answer was collected? |
|---|---|---|---|
| 2026-12-25 | Problems that all or no models get right are given a finite difficulty | Dropping them from one form only was part of the false error on easy problems. In simulation it falls from about −0.29 to −0.20 | Yes |
