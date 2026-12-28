# Rules for our own runs: BIRD and AGIEval

*Frozen on 27 December 2026, before the function-calling leaderboard is opened and before a single answer is bought. Both reviews signed it. Where this file and [`design_v6.md`](design_v6.md) differ, this file counts; the design is meant as it stands in the commit that freezes this file. The leaderboard has its own rules: [`rules_v6_frozen.md`](rules_v6_frozen.md).*

## 1. What is tested

Every model answers both versions of a benchmark under two prompts. So the change of questions and the change of prompt can be told apart, which no leaderboard allows.

| | Old version | New version | Old prompt | New prompt |
|---|---|---|---|---|
| **BIRD** (questions to SQL), development set | 1,531 questions of the file of 27 June 2024 | the same after the corrections of 6 November 2025: 956 identical, 410 with another text, 165 with only another key | the maintainers' first one | the one the maintainers say they adapted from the Arctic project, rebuilt by us |
| **AGIEval**, three Gaokao sciences | 582 questions of version 1.0 with one right answer | version 1.1: 320 identical, 215 with another text, 9 with only another key; 38 were removed | the maintainers' | that of another harness (OpenCompass) |

*Identical* means the same text up to spaces (3 questions of BIRD and 25 of AGIEval differ by one space) and the same key. For 39 identical questions of BIRD the correct query differs in spaces or a final semicolon. Of the 165 changed keys, 82 return the same rows as before. Among the questions with another text, 169 of BIRD also have a correct query with other rows, and 5 of AGIEval another key.

*Left out.* BIRD: 3 of 1,534 questions, whose correct query runs longer than 30 seconds (518, 701, 1131). AGIEval: 35 physics questions with several right answers, the 64 questions that version 1.1 added, and every other part of the benchmark, the law exam among them.

| | Number, in points | Holds | Fails |
|---|---|---|---|
| **T1**, one prompt, two versions | error(L3) − error(L4) on the old questions without an identical new one; the mean of both prompts decides | Upper 95% bound below 2 | Lower 95% bound above 2 |
| **T2**, a check: old version and old prompt against new version and new prompt | Mean change of the identical questions, every model counted once | At least 2 in size, and the 90% interval excludes 0 | The 90% interval lies inside ±2 |
| **T3**, the same two arms | error(L3) − error(L4) on the whole old score | At least 1, and lower 95% bound above 0 | Upper 95% bound below 1 |

Anything else is *undecided*. L3: a line through the identical questions, free. L4: a line through ten rerun old models. Exact steps: section 7 of the design, steps 1 to 9.

**These runs change the prompt and nothing else.** Every sentence about them says *prompt*, not *set-up*.

## 2. What is bought, and when that is decided

The leaderboard is free and is opened first. Whether we then buy may depend on it. That does not touch the tests: the answers do not exist yet, they come from other questions, and everything else in this file is fixed before. The paper says in any case that the leaderboard came first, what was bought after it, and what was not.

| On the leaderboard | We ask the owner for |
|---|---|
| The identical questions moved by less than 2 points in both B0 and B2 | Nothing |
| They moved by 2 points or more in at least one of them | **BIRD and AGIEval together**: about 52 dollars (45 to 60), limit 65. If that is too much, BIRD alone: about 39 dollars (32 to 46), limit 50 |

- *Moved* is the size of the number of T2, up or down, in the deciding analysis of B0 and of B2, whatever its verdict and without subtracting the control. If one of the two has fewer than 30 models or no verdict, its number still counts; if one has no number, the other decides; if neither has one, we ask for nothing. B4 plays no part, because it can say nothing about T3. Nor does any other result, T1 least of all: a second benchmark bought only after T1 had held would look like picking.
- **The first row is a decision about money, not a finding.** A small movement there makes it less likely that a changed prompt moves BIRD far enough for T3 to be settled, and no more than that: the prompts of BIRD differ in another way, and T1 needs no movement at all. We then write: "We did not test this further in runs of our own."
- **One decision.** Which benchmarks are bought is settled and committed before the first answer (`python/own_full.py buy`). BIRD is never graded first and AGIEval bought afterwards.
- More money for the same purchase may be asked for only until the buying is closed (`close`, also committed). No sample is drawn and no reply graded before that, and nothing is bought after it. A bought benchmark that could never be asked, because the money or the models ran out, is named at the closing with the reason and gets no verdict. The programs enforce this.
- The owner decides and may say no, or may buy against the table. The paper then says so. The reason for the choice is committed with it.

## 3. Who is asked

- **27 models from 17 makers** (`results/own_models.csv` and `results/own_price.csv`): of the 40 models of the pilot those whose full run costs at most 5 dollars. The rule looks at the price of the whole run, so at the price of a token and at the length of the replies. So nothing is claimed about dearer models, nor about the makers of Kimi, Step and Grok. 18 of the 27 reason before they answer.
- **Prices on the day of buying** (`python/own_full.py prices`, result in `results/own_day.csv`). A model leaves if its run would now cost more than 5 dollars, taken as the pilot's estimate times the larger of the two price ratios, or if its provider is still gone a day later. Nobody enters.
- **At least 24 models from 15 makers.** Below that there is no run, and no verdict. The leaderboard's rules ask for 30. This number is lower because of the price; it was set before any score was seen. In simulations on opened answers the error bounds held with 20 to 35 models, and *ten reruns* need about 24.
- A model enters a benchmark if it is right on at least 2 points more than chance (0 for BIRD, 25% for AGIEval) of the old version with the old prompt. This holds for all three tests. A collapse with the new prompt leaves no model out.
- The same provider and precision for all replies of a model, temperature 0, one try, up to 16,384 tokens or the most the provider allows (four models: 4,000 to 8,192), the same for both prompts.

## 4. Replies

- **Cut-off replies are wrong.** That decides. T2 and T3 must give the same verdict without the questions that were cut off in either arm, each for the model concerned; if not, the verdict is *undecided*. If more than 5% of all pairs of identical questions are lost that way, T2 and T3 get no verdict on this benchmark.
- **Empty replies.** A reply without text that ended normally is an answer and is wrong. A request that the provider refuses for good counts as a missing reply.
- **Missing replies.** If one reply of a question is missing in any cell, the question leaves that model in all cells. The first parts count, as many as at least 24 models from 15 makers have answered to 95%, all these parts taken together. Then a model with more than 5% of their replies missing leaves. Both shares are counted in replies, not in questions.
- **Identical texts are asked once with each prompt**, and the reply stands in both versions. If only the key changed, the same reply is graded with both keys.
- **One reader of ours for both prompts** decides (`python/own_prompts.py`). The official readers are shown beside it. If they lead to another verdict, the same sentence says so.
- **Blind second reading before any score by prompt is computed**: a random sample of the replies, read without model, prompt, key or our own reading. Our reader passes with at most 1% wrong with each prompt and a difference between the prompts within ±1 point (90% interval). Otherwise it is repaired and tested on other replies; after three failed rounds there is no verdict. Only failed rounds count towards the three. If a repair for one benchmark changes a reading of the other, that one is read again. A repair changes section 10 and follows section 8. If no repair is found, or too few replies are left to read, the benchmark is given up without a verdict (`drop`, with the reason, before anything is graded), and the other one goes on. Details: section 6d of the design; the program enforces them.

## 5. Computation

- Program: `R/own_tests.R`, frozen with this file (section 10). Without missing and cut-off replies, with 200 divisions and the same deals, it gives the same numbers as the program of the leaderboard. A second program, `python/second_own.py`, is written from this file and the design alone.
- **Standard errors.** Families: each left out once. Questions: BIRD's 11 databases, each left out once; AGIEval, 20 groups of questions, each left out once, averaged over 100 deals of the questions into groups. AGIEval holds some questions more than once: 66 of the 582 stand in 32 sets whose old or new texts are the same up to spaces and punctuation. Such a set always goes into one group. Nine questions of the rest have a copy among the identical ones; they stay, and can flatter identical questions in T1 only a little (3% of the rest; 6% with those whose copy is only nearly the same). For T1 both prompts go through the same steps, and the mean is taken inside each step. error(L4) of T1 is the smaller of its two forms in each prompt and step; the form that reads only new questions counts where at least 90 of them remain.
- **Random draws.** 2,000 divisions of the makers instead of the 200 of the design, because with 200 the numbers for T3 moved by up to 0.19 points, and in the second program by up to 0.48, when only the draws were changed. With 2,000 they move by 0.06 at most, and by up to 0.1 in the second program. What is shown beside uses 20 deals. After the tests the verdicts are computed again with ten other draws and 20 deals (`Rscript R/own_tests.R seeds`). They never replace a verdict; if one of them differs, the sentence says that the verdict hangs on the draws.
- No rule for kinds of question applies here; the three sciences of AGIEval are taken together.
- **Degrees of freedom.** BIRD: the smaller of the effective numbers of families and of databases, minus 1; databases counted among the identical questions for T2 and T3, among the rest for T1. AGIEval: effective families minus 1.
- **Eligible:** at least 100 identical questions; for T1 at least 100 in the rest, 90 when any one group or database is left out, from at least 5 effective groups; for T1 and T3 at least half of the divisions left without any one family.
- Verdicts are saved before anything else is computed.

## 6. What we will write

One sentence for each test and benchmark. Each one names its scope: *models whose full run costs at most 5 dollars*. *Error* of a link is the typical error for the average score of a group of new models, over many divisions into old and new models by maker. It says nothing about a single model.

| Outcome | Sentence |
|---|---|
| T1 holds | With one prompt, the error of identical questions was less than 2 points larger than that of ten reruns, on the rest of the old test. |
| T1 fails | The error of identical questions was more than 2 points larger than that of ten reruns, although the prompt stayed the same. |
| T2 holds | The change of prompt alone moved the identical questions by so many points, on average over the models. |
| T2 fails | On average over the models, identical questions moved by less than 2 points although the prompt had changed. Single models may have moved further, in both directions; the spread is given. |
| T3 holds | After the change of prompt the error of ten reruns was smaller than that of identical questions, by so many points. |
| T3 fails | After the change of prompt the error of identical questions was less than 1 point larger than that of ten reruns. |
| Undecided, or no verdict | This benchmark cannot tell, with the interval, or the reason. |

- T1 *holds in our own runs* only if both benchmarks were bought and it holds on both; it *does not hold* if it fails on one; otherwise it is *not settled*. With one benchmark the sentence names that benchmark and no more.
- BIRD is a *change of prompt stated on the maintainers' card*, though not in its list of what is new; we rebuilt the new prompt from the project they name. AGIEval is a *prompt of another harness*. The two are never averaged or counted together for T2 and T3.
- The leaderboard's rules use shorter sentences for T1 and T3. They stay as they are frozen; the meaning of *error* above is written beside them wherever they are used.
- Leaderboard and own runs stand side by side. One does not repair the other: if they differ, both are written.
- A benchmark that was bought and gets no verdict on T1 (too few models, never asked, given up, or a reader that failed) counts as *not settled*, never as absent.
- **What we expect**, as the probability of *holds*, from real answers of 140 chat models (142 without two that collapsed with the new prompt) and 134 open models of the opened sets. A collapsed model among ours would make it much harder for T3 to hold.

| 27 models | T1, corrections change nothing in what is measured | T1, likely case | T2 at 3 points | T3 at 3 points | T3 at 5 points |
|---|---|---|---|---|---|
| BIRD | .93 / .85 | .99 / .97 | .89 / .89 | .69 / .75 | .99 / 1 |
| AGIEval | .52 / .47 | .91 / .84 | .72 / .87 | .20 / .26 | .66 / .68 |
| T1 on both | .48 / .40 | .90 / .81 | | | |

At 2 points no design we could pay for settles T3 (0.2 to 0.5 on BIRD). *Likely case*: three in ten changed questions behave like another question. That is cautious: 252 of the 575 changed questions of BIRD have a correct query with other rows. The figures leave out the rules for cut-off replies. We expect to lose 3.0% of the identical pairs of BIRD to the token limit and 3.7% of AGIEval; the chance to exceed 5%, and so to get no verdict on T2 and T3, is about 7% and 16%. With it the figures at 3 points become about .83 / .83 (T2) and .64 / .70 (T3) for BIRD, .60 / .73 and .17 / .22 for AGIEval, and the rule that both readings must agree lowers them a little more. T1 is not touched.

## 7. Shown beside, without a verdict

Each prompt alone for T1; the official readers; cut-off replies left out, or counted as right; without the model of Liquid; without *collapsed* models, that is, models that are right on the identical questions less than half as often with one prompt as with the other (one such model alone can move T2 by nearly 2 points); the movement of the models that reason first and of those that do not; the range of scores of the models; the errors of both links; the spread between models and the share that moves the same way; how often the mark changes when nothing changes (200 questions asked twice, ten models).

## 8. Order

1. This file is frozen, with the checksums of all programs that ask, read, grade and test. The second program is finished, compared on made-up answers and committed with its checksum before any reply is graded.
2. The leaderboard is opened, on a later day.
3. The owner decides on the purchase and its amount: `buy`, commit.
4. Prices of the day, commit.
5. BIRD, then AGIEval if bought. Then `close`, commit.
6. The blind second reading of both benchmarks, before the reader is repaired for either: both share one reader.
7. The replies of all bought benchmarks are graded and tested together, once.
8. The second program (`python/second_own.py`) on the same graded replies. If a deciding number differs by more than 0.3 points or a verdict differs, nothing is written until the cause is found. If the only cause is the random draws, the first program counts and both intervals are shown. This is proved by giving the second program the draws of the first (`Rscript R/own_tests.R draws`): the estimates and both ends of the intervals of T1, T2 and T3, with all replies and without the pairs that were cut off, must then agree within 0.01 points, and every verdict must be the same.

- **After the freeze only a fault may be corrected**, never a limit, a rule for models or a test. Each correction is a commit of its own with the date, the reason and what was known by then; both reviews sign it, and the log and the paper list it. Grading is not possible on that day.
- **If a program stops**, only the fault is repaired, the change is logged and the same rules are run again. Every number seen before the stop is kept and logged.
- **If a mistake in these rules is found after grading**, both results are shown, the frozen one first.

## 9. Who knew what before the freeze

| Who | Knew | Not looked at |
|---|---|---|
| Authors of the design and the programs | From the pilot: lengths, prices, cut-off replies by prompt, and the share right for both prompts together (BIRD 47%, AGIEval 80% and 67% on two sets of questions), errors of the readers by prompt | Any share right by prompt or by model; any score on the leaderboard |
| Reviewer for the field | The same, cut-off replies also by model, and in the first round some replies of the pilot with model and prompt, without keys. While checking a date on BIRD's card, three rows of its table of scores on the new version (one of them a model of ours), which say nothing about the old version | The same |
| Reviewer for statistics | The same as the authors | The same |
| Author of the second program | This file, sections 4 to 7 of the design with our results on opened sets in it, and made-up answers | Everything else |
| Everybody, when the answers are bought | The result of the leaderboard | |

The totals of 16 models on the new BIRD are public on its card.

## 10. Checksums

SHA-256. The run does not start and no reply is graded if one of these files, or one of the 5,476 prompts, differs; no test is computed if one of the files does. The last three files are the program of the tests.

| SHA-256 | File |
|---|---|
| `e67c1de1590b56d259753652175a15e21184dbe16f84e974ce6bd33de79b5ace` | `python/own_prompts.py` |
| `91e794fc97c1a6e8c1c1c0b09dd49ddf6935ce007c078b68b56f65c68943b8a9` | `python/own_run.py` |
| `3995fdfda9647475201352300b66bb48b2e8f1faccdb2345c77f0bf34cd3141b` | `python/own_full.py` |
| `3197425b0a936bf859acf05babe2d340f9dbc7a342773b8031e07e5f6756b60a` | `results/own_models.csv` |
| `d3d15245a5ff1e68e02ae57f9c220b0a8b065d17837b3ecb9dbbdd5a0410dc78` | `results/own_limits.csv` |
| `83bcb86c250f1c2a52e12b07c749099f67d0cc169c707e2174e5005fa3742dc4` | `results/own_price.csv` |
| `3a1496d4e9330e938a586793d74fc65313a69598a642442509befa46f48e8356` | `data/derived/own/bird_record.csv` |
| `3c4e5c19bfe4a64476eef17e37c7ae893b8222eb8c78e0e5a2e955f9753ce36b` | `data/derived/own/agieval_record.csv` |
| `898468d7ee9abf2cc69bfc3a6e219255a7c443e2b32189e04bcc9ae788ffd3e0` | `R/own_tests.R` |
| `292cc707df8773057c5255d0fbf8789ab548a8d7f37543102f5b62f6f7428937` | `R/revision_measures.R` |
| `7ee9f2e8da8614309b736a13cab1c422564d5cf2e4fae4b787e59747452b421d` | `R/linking_functions.R` |
| `cb27fc48245f230b99c50508739155f7242612026e23e2c3206ba5df28d99de1` | `prompts` |

The second program, `python/second_own.py`, is no part of the lock. On the day of the freeze it had the checksum da5fc4dc9b0a47ee7ab95a49dbc257300aa732e4b8b89ce7e6ca9a4a356b0f9f. If it changes before the replies are graded, the log says why.
