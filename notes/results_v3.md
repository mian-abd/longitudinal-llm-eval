# Results of plan v3

*2026-12-26. Rules: [`analysis_rules_v3.md`](analysis_rules_v3.md), frozen before any of these data were opened.
"Date" divides older from newer models, "family" is the typical error over 100 divisions of model families.*

## 1. Outcomes against the frozen rules

| Test | Rule | Outcome |
|---|---|---|
| C, 142 unseen models | R1: E10 off by at most 2.5 points on both splits | **Pass**, 1.2 and 2.3 |
| | R2: orders pairs under 2 points apart better than unchanged questions | **Pass**, 63% and 63% against 53% and 59% |
| | R3: stated error right within half to one and a half times | **Yes**, 0.89 and 1.34 |
| A2, MMLU to MMLU-Redux | A1: all kept questions within 0.10 logits on both splits | **Not supported**, 0.19 and 0.11. We predicted the opposite |
| | A2: dropping outliers is no better | **Supported**, 0.22 and 0.56 |
| D, modern models | D1, D2, D3 | Running |

## 2. Unseen models (study C)

| Method | Group, date | Group, family | One model, date | One model, family |
|---|---|---|---|---|
| Raw score | 32.6 | 32.7 | 33.2 | 33.1 |
| All kept questions | 15.2 | 15.0 | 16.4 | 15.8 |
| Unchanged questions only | 4.6 | 3.4 | 7.8 | 6.0 |
| **E10: 10 models, 300 questions** | **1.2** | **2.3** | **7.7** | **6.4** |
| Unchanged questions plus 10 reruns | 2.3 | 1.6 | 6.7 | 5.2 |

- **The family result is close to the limit** (2.28 against 2.5).
- **We understated the error for one model:** 3.6 and 4.0 stated, 7.7 and 6.4 found. A few models collapse under the chat
  template; one goes from 80% to 11%. Without the 6 at or below 15% on MMLU-Pro (exploratory) it is 5.0 and 4.7.
- **Unchanged questions alone did worse than before** (2.0 and 2.3 in the development set). They are not a safe choice.
- **With only the 49 models tested on the June 2024 questions** R2 fails on families (59% against 60%). Exploratory.
- **The main finding repeats** (exploratory): the change from 4 to 10 options costs 1.24 logits (1.20 to 1.35).

## 3. A light revision (study A2)

5,321 questions kept their key and 100 got a new one, so 1.8% changed.

| Link error in logits, date / family | MMLU to Redux | Nothing changed (exploratory) |
|---|---|---|
| All kept questions | 0.19 / 0.11 | 0.13 / 0.09 |
| 20% trimmed | 0.22 / 0.19 | 0.18 / 0.19 |
| Outliers dropped | 0.22 / 0.56 | 0.20 / 0.56 |

- **Most of the error is there without any change.** A Rasch link between two groups of models is off by about
  1.5 points here even when both answer the very same questions. The date rule could not have been met.
- **For a change this small, no link is better than a link.** Reading the Redux score as an MMLU score is off by 1.4 and 1.3
  points; linking through all kept questions gives 2.2 and 1.5.
- **Dropping outliers is harmful.** Groups of models differ in which questions they find hard, and the screen removes those
  questions first.

## 4. Why kept questions cannot warn you

Suppose every kept question becomes harder by the same amount *c*, and the new models are better than the old ones by *g*.
The new models' results on the kept questions then look exactly like those of models that are better by *g* − *c* on
questions that did not change. The two cases give the same data. Without a model that took both versions, or a question known to be
unchanged, nothing in the answers can tell them apart.

Outlier screens compare questions with each other, so they only see a question that moved *differently* from the rest. In the
development data the usual screen dropped 22 to 25% of the anchors whether none or all of them had changed
(`results/anchor_grid.csv`, date split).

## 5. A tool

[`R/link_versions.R`](../R/link_versions.R) does the recipe on two answer tables and states its own error. On 200 draws from each model
set the group error stayed inside twice the stated error in 97 to 99% of cases. It tends to overstate that error, by up to a factor
of two. For one model on the unseen set and the date split it understated it (4.5 against 7.8).

## 6. Checked by a second program

Separate Python code from the per-model files gives, for the unseen models, 1.25 and 2.19 points and a shift of 1.25; for Redux,
0.19 and 0.11, and 0.13 and 0.09 with nothing changed.
