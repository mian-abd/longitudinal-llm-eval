# Research Plan, Version 3

2026-12-26. Follows [`research_plan_v2.md`](research_plan_v2.md), whose phases 0 to 6 are done.
**The paper waits until gates G9 to G12 below are settled.**

## 1. Why another plan

Version 2 answered its question: changed questions cannot link two versions. A critical review of
that work found no wrong numbers, but it would not survive peer review yet.

| Weakness | What fixes it | Study |
|---|---|---|
| The main result is partly arithmetic: anchors that all move the same way must break a link | Show *when* anchors work and when they stop working, not only that they fail once | A |
| Remedies were compared unfairly: reruns used 12,032 answers per model, unchanged questions used none | Compare error against the number of answers bought | B |
| Only group averages were judged | Judge single models and close pairs too | B |
| The rerun rule was chosen after seeing the data | Freeze it, then test it on data nobody has opened | C |
| Old open models, answers picked by likelihood, no reasoning | A controlled experiment with modern models that show their working | D |
| Only one real revision | Two more, each with a different kind of change | A, E |
| Nothing a benchmark maker can use | A small tested tool | F |

## 2. The question

> **When can kept questions link two versions of a benchmark, and when they cannot, what is the
> cheapest bridge that can be trusted?**

This is still the original proposal, linking benchmark variants with validated anchor items. It
adds the limits of validation and the price of the alternative.

**What would be new.** Read in full on 2026-12-26:
- *Growing Pains* (arXiv 2604.12843) links a growing set of benchmarks through identical questions. It
  has no revised version and no changed questions.
- *Costa* (arXiv 2608.14903) asks for designed panels of shared models spread over the score range, from
  bridges of six and seven systems. It tests no design.
- A search found no tested answer to how many models and questions a bridge needs, or which models to
  pick. Confidence that this is open: moderate. Most other papers were seen as abstracts only.

## 3. What we already know

From exploratory runs on the MMLU to MMLU-Pro data. These set the design and prove nothing by themselves.

**Screening works only when few anchors changed** (`R/explore_screen_limit.R`). Extra error in logits
when a known share of 300 anchors went from 4 to 10 options:

| Share changed | 0% | 10% | 20% | 30% | 50% | 80% |
|---|---|---|---|---|---|---|
| All anchors, date split | 0.03 | 0.11 | 0.22 | 0.34 | 0.56 | 0.91 |
| Outliers dropped, date split | 0.06 | 0.09 | 0.11 | 0.17 | 0.34 | 0.70 |
| Outliers dropped, family splits | 0.13 | 0.15 | 0.23 | 0.29 | 0.53 | 0.94 |

**A small bridge is nearly as good as a full one** (`R/explore_bridge_cost.R`). Typical error of the
group average in points, single shift, models picked across the score range:

| Models rerun | 100 questions | 300 | 1,000 | All 12,032 |
|---|---|---|---|---|
| 3, date / family | 3.1 / 3.4 | 2.6 / 2.6 | 1.6 / 2.1 | 1.5 / 1.7 |
| 5 | 2.4 / 3.1 | 2.0 / 2.0 | 1.5 / 1.8 | 1.3 / 1.6 |
| 10 | 2.2 / 2.6 | 1.6 / 1.8 | 1.2 / 1.5 | 1.1 / 1.3 |

## 4. Which data may be used for what

| Role | Data |
|---|---|
| **Development** (choose methods freely) | The 179 models on MMLU to MMLU-Pro; GSM8K to GSM-Symbolic |
| **Confirmation** (opened only after the rules are frozen) | Leaderboard models run with a chat template, up to 178, never analysed; the modern-model experiment; MMLU-Redux; HumanEval+ |

One look per confirmation set. Anything tried after opening it is labelled exploratory.

## 5. Studies

### A. When do kept questions work as anchors?

- **A1, mixed anchors (development).** Finish the table above: anchor counts 50, 100 and 300; size of the
  change (P and O questions); three more screens (most common shift, trimmed, model-based).
  *Output:* a chart of share changed against error, with the safe region marked.
- **A2, a real light revision (confirmation).** MMLU to MMLU-Redux: 5,700 questions with corrected answer
  keys. We hold every model's chosen option, so its answers can be regraded with no new model runs.
  *Prediction:* few questions change, so using all of them gives an error within 0.10 logits, and
  dropping outliers does no worse.
  *If wrong:* the limit found in A1 does not carry over to other kinds of change, and we say so.
- **A3, a warning sign.** Without shared models, a common move cannot be told apart from a real ability
  gap. Show this on paper in half a page, then test how often the share of anchors dropped gives a
  warning. *Prediction:* it does not warn when most anchors changed.

### B. What is the cheapest bridge? (development)

Models rerun (2, 3, 5, 10, 20) × questions (50, 100, 300, 1,000, all) × how models are picked (random,
spread over scores, one per family) × link.

| Link | Why it is included |
|---|---|
| Raw score as is; single shift in points; straight line | The obvious cheap options |
| Shift in logits; shift and slope; slope pulled toward 1 when few models are rerun | Rasch versions; the last should be safest with 3 to 5 models |
| Circle-arc; equipercentile (10 or more models) | Standard small-sample methods in testing |
| Unchanged questions alone; unchanged questions plus a few reruns | Anchors, and both together |
| Anchors with fixed parameters, as in Growing Pains | Closest published method |

**Scores, all reported:** error of the group average, error for one model, share of old/new pairs in the
right order, the same for pairs within 2 points, and answers bought. The old "0.10 logits" standard
stays for group averages.

### C. Does the recipe hold on fresh models? (confirmation)

- Freeze one recipe from B, with its expected error. Current favourite: 10 older models spread over the
  score range, 300 random questions, shift and slope.
- Test it on the chat-template models. Their two runs also differ in the use of a template, so this is a
  harder test than the first.
- **The recipe passes if** its typical group error is at most 2.5 points on both the date and family
  splits, and it orders close pairs better than unchanged questions do.
- Report the expected against the actual error. Being right about the error matters as much as being small.

### D. Do modern models show the same thing? (confirmation)

- About 45 hosted models from 10 families, the same list rule as before, showing their working.
- 400 reused questions in **both** the 4-option and 10-option form, plus 200 unchanged questions asked
  twice. 1,200 answers per model, 54,000 in all, with one prompt throughout. Only the options differ, so
  no control group has to be trusted.
- **Precision** (`R/design_modern.R`): the shift is known to about ±0.09 logits (one standard deviation).
- *Prediction:* the shift is above 0.10 but below the 1.24 found before, because working removes most
  guessing. *If it is not above 0.10:* the main result applies to likelihood scoring only.
- Then test links as in C. Same recipe, no changes.
- A pilot of 5 models on 100 questions sets the price and checks for scores over 90%. If the average is over
  90%, harder subjects are drawn first, by a rule written before the pilot.

### E. A stricter test instead of a changed question (confirmation, optional)

HumanEval to HumanEval+: same 164 problems, far more tests per problem, 31 public sets of model answers. A
score can only fall. Needs running code written by models, so it is run in a sealed container with no
network. Done only if A to D are finished, because 31 models are few.

### F. Tool

One script: give it two tables of right and wrong answers, and which models took both. It returns the
link, the expected error, a warning if anchors moved together, and the number of further reruns needed for a
target error. *Done when* it reproduces the tables in this project and passes on simulated data.

## 6. Order of work and gates

| Step | Work | Needs | Gate |
|---|---|---|---|
| 1 | Correct earlier claims | Nothing | Done 2026-12-26 |
| 2 | B and A1 on development data | Nothing | **G8:** a separate Python version agrees |
| 3 | Write and freeze `analysis_rules_v3.md` | Step 2 | **G9:** frozen and pushed before any confirmation data is opened |
| 4 | A2, regrade with MMLU-Redux | One small public download (CC BY 4.0) | **G10:** at least 95% of the 5,700 questions match by text |
| 5 | C, fetch and test chat-template models | About 60 GB read and discarded, a few MB kept | **G11:** at least 60 models reproduce their published scores |
| 6 | D, pilot then full run | OpenRouter, 9 to 17 dollars, stop at 20 | **G12:** pilot under 90% and within budget |
| 7 | A3, F, then E if worthwhile | Nothing; a container for E | |
| 8 | Repeat the novelty search, then decide on the paper | Nothing | See section 7 |

Costs in step 6 come from the GSM runs (16 cents per 1,000 worked answers), doubled at the top end because
these questions are longer.

## 7. When is it ready for a paper?

All of these:
1. The recipe was tested on data it was not built on, and its stated error was right or its failure is
   explained.
2. The result holds, or clearly does not, for modern models that show their working.
3. Anchors have been shown both working (few changed) and failing (most changed) in real revisions.
4. Every number in the main tables was reproduced by a second program.
5. A repeat critical review finds no unanswered objection of the first rank.

**What would make us stop or change course**
- The recipe fails on both C and D: the paper becomes "rerun everything", with the evidence for it.
- Someone publishes the bridge design first: keep A and D, and cite them.
- D shows no shift: narrow the title and claims to likelihood scoring.

## 8. Risks

| Risk | What we do |
|---|---|
| Hosted models change or vanish | Fixed provider per model; all replies kept; run in one go |
| Few families, related models | Report leave-one-family-out ranges, not intervals alone |
| Too many methods, one wins by luck | Choose on development data only, one frozen recipe |
| Unequal ability spread between versions breaks a single shift | Slope is part of the recipe; tested in D |
| MMLU itself may be contaminated | The truth is defined as "the gap MMLU would have shown", nothing more |

## 9. Left out on purpose

- **Terminal-Bench:** no public results by model for the newer version, and running agents is costly.
- **SWE-bench subsets:** a choice of questions, not a revision. Only 93 problems are shared by Lite and
  Verified.
- **Predicting which questions will drift from their text:** option count alone does not predict it well.
  Worth a later project.
- **The August six-benchmark audit:** supporting material only.
