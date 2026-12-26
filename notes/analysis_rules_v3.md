# Analysis rules for the confirmation tests of plan v3

**Frozen 2026-12-26**, before MMLU-Redux, the chat-template models or the modern-model answers were
opened. Methods were chosen on the development data only (`results/bridge_grid_*.csv`,
`results/anchor_grid.csv`). Changes go in the last section, dated. Anything else is exploratory.

## 1. The recipe being tested

**E10.** Rerun 10 older models on 300 random questions of the new version.
- *Models:* sort the older models by old score, cut into 10 equal bands, take one from each band, from
  a family not used yet if the band has one.
- *Link:* equipercentile. Match the sorted new scores of the 10 models to their sorted old scores,
  join the points with straight lines, and extend beyond both ends with the ratio of standard deviations.
- New models are scored on the same 300 questions.

**Why this one.** It had the smallest worst case over four development cells (two benchmark pairs, date
and family splits): 1.7 points. The next best were 2.2 to 2.3, and a single logit shift 6.6.

**Its stated error** (typical size, points), from MMLU to MMLU-Pro:

| | Date split | Family splits |
|---|---|---|
| Group average | 1.3 | 1.7 |
| One model | 3.6 | 4.0 |

**Reported beside it, without choosing a new winner:** raw score; shift, line and circle-arc in points; shift,
slope, and slope pulled toward 1 in logits; all kept questions; unchanged questions only; unchanged questions plus
reruns; and E10 with 5 and 15 models. Code: `R/bridge_methods.R`.

## 2. Splits and scores

- *Date:* median date, older models in the old group, 200 draws. *Family:* 100 seeded divisions of whole
  families, at least 40% of models a side, 3 draws each.
- Truth: the new group's real scores on the old version.
- Scores: typical error (root mean square) of the group average and of one model, share of old/new pairs
  in the right order, and the same for pairs under 2 points apart.

## 3. Study C: chat-template models

- **Models:** on both leaderboards by name; MMLU-Pro run with a chat template; same weights at both
  runs; both runs reproduce the published score; MMLU at least 35; not among the 179 development models.
  At least 60 must remain (G11). Families are assigned before any link is computed.
- **Questions:** as in `analysis_rules.md`.

| Rule | Outcome |
|---|---|
| **R1** | E10 **passes** if its group error is at most 2.5 points on both the date and family splits |
| **R2** | E10 **orders close pairs better** than unchanged questions if its share is higher on both splits |
| **R3** | The **stated error was right** if the observed group error is between half and one and a half times the stated one, on both splits |

## 4. Study A2: MMLU to MMLU-Redux

- Old version: the Redux questions with their original MMLU key. New version: questions marked correct, plus
  those whose key was corrected to one single option. Other faulty questions are not in the new version.
- Our stored choices of the 134 main models are graded with both keys. No model is rerun.
- Matching is by question and option text. At least 95% must match (G10).
- Links through the kept questions, date and family splits, as in `analysis_rules.md`: all kept, trimmed 20%,
  outliers dropped, and only those with an unchanged key.

| Rule | Outcome |
|---|---|
| **A1** | "Light revisions are safe to link" is **supported** if all kept questions give an error within 0.10 logits on date and at most 0.10 on families |
| **A2** | "Screening is not needed" is **supported** if dropping outliers is no closer to the truth than all kept questions on both splits |

*Prediction:* both supported.

## 5. Study D: modern models

- **Models:** the 45 in `results/pair2_models.csv`, same fixed providers, temperature 0. A model no longer
  offered is left out, not replaced.
- **Questions:** 400 O questions, drawn at random within MMLU-Pro subjects in proportion to their number,
  asked in the 4-option MMLU form and the 10-option MMLU-Pro form; 200 random U questions asked twice.
  Questions whose answer was corrected later are left out. 1,200 answers per model.
- **Prompt:** the same for every question: the question, lettered options, and an instruction to reason
  step by step and end with "Answer: <letter>". At most 1,500 tokens. A reply with no letter counts as wrong.
- **Pilot:** 5 models (as in pair 2), 100 of the O questions, 4-option form only. If their average is over 90%, the
  O questions are drawn again from those under 60% correct among the development models.
- **Models kept:** at least 30% right on the 4-option form, and under 20% of replies without a letter. At least 30 must
  remain. Spending stops at 20 dollars.

| Rule | Outcome |
|---|---|
| **D1** | The 10-option form is harder by more than 0.10 logits and its interval is above zero: **the shift holds for modern models**. Interval inside ±0.10: **it does not**. Anything else: cannot tell |
| **D2** | E10 passes under R1 and R2, with 300 of the 600 new questions |
| **D3** | Linking through all kept questions (two thirds changed) has an error beyond −0.10 logits with its interval below zero |

Shift: Rasch model on all forms together, extreme questions kept finite, intervals from 1,000 resamples of
families and questions. *Predictions:* shift between 0.10 and 1.24; D2 and D3 hold.

## 6. What the three results mean together

- E10 passes in C **and** D: recommend it, with the larger of the observed errors.
- It passes in one: recommend it for that setting and say where it fails.
- It passes in neither: recommend rerunning every older model that matters.

## Changes after freezing

| Date | Change | Reason | Before the data were opened? |
|---|---|---|---|
| 2026-12-26 | Study A2, made exact: "marked correct" is error type `ok`; "corrected to one single option" is error type `wrong_groundtruth` with exactly one option given (letter, or digit counting from 0), different from the old key. Everything else is left out of the new version | The file writes corrections in several ways. 278 of 280 `ok` rows with a digit agree with the key when counting from 0 | Labels seen, no answers graded and no link computed |
| 2026-12-26 | Study D: a question that a kept model's provider refuses to answer (an error in either form, after retries) is dropped in both forms for every model. A model refused on more than 5% of questions is left out | In the pilot one provider's content filter blocked one question. The Rasch code needs complete tables | Pilot seen (4-option form only, 66.5% correct), 10-option form not asked |
| 2026-12-26 | Study D, made exact: the D1 shift is the average change of the O questions minus that of the U questions, all four sets in one Rasch fit, as in `R/design_modern.R`. D3 uses the date split. "Right on the 4-option form" for keeping a model means the O questions in that form | The text left it open | Yes: only reply counts have been looked at |
| 2026-12-26 | Study D: replies that a provider ended with "content_filter" or "error" count as refused, like an outright error, and not as wrong. "error" ones are asked again once the run is over | Twelve of the first 15,000 replies ended this way and were stored as empty answers | Yes: only the reasons for stopping were counted |
