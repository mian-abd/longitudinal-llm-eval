# Rules for opening the function-calling leaderboard

*Frozen on 27 December 2026, before any score was seen. Two critical reviews are passed (statistics; the field), and a second program agrees with ours (`results/second_program.csv`). The program that opens the data refuses to run on the day of the last change of this file, and if a program or a store differs from the checksums in section 2. Full design: [`design_v6.md`](design_v6.md); where the two differ, this file counts.*

## 1. What is tested

Five updates of the Berkeley Function-Calling Leaderboard, single-turn part. Each has its own verdict.

| Case | Dates | What changed | Models | Test |
|---|---|---|---|---|
| **B1** | 4 to 21 October 2024 | Questions and accepted answers; the prompt around them stayed | 37 | **T1** on the 823 entries of the rest that want a call |
| **B3** | 6 to 29 December 2024 | The same kind of change | 63 | **T1** on the 293 entries of the rest |
| **B0** | 25 July to 11 August 2024 | Sampling temperature 0.7 to 0.001 for most models, and other words in the prompt | 34 | **T2, T3** |
| **B2** | 21 October to 6 December 2024 | A paragraph of 63 words added to the prompt | 38 (20 as a control) | **T2, T3** |
| **B4** | 14 June to 26 August 2025 | The form in which the prompt describes the tools | 31 (21 as a control) | **T2** |

| | Number, in points | Holds | Fails |
|---|---|---|---|
| **T1** | error(L3) − error(L4) on the rest | Upper 95% bound below 2 | Lower 95% bound above 2 |
| **T2**, a check | Mean change of the identical questions, every model counted once | At least 2 in size, and the 90% interval excludes 0 | The 90% interval lies inside ±2 |
| **T3** | error(L3) − error(L4) on the whole old score | At least 1, and lower 95% bound above 0 | Upper 95% bound below 1 |

Anything else is *undecided*. L3: a line through the identical questions, free. L4: a line through ten rerun old models. Exact steps: section 7 of the design.

**Eligible.** Answers rerun, at least 100 identical questions, at least 30 models. T1 also needs at least 100 questions in the rest, from at least 5 effective groups of edits. T1 and T3 need at least half of the divisions to remain when any one family is taken out; so B4 has no verdict on T3, and the sentence for T3 names it as *not eligible*, with its number. The program checks this again and writes *not eligible* if a limit is missed.

**The sentence over cases.** *Holds on this leaderboard*: no eligible case fails and at least two hold. *Does not hold on this leaderboard*: at least one fails. *Not settled*: anything else. The count is always given: "in x of y eligible cases, undecided in z".

## 2. What is fixed

- Models, their group and the reason: `results/bfcl_models.csv`. Questions, labels and blocks: `results/bfcl_questions.csv`. `results/bfcl_checksums.csv` is for information; what counts are the checksums below.
- **Programs and stores.** The opening stops if one of these files has another checksum. The stores hold answers, labels, blocks, families and set-up; they are not public.

| File | MD5 |
|---|---|
| `R/open_bfcl.R` | `5782d726e7452670b0cec0dfd738e16b` |
| `R/revision_measures.R` | `58a39375866b2d57146b06713284536c` |
| `R/linking_functions.R` | `d6b5fd131d161bce786ece2f7844cb3a` |
| `data/store/bfcl_b0.rds` | `d4d3a4e418cb64126bdb05c54ebffef2` |
| `data/store/bfcl_b0_back.rds` | `9e1dd81366c5de0f19b8969d912db754` |
| `data/store/bfcl_b1.rds` | `9319ea716f5712c36c38876984566b9e` |
| `data/store/bfcl_b1_back.rds` | `4f6f06ebe2094d31d63218bcc1b72d2b` |
| `data/store/bfcl_b1x.rds` | `1f731687eec1c5908e872141cd19bda9` |
| `data/store/bfcl_b2.rds` | `be544d75064fe44a98ae8aae5c1fb82c` |
| `data/store/bfcl_b2_back.rds` | `4b2d922a58816291fe58fbebe5b4bb03` |
| `data/store/bfcl_b2_control.rds` | `37032ab6e1e50798c806a1a0682764ab` |
| `data/store/bfcl_b3.rds` | `248293b8447299222627c40982e9144f` |
| `data/store/bfcl_b4.rds` | `9074d4c612271259acad886d5bbc51d7` |
| `data/store/bfcl_b4_back.rds` | `0b77c41e2df3d7bcd4fa35b17bfb9d59` |
| `data/store/bfcl_b4_control.rds` | `b9c16d85c979d49d987e12360492a2cd` |
| `data/store/bfcl_b5.rds` | `874110ed5aeb1c6011429825e8969f77` |
| `data/store/bfcl_b6.rds` | `c69acce68a2c6755770fe78907c7165b` |

- Second program, written from the design text alone, without sight of the first: `python/second_program.py` (`6fddd0a134979131b871db0282b76832`).
- **The only rule that still depends on scores.** A model enters if, on the old version, it is right on at least 2% of the entries that want a call. The program prints the names of models that do not enter. If fewer than 30 models remain the case is described without a verdict: in B1 that takes 8 of the 37, in B0 5 of the 34, in B4 2 of the 31.
- **Left out by a rule that used verdicts.** For models that gave the same reply to an identical question at both dates, we checked whether the two verdicts agree. The program printed only the names of those that disagree in more than 1% of cases: `gemini-1.5-flash-001-FC` in B1 and `mistral-medium-2312` in B2. We do not know the cause.
- **Left out because the grading cannot be checked** (fewer than 100 equal replies): seven models in B0, one control in B4. This removes the models whose replies changed most, so it may make the movement in B0 look smaller than it was.
- **Left out because the set-up changed for a part of the entries only**: two models in B1, one in B2, three in B3, five in B0, three in B4.
- **Left out because replies are read differently at the two dates** (more than 1%): five models in B1, five in B2, four in B4.
- The tests are shown once more, without a verdict, with the models of the first two rules put back, in B0 also the five of the third, in B4 also the four of the fourth.
- **B4 has 31 models, one more than it needs.** Two were close calls, made without a score: `claude-3-5-haiku-20241022-FC` counts as changed because of its temperature, and `MiniCPM3-4B` stays with 0.99% of its replies read differently. B4 is shown once without the two.
- Question variance: mean over 20 random deals of the blocks for the deciding numbers, 5 for the others.

## 3. Shown beside the verdicts, without a verdict of their own

- **T1 cases.** Both errors(L4) and the error(L3) on the rest; all entries and only those that want a call; how far the identical questions moved. B1 also with the 310 executable entries, and both with all tools that share an entry joined in one block.
- **T2 and T3 cases.** The change for entries that want a call and for those that want none; spread between models, and the share that moves the same way. B2 and B4: the control models, and exposed minus control, in B4 once more without two DeepSeek models whose names changed their target. B4: the number of T3, marked *not eligible*.
- **No change at all** (B6, 3 November to 16 December 2025, 72 models): how far 3,622 identical questions move by themselves.
- **The hint** (B4 control, 21 models, and B5, 81 models): change of the 150 Java and JavaScript entries minus the change of identical entries with one tool and one call, when the prompt began to name the wrong language, and when it was put right. The same contrast in B3 and B6, where these entries did not change, is a placebo. We write that the hint moved them only if both intervals exclude 0 with opposite signs, and that this speaks for these 150 questions.
- **All cases.** The other links (all kept questions, four screens, 5 and 20 reruns, a plain shift), weaker models as old and stronger ones as new, M1 to M3.

## 4. What we will write

| Outcome | Sentence |
|---|---|
| T1 holds | In this revision, under one set-up, identical questions predicted the rest of the old test within 2 points of what ten reruns gave. |
| T1 fails | Identical questions were worse than ten reruns by more than 2 points, although the set-up stayed the same. The free link is not safe even then. |
| T2 holds | Identical questions moved by so many points between the two dates. Only if exposed minus control excludes 0 with the same sign: the new prompt (B2) or the new set-up (B4) moved them. |
| T2 fails | Identical questions stayed within 2 points although the set-up had changed. |
| T3 holds | After the change of set-up ten reruns were better than identical questions, by so many points. |
| T3 fails | After the change of set-up identical questions did about as well as ten reruns. This change alone was no reason to pay for reruns. |
| Undecided | This revision cannot tell, and the interval. |

- "Both halves of the claim hold" is written only if T1 **and** T3 hold on this leaderboard in the sense of section 1.
- If identical questions moved by 2 points or more in B1, B3 or B6, the T1 sentences say so: the label *same set-up* is then in doubt.
- B0 has no control. Its sentences say "between the two dates" and never name a cause; they list what changed.
- What the maintainers announced: B0, the temperature is in the release notes. B2, the notes mention a grammar correction to the prompt, not that a paragraph was added. B4, the notes speak of a refactoring of the code. A reader who compares the question files is told of none of the three.
- **What we expect.** Power is good for T1 (0.7 to 0.95 to find *holds* if it is true) and for T2 at 3 points or more. T3 needs a movement of about 5 points; at 3 points it holds in both B0 and B2 with a probability of about 0.1. So *not settled* is a likely sentence for T3, and we say so before opening.
- The cases are readings of one leaderboard, and neighbours share models and answers (31 of the 37 models of B1 are in B3, and 110 of the 293 entries in the rest of B3 were in the rest of B1). They are never averaged, never counted as separate confirmations, and say nothing about other benchmarks.

## 5. On the day

1. Not on the day this file is frozen. One run of `Rscript R/open_bfcl.R real`. Tests and verdicts are saved before anything else is computed.
2. The second program runs on the same answers. If a deciding number differs by more than 0.3 points or a verdict differs, nothing is written until the cause is found, and both numbers are logged.
3. If the program stops, only the fault is repaired, the change is logged, and the same rules are run again. Any number seen before the stop is logged.
4. If a mistake in the rules is found after opening, both results are shown, the frozen one first.
5. The results go into the table of claims in `context.md` whatever they are. They enter the README after the second program and a separate check agree.

## 6. Register: who knew what before opening

| Who | Knew | Not looked at |
|---|---|---|
| Authors of the design and the programs | Question files, code history, prompt lengths, which replies are equal, how many replies two readers clean differently, which models give another verdict on equal replies (names only) | Any score, any verdict by model or question, the public leaderboard |
| Reviewer for the field | The same, and the form of replies. May have met totals of this leaderboard in general knowledge; knows of no comparison of old and new scores. From the code alone one can guess a direction for some Gemini and GPT-4o rows; those rows are left out | Scores, verdicts, the public leaderboard |
| Reviewer for statistics | Some public totals of this leaderboard, from general knowledge; prompt lengths, code history, lists of families and blocks. Loaded the stores to test the program, with the answers overwritten by random ones before any computation | How identical questions moved; any answer |
| The second program, when it was written | The design text, with our results on opened sets in it, and random answers in the shape of these sets | Everything else |

Every model row here was public before this study. Someone who follows the leaderboard may know its totals; nobody has published, as far as we found, how the identical questions moved.
