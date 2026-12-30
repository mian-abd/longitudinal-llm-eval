# Rules: the same questions, asked, run and graded at two places

*Frozen on 30 December 2026. **Rules frozen before opening; the data and a related analysis are already public** (section 9). For this test no score has been computed for display or shown; what was known before stands in sections 3 and 9. Read so far: names of runs, models and columns, dates, file sizes, numbers of questions, HELM's settings files, the questions of both places, the prompts of 6 subjects, and from the leaderboard's result files the lines with the version of the program, the version of the weights and the number format. Programs have read the verdicts of all runs for the blind checks of section 3, which print only passed, failed or counts.*

## 1. The question
Condition 2 of the working thesis says: *the connecting questions must be asked, run and graded the same way.* For the average of all models a frozen test (the function-calling leaderboard) did not confirm it: it failed in 3 of 3 cases. For **single models** we only have numbers found after opening. So: if two organisations ask, run and grade the same questions, word for word, does the forecast for one model fail?

## 2. The comparisons

| | M | R | G | C |
|---|---|---|---|---|
| Benchmark | MMLU | MMLU | GSM8K | MMLU |
| From | HELM (Stanford) | the leaderboard's first run of the pair | HELM Lite | the leaderboard's first run |
| To | first Open LLM Leaderboard (Hugging Face), latest run | its last run of the pair, **same version of the program** | the leaderboard, latest run | its latest run, **changed version** |
| Questions | 57 subjects, 14,042 | the same | the 1,000 HELM drew from the 1,319 of the test part | as M |
| Models, makers | 23, 10 | 33, 14 | 26, 11 | 14, 9 |
| Role | **decides on condition 2** | control: what a repeat gives | second verdict, weak | shown, no verdict |

**M.** Both show the same five examples of the development part, in another order, and nearly the same words: HELM writes "Question:" before each question, the leaderboard does not (looked up in the prompts of 6 subjects, before the freeze). HELM reaches the two Cohere models through a chat interface; for the other fine-tuned models its settings do not say. HELM lets the model write one token and compares it with the letter; the leaderboard takes the likeliest of the four letters.

**R.** Same questions, words, examples and program. In 29 of the 33 pairs something else changed: the number format (two kinds of 16 bit) in 25, the commit of the model's files in 16, which can change without new weights; 20 pairs lie on different days. So R is not a pure repeat but "the same organisation, the same program", and its miss is expected to be at least as large as that of a pure repeat. If R is below, a change of number format alone is an unlikely reason for M above. R is mostly fine-tuned models (20 of 33), M mostly base models (17 of 23); they share 3 models and 8 makers (Cohere and Databricks are only in M).

**G.** HELM writes "Q:" and "A:", its own five worked examples, stops at an empty line and looks for the last number (`final_number_exact_match`). The leaderboard has other examples and its own stop rule, and looks for the number after "####". Its stop rule ends a reply at the first ":", which can cut it short; users of the leaderboard pointed this out ([discussion 770](https://huggingface.co/spaces/open-llm-leaderboard/open_llm_leaderboard/discussions/770), [674](https://huggingface.co/spaces/HuggingFaceH4/open_llm_leaderboard/discussions/674)). *Above* on G is therefore expected because of a known fault and is weak evidence.

In M and G the place of running and the number format can differ too. That belongs to running a benchmark elsewhere and is not taken apart.

## 3. The data
- HELM: public bucket `crfm-helm-public`, latest version of each run; MMLU `display_predictions.json` (`exact_match`), GSM8K `per_instance_stats.json`. Leaderboard: `open-llm-leaderboard-old/details_*`, column `acc` or `metrics.acc`.
- **Target run** in M and G: the latest full run that is not 4 or 8 bit, for every model. A run counts as full with 14,042 or 1,319 questions.
- **R:** per model the version of the program with the longest time between its first and last full run; per maker the four models with the longest time. **C:** first and last full run, if the version differs; at most four a maker.
- The list with every run: `results/places_models.csv`, made from names, dates and settings.
- 45 of the 111 MMLU runs of the leaderboard (with GSM8K 137) are here from the first study, one run per model; 12 of them are targets in M. Their results were used there (MMLU to MMLU-Pro). Nobody here has opened HELM's verdicts for single questions, or compared two runs of one model.
- Neither store states a licence for the results. Only counts and derived numbers are published, no question and no reply.

**Blind checks before the freeze.** Only passed, failed or counts are printed.
1. Every question of HELM is found once, by its text and options, among the leaderboard's; the order of questions is the same in all files of a place, or is put right by text. In every HELM run the questions are the same (checksums of the file).
2. Only 0 and 1, nothing missing. The keys agree: on the leaderboard the verdict must follow from the likeliest letter and our key (ties aside), at HELM from the written letter; for GSM8K HELM's final number must be ours. A run that fails is left out and named. A question to which HELM has another key, or accepts two letters, is left out at both places, in all comparisons on that benchmark; only their number is printed.
3. No two *different* models with the same row at the same place (rows of zeros aside). If there are, all of them are left out, in every comparison that uses that run.
4. Mixed-up models: after taking out the means of questions and models, a model is left out only if its own row at the other place is not among the 20% that go best with it **and** it and a model of another maker are each other's best match. Otherwise the number is only printed. A model failing the first half alone stays unless its settings prove a mix-up.
5. Counts only: empty replies; in M the share of HELM's replies that are not A, B, C or D; in G the share of leaderboard replies without "####". These shares are limits for a score, so per model only yes or no (section 8, row 4) is written before the opening.
6. Exact copies in R: number printed. Two of the 45 kept runs are fetched again and must be the same.
7. A missing file stops everything; no model is dropped because of a failed download.

More than 4 models left out by check 4 in M: not held.

**What the blind checks gave (30 December 2026, no score printed).** All 14,042 and 1,000 questions of HELM were found; HELM has another key, or takes two letters, in 4 of MMLU and none of GSM8K, so **14,038 and 1,000 questions** are used. No row missing, one set of questions in all HELM runs of a benchmark, both kept runs fetched again are the same, no two different models with the same row, no mixed-up model (every model's own row is among the best 20%), no run left out. 6 of the 33 repeats of R are exact copies. In G, 8 of the 26 leaderboard runs have over 20% of replies without "####". **Used: M 23 models of 10 makers, R 33 of 14, G 26 of 11, C 14 of 9.** Trial runs of the program and of a second one, written from this text alone, agree on made-up verdicts.

## 4. The models
1. The same weights by name at both places, checked by hand. Out: Mistral-7B-v0.1 in M, because HELM's settings name the endpoint `mistral-tiny`, which by the provider's [announcement](https://mistral.ai/news/la-plateforme/) served 7B Instruct v0.2; Pythia 12B (another version). Not on the leaderboard: Mistral 7B Instruct v0.3, Qwen2 72B, Snowflake Arctic.
2. **Maker**: who trained the base model from scratch, as in the HellaSwag test.
3. **Broken runs.** A run that fell apart at one place would pull the line of all other models with it: one such model of 23 is enough for "above". So a model is taken out of the line and the score if it has under 30% at one place and at least 40% at the other (MMLU), or under 10% and at least 20% (GSM8K). It is counted and named in every sentence of section 7, and K with it stands beside.
4. **Floor**, at the place the forecast starts from: 35% (MMLU), 10% (GSM8K).
5. Every maker counts the same. Not held with fewer than 9 makers (M, G) or 8 (R) after 3 and 4.

## 5. The deciding number
**K**, as in the HellaSwag test: the typical miss for one model in points, with the noise of the questions taken off. The forecast comes from a line on logits through the models of all other makers, straight and as a parabola. Models outside the range of all other makers are not scored. Noise: 20 blocks of questions, each taken out at both places at once, 100 deals. Limits: one maker left out at a time.

**Limit: 1.5 points**, the one of the HellaSwag test. It is kept, not derived from M's noise, which is far smaller (about 0.3).

| Verdict, for M, R and G each | when |
|---|---|
| above | lower limit over 1.5 (one-sided 95%) with both lines |
| below | upper limit under 1.5 (97.5%) with both lines |
| undecided | otherwise |

**More than a repeat.** "Needed" is only said if M is above and one of two things holds: R is below (then the two limits lie on different sides of 1.5), or K² of M less K² of R, scored on the makers both have, each maker left out of both at once, has a lower limit over 0 with both lines (one-sided 95%, over the common makers, on squared points; the lines still use all makers of M and of R). The second way needs at least 7 makers in common after broken runs and floor. A comparison stopped by section 6 is not used here either. In trials of the review with M and R moving alike, "needed" came out wrongly in 0% (all models move) to 6% (1 maker in 5 moves).

*What the test can see* (made-up models, normal movement, real numbers of models and makers; above / below in %):

| true K | M | R | G |
|---|---|---|---|
| 0 | 0 / 100 | 0 / 100 | 0 / 60 |
| 1 | 0 / 22 | 0 / 38 | 0 / 18 |
| 1.5 | 2 / 3 | | 1 / 2 |
| 2 | 26 / 0 | | 23 / 0 |
| 2.5 | 63 / 0 | | 53 / 0 |
| 3 | 92 / 0 | | 79 / 0 |

Four makers of R rest on one small model each and may fall under the floor. With the other 10 makers R gives "below" in 100% at 0, 96% at 0.5 and 27% at 1.

*When few move* (M, from the review; 24 models, 10 makers):

| movement sits in | true K 1.5 | true K 2.5 |
|---|---|---|
| all, normal | 3 / 2 | 65 / 0 |
| all, heavy tails (t, 3 df) | 4 / 10 | 30 / 1 |
| 1 maker in 5 | 7 / 10 | 31 / 8 |
| 1 maker in 10 | 5 / 36 | 23 / 34 |
| 1 model in 10 | 5 / 9 | 36 / 8 |

At the limit "above" is wrong in 2 to 7% of cases. "Below" speaks only for the makers present: with 10 makers, movers that are 1 in 10 are absent in 35% of cases.

## 6. Stop rule
At each question the two places change sides with chance one half, for all models alike, 200 draws, for each comparison on its own. If "above" comes out in more than 10 draws, or the mean of K² lies further than 0.5 from 0, that comparison has no verdict. This checks only the size of the noise. It does not show that the places differ.

## 7. What is written

| Outcome | Sentence |
|---|---|
| M above, and more than a repeat | "On MMLU the forecast for one model typically misses by more than 1.5 points when another organisation asks, runs and grades the same questions. **Condition 2 was needed here for single models.**" |
| M above, not shown to be more than a repeat | "On MMLU the forecast for one model typically misses by more than 1.5 points between the two places, but this is not shown to be more than a repeat gives. Condition 2 is not called needed." |
| M below, no broken run | "On MMLU the typical miss for one model of these makers is under 1.5 points between the two places. Condition 2 was not needed here for single models." |
| M below, with broken runs | "Apart from n broken runs (names), on MMLU the typical miss for one model of these makers is under 1.5 points between the two places. For the broken runs the change of set-up mattered." *Not needed* is not written |
| M undecided, stopped or not held | "Condition 2 is not settled for single models", whatever G gives |
| R below | "On MMLU the typical miss for one model of these makers is under 1.5 points when the same organisation repeats its run with the same program." |
| R above | "On MMLU the typical miss for one model is over 1.5 points even when the same organisation repeats its run with the same program, often in another number format or after a new commit." |
| R otherwise | "Whether a repeat by the same organisation is safe is not settled." |
| G above | "On GSM8K the forecast for one model typically misses by more than 1.5 points between the two places; both readers are strict, and one can cut replies. This was expected because of a known fault and is weak evidence." |
| G below | "On GSM8K the typical miss for one model of these makers is under 1.5 points between the two places." |
| G otherwise | "GSM8K: not settled." |

Where runs were taken out as broken, each of these sentences on M, R or G begins "Apart from n broken runs (names), …".

- **Only M can carry "needed".** If only R or G is above, condition 2 is not called needed. With three verdicts the chance of at least one false "above" is up to 15%; no correction is made because only one decides.
- If R is below only because of the exact copies in it (section 8, row 5), this is said next to the verdict.
- K is a *typical* miss. Single models can miss by more, also when the verdict is "below".
- Undecided: no tendency is written.
- Nothing says which part does it: one letter written or the likeliest letter taken, words, order of examples, stop rule, number format, place of running. If M and G differ we say so and do not explain it.
- The two places have been compared on these models before (section 9). We do not claim to be the first to show that they disagree. New, as far as we know, is only the miss of one model against a limit fixed beforehand, and the repeat beside it.
- **After this test.** If M is undecided, below, or above without being shown to be more than a repeat, condition 2 rests on no frozen test: not confirmed for averages, and for single models exploratory (undecided, or above without being shown to be more than a repeat), or not needed here (below, no broken run). Below with broken runs: only the two sentences of the table are written, and condition 2 gets no other label. There is no third benchmark after this one before the draft.

## 8. Shown beside, without a verdict
1. The raw miss (on exactly these questions it is the real error of the forecast), the common change, the correlation, the share of answers that changed.
2. The other direction; K on logits; floor 25% and 45% (GSM8K 5% and 20%); with the broken runs; maker = who released it; without each maker in turn; base and fine-tuned models.
3. Target runs of the main version of the program only.
4. M and G: without HELM runs with other settings (an extra instruction, another stop rule); M without models with over 5% of replies that are no letter, G without models with over 20% of replies without "####".
5. R and C: without exact copies; number format unchanged and changed; commit unchanged and changed; different days.
6. MMLU: four groups of subjects.
7. The miss against the textbook error and the paired error; models inside their 95% bar.
8. Pairs of models of different makers that stand the other way round, by distance.

A row with fewer than 6 makers or 100 questions is printed as "not shown".

## 9. What is known already
- Averages of both places are public for every model, and it is well known that harnesses differ on MMLU (a blog post of 2023, about older versions). So the test is blind for us only in part. The author and both reviews remember averages of some models from reading.
- **The data of M have already been put together by others.** Takayama and Shimizu ([arXiv 2611.33493](https://arxiv.org/abs/2611.33493), 24 November 2026) put MMLU of both places into one model of abilities and difficulties, with 22 models at both places. 21 of them are ours too, so neither result confirms the other. We add Command R and Command R+ and leave out Mistral-7B-v0.1 (section 4); whether the endpoint matters for their results we do not know. They compare models between the places, also by subject. A reader who reported only what was done found, in the text of the main sections and appendices A to G, no spread of single models around the common shift given as a number, no error of the link, no model's difference held against its error bar, no forecast from one place to the other and no repeats as a comparison. Figures were not seen; one of them (8b) shows shifts by model and subject.
- *Who has seen what:* the author of the rules saw a search engine's summary of the abstract, which says that the two set-ups are not equivalent, without numbers. By then the limit of 1.5, the list of models and runs, and M as the deciding comparison were set, and they have not changed since. Both reviews know this line from these rules. The reader saw the whole paper and takes no further part: no second program, no separate check. Neither review has opened it. It is read in full only after our test is opened.
- Psychias and others ([arXiv 2612.11906](https://arxiv.org/abs/2612.11906), 7 December 2026) run a few models under several set-ups and compare averages. The author saw one line of its results on GSM8K in the same search.
- Expected: M about 1 to 2, probably undecided; R below; G above.

## 10. Order
Reviews → the owner's yes → download → blind checks → second program from this text alone → trial of both with made-up verdicts → freeze (this file, both programs, the lists) and push → open once → push the verdict as it comes out → second program on the real files → separate checks → 2611.33493 read in full and compared → page.

## 11. What is frozen
The opening stops if one of these files is not the one listed here, or if this page is not pushed. After the freeze only faults may be corrected, with a dated entry in the log.

| File | sha256 |
|---|---|
| `python/two_places_store.py` | `cc7562b6f95af064c79c915f9cac76bc079130dc268c34537eba1538a8e32681` |
| `python/hellaswag_store.py` | `9e374c4d92e1d89363812f3dc5a9b549d5448a475bc6be6d3e9397bf65e6f0f4` |
| `R/two_places.R` | `37c26f538ec165edacf7f2fa24b463a630330acd5a72d05d26e19d58681c1d56` |
| `R/single_model_miss.R` | `a8763881ac6db78334e2b48c5cdf1e332c4b072a6b8e6e9545e82fae63d6c6d9` |
| `python/second_places.py` | `967ff227eb0effe90be5e73f89ce61530824c55ce87ebb714cc9fb5b7fd70381` |
| `results/places_models.csv` | `f09b38a13d38ccdc579fe4e92540792e8a188eda0dc0026b6aefaf0bf3b13bac` |
| `results/places_questions.csv` | `c1d84637ec884be4517967b48d1a3b5fab3121f038570aebe0d07f26f9d5e53f` |
| `results/places_checksums.csv` | `39351c702aa4b5cc33c1804de63a7da4dd4ee4bd466d843166af5f6deccac780` |
