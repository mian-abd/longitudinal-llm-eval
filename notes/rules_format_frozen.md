# Rules for the test on reading replies

*Frozen on 28 December 2026. After the freeze only faults may be corrected, with a dated commit, both reviews and a log entry. The data may be opened on the day after the last commit of this file at the earliest.*

*Corrected on 29 December 2026, before any score was seen: the reader failed its blind check and was repaired once (section 5). Changed are the description of the readers (3), the record of the check (5), two more sentences and the expectation (6), one more thing shown beside (7), the numbers from development (8) and the checksums (9). Question, data, measure, tests, order and limits are as they were. The old text is in the history of this file.*

## 1. Question

When a benchmark changes its prompt, single models can move by many points while the average stays. For the function-calling leaderboard: **how much of the movement of single models between prompts is left when every call that the models wrote is read, and values whose type the reply does not name get the type in the tool's description?**

*Why it follows.* The test of 28 December (`results_v6.md`) did not confirm that identical questions or reruns carry scores across a changed set-up. In the one case looked at closely (B2) part of the movement was the grader. What goes away on reading again can be had for free from stored replies, before versions are compared. What stays is different behaviour, or replies that our reader cannot read either, or right values that the grader rejects; for that part only reruns are known to help. *What would have kept the old question:* T3 passing on the leaderboard.

*This is a wider hypothesis than the one B2 gave.* B2 suggested replies that cannot be read **at all**. That narrower number is shown beside each result.

## 2. Data

The public store of the Berkeley Function-Calling Leaderboard, part `format_sensitivity`: the same 200 questions under 26 prompts, one dated run each. The prompts ask for the reply in one of four forms: Python (8 prompts), JSON (6), XML with attributes (6), short XML (6). Within a form they differ in whether the call must stand in a tag and in how the tools are described; two of the Python prompts are in Markdown and in other wording. Every question wants at least one call.

| Run | Models that enter | Use |
|---|---|---|
| 26 August 2025 | 9 | Development only: the models with working replies that are in no later run |
| **3 November 2025** | **40**, 11 families (6.6 effective) | **The test** |
| 16 December 2025 | 37 | New answers, shown without a verdict: 25 of the models are the same, four more under another name |

`results/fmt_models.csv` lists every model with its family and the reason if it stays out. A model stays out if more than 10 of its 200 replies are missing (empty, or a server error) under any one prompt, or if the maintainers published no verdicts for it. This was decided from counts of missing replies alone.

*What is new here and what is not.* The test is new in its models' answers only. It uses the 200 questions and 26 prompts of the development set, so **it says nothing about other questions, prompts or benchmarks**. That is a hold-out by model, against our own rule (plan v5, section 8: by benchmark). It is allowed here as a cheap first test, a pass does not count as a proven repair, and a new benchmark must follow. Also known: 31 of the 40 models answered in August (we printed only the agreement of our grader with theirs, never a score); 10 of the 40 have a sibling in development; all 200 questions belong to the opened case B6 under the usual prompt; and the maintainers wrote about averages by form, which we have not read. One reviewer had read that text.

## 3. Readings (`python/fmt_read.py`)

Each reply is read four times. The maintainers' rules for right and wrong are the same after every reading.

- **Official.** Our copy of the maintainers' reader. It gave their verdict on 244,400 of 244,400 replies to these prompts in August and on 103,444 of 103,444 ordinary replies of November.
- **Reader A: every call as written.** Any wrapper and any of the four forms, whatever was asked for: code blocks, missing tag, text around the call, several blocks, tool name as tag, missing closing brackets, stray, mixed or missing quotation marks, several values in one tag, `true` in a Python call, values without a name in the order of the description. The usual words for a type count (`int`, `str`, `list[float]`). In XML a value has the type that the reply writes beside it, and is text if it writes none. In Python and JSON a number in quotation marks stays text.
- **Reader B: A, plus the described type.** In XML a value *without* a written type gets the type in the tool's description. A written type that we know is never overridden; a word that is no type we know (`any`, `optional[int]`) counts as none.
- **Unread only.** The verdict of A where the official reader finds no call (it stops, or its list of calls is empty); the official verdict elsewhere.

*For A and B.* The same call written twice counts once. A call shown in running text counts as a call. A call to a tool that is not offered counts when it stands beside one that is and its values have names, so the reply is wrong; without named values it can be overlooked (in development 23 of 46,794 replies name such a tool, one of them beside an offered one, and none is right by B). The separate check counts the replies that B turns right although the official reader finds such a name. Thinking is no reply, also when it never ends. If a reader finds no call to an offered tool, the official verdict stays. A missing reply is wrong in every reading. Reading can also turn right into wrong, for example when the official reader saw only the first of two calls.

*Added by the repair, for A and B.* If the first look gives no whole calls, a second look searches for the name of an offered tool and then its parameters by name, with only brackets, marks and a few usual words between. It counts only if every call is whole (all required parameters, none unknown) and there are no fewer calls than before; it may also add calls. It is given up if data is left over. In damaged XML a call to a tool that is not offered can still be overlooked, and so can a type written in a tag that holds several values. *Conventions:* whole numbers in a list written in brackets stay whole numbers, also where the description says floats; an item with a tag of its own gets the described type (in B). `null` with a written type of text is text. `params=` in Python is a parameter that the tool does not have. The same parameter twice in one call: the last value counts; but where the tags are the names of the parameters themselves, parameters that start again make the next call, and for a list single values in tags of the same name are its items. The second look can take a description of a tool for a call. That cannot help a model here, because every question has a right call; on questions that want no call it would.

*A judgement we make openly.* The prompts for XML tell the model to write a type and list the allowed words. A only recovers what the reply holds. B adds something that the reply does not hold and that the grader scores, while the same slip in Python or JSON (a number as text) stays wrong. So every sentence about B names this, and says what is left without it.

## 4. Measure

*Movement of one model, relative to the others in the table.* Take a set P of C prompts and M models. x(m,c,i) is 100 if model m is right on question i under prompt c, else 0. For each question by itself take off the model's mean over P and the prompt's mean over models, and add the mean over both; call the rest r(m,c,i). Questions with the same set of tool names form a group g (167 groups, n_g questions, N = Σ n_g = 200). T_g(m,c) is the sum of r over the questions of g, and T(m,c) the sum over all. Then

v(m) = Σ_c ( T(m,c)² − Σ_g T_g(m,c)² ) / ( N² − Σ_g n_g² ) × M / ( (M−1)(C−1) )

in squared points. The mean of v(m) over models is the variance component model × prompt without the noise of the questions. One v(m) by itself is not free of the other models' movement.

- *All prompts:* P = all 26.
- *Within one form:* v(m) for each of the four forms by itself, then their mean with weights C − 1 (7, 5, 5, 5), negative values kept.
- s(m) = √v(m), and 0 if v(m) is negative (after the mean over forms). **S = mean of s(m) over models**, in points: the typical movement of one model.

*Why not the variance itself:* in B2 one model of 38 carries 37% of it, but 14% of S. *What S is not:* it is not 0 when nothing moves, because roots are cut at 0. With every model's verdicts dealt anew over the prompts of a form it is 0.3 (B) to 0.4 points (official) in development; this number is shown beside.

*The control, "credit at random".* Any reader that gives more credit shrinks movement, because there is less room below 100. So we ask what S would be if the official verdicts of each model were changed as often as the reader changes them, but anywhere. u is the share of the model's wrong answers that the reader turns right, d the share of its right answers that it turns wrong (0 if there are none), counted within the set of prompts (for "within one form" in each form). Every x becomes its expected value 100u + (1 − u − d) x, and S is computed from the start. This is S(control).

## 5. Before any score: the blind check of the reader

600 replies of November whose verdict reader B changes, spread evenly over the cells model × form, 300 that are wrong by both readings and 100 that are right by both (`python/fmt_sample.py`). Blind readers get the tools and the raw reply (`notes/reading_instructions.md`), write down the calls, and the program grades them. Where their verdict differs from B's, a second blind reader reads the reply again, mixed with others. An *error* is a reply where both blind readers agree against B.

**The reader passes** with at most 6 errors among the 600 (upper 95% limit about 2%), no cell with two, and at most 9 among the 300, no model with three. All errors are listed. If it does not pass, it may be repaired once from these replies, still without any score: both reviews sign the change, the rules are committed again (which moves the opening day), and a new sample is drawn. After a second failure the test is not held.

This shows that the program follows our rules for reading. It does not show that the rules are fair, because the blind readers follow the same rules. Reader A differs from B only in the rule for missing types and is not checked by itself. The check prints no scores.

*What happened (29 December 2026).* Round 1 did not pass: 0 errors of 600, **18 of 300** (limit 9; two models with three or more), 0 of 100 (`results/fmt_reader_check_round1.json`). 16 were right calls in a damaged layout that the reader missed; in two the layout was sound and the type of a value was at issue. The reader was then repaired, once. **This repair is wider than the words "from these replies" above:** besides the 18 errors it used open replies, 46,800 of the nine development models and 185,209 of B2. Of November nothing beyond the 1,000 replies of round 1 was read, of December nothing, and no score of either day was computed. Several versions were tried on the open replies, and the movement in the development data was computed while this was done. When it fell in B2, this was the reason to have replies of B2 read blind; 14 of the 90 verdicts turned right there were too generous, and the reader was made stricter. No version was chosen or dropped for its effect on the movement. The instructions for the blind readers were made clearer as well. Two of the 18 errors were not repaired: the instructions now say that the reader was right (whole numbers in a list described as floats; `null` with a written type of text). Without these two, round 1 would have had 16 errors and failed too.

On two samples of open replies whose blind readings the repair had not used, verdicts of the old reader differed from the blind readers' in 25 of 166 (development) and 63 of 152 (B2), those of the new one in 2 and 7. The replies themselves were not new to the program: earlier versions had been run over them, and the last correction, asked for by a review, came after both samples had been read. These samples hold many replies that the repair changes, so they say what it mends and not how often the reader errs.

Round 2 is drawn from replies not used in round 1, with the same limits. If it does not pass, the test is not held and there is no further repair. Its record also says how many of its replies get another verdict from the reader before the repair, and how many errors are among them (`python/fmt_before.py check nov 2`).

Then `fmt_store.py` compares our official verdict with the published one. A model with less than 99.9% agreement leaves the test and is listed. If more than two leave, the test is not held.

## 6. Tests

For a reader X and a set of prompts, two conditions:

1. *Halved:* D = ½ S(official) − S(X) > 0
2. *Better than credit at random:* E = S(control) − S(X) > 0

In this order: **not eligible** if the lower end for S(official) is not above 1 point; **pass** if the lower ends for D and E are both above 0; **fail** if the upper end for D is below 0; otherwise **undecided**.

| Order | Prompts | Reader | |
|---|---|---|---|
| F1 | all 26 | B | Prompts that also ask for other forms |
| **F2** | within one form | B | Judged only if F1 passes. **Nearest to a real update**, which rarely changes the form it asks for |
| F3 | within one form | A | Judged only if F1 and F2 pass |

*Interval, 90%:* estimate ± t × √variance, for S(official), D and E each directly. Leave out one family of models at a time, and one group of questions at a time, and compute everything again from what is left: all means, M, N, n_g, u, d and the mean over models. Variance = (K−1)/K × Σ (value − mean of the K values)² over the K families, plus the same over the 167 groups with K = 167. t is the .95 quantile with M² / Σ (family size)² − 1 degrees of freedom, not rounded and not recomputed. With the limit at the true value the pass comes wrongly in 2 to 7% (F1), 1 to 3% (F2) and 1 to 5% (F3) of draws from real answers, where 5% is meant.

*What may be written.* x, y, z and w stand for S(official), S(B), S(A) and S(control) for B.

| Result | Sentence. M is the number of models in the test |
|---|---|
| F1 passes | "For M models on these 200 questions, reading all stored replies in the same tolerant way, and filling in types that replies left out from the tools' descriptions, lowers the typical movement of a model between prompts that also ask for different forms from x to y points (z without filling in types). Giving the same amount of credit at random would leave w points." |
| F2 passes | The same with "between prompts that ask for the same form" |
| F3 passes | Added to the sentence of F2: "Without filling in types it goes from x to z points, which is also less than half." |
| F1 passes, F2 does not | Added: "For prompts that ask for the same form this is not shown." |
| F1 or F2 passes, F3 has not passed or is not judged | Added, always: "It is not shown to halve without filling in types, although the prompts for XML ask for them." With F3 passed this is added to the sentence of F1 only, since reader A is not tested on all prompts |
| A pass, but the estimate of D or E is not above 0 among the models that can write every form (section 7), for the same prompts and reader | Added: "Among the k models that can write every form this is not shown: there the movement goes from x' to y' points." If that set is too small to compute: "For models that can write every form this could not be computed." |
| Fail | "For M models on these 200 questions, reading the replies again and filling in types removes less than half of the movement between prompts that [also ask for different forms / ask for the same form]: from x to y points." For F3 without "and filling in types", and with z instead of y |
| Undecided | "Undecided", with the prompts and the numbers. No tendency |
| Not eligible | "The official movement was too small to judge", with the prompts and the numbers |
| Not judged | "Not judged". The numbers stand in the table only; no sentence is built on them |
| Not held | The reason, and nothing about scores |
| Any verdict, in the results page, the README and a paper, in the same paragraph | "The program that reads the replies failed its first blind check (18 errors among 300 replies, 9 allowed) and was repaired once; in the second check it made k errors among 300 and j among 600." |
| The verdict would be another one with the reader before the repair | Added: "With the reader as it was before the repair the verdict would have been [pass / fail / undecided / not eligible / not judged]." |

Added sentences stand directly behind the first one wherever it appears, also in a title, an abstract or the first lines of the README. If there is no room for them, the result is not mentioned there.

A pass replaces both published scores by reread ones; it does not link the published scores. We never write that the models' behaviour does or does not change without naming what the reader forgives.

*Our expectation, for the record. Written on 28 December with the reader before the repair:* Drawn from real development answers, F1 passes in 45% (general models), 61% (a mixture) and 94% (all nine) of draws. F2 then passes in 15%, 35% and 73%, and in 8% of draws from B2, where F1 cannot be computed. For prompts of the same form the likeliest result is therefore no pass: undecided, not eligible or not judged. F3 passes in 0%, 19% and 48%; we expect it not to pass. *With the repaired reader:* F1 47%, 63% and 95%; F2 then 16%, 36% and 75%, and 9% from B2; F3 0%, 20% and 50%. The expectation stays the same.

## 7. Shown beside, without a verdict

- *The models that can write every form:* those of whose replies the official reader finds no call in at most a quarter, in each of the four forms (missing replies count as read). The three tests computed for them alone, as a table of their own, with their own number of models, families and degrees of freedom; who belongs to the set is not decided again when something is left out. If no model is outside the set, this table and its added sentence fall away; with fewer than three models or three families in it, it cannot be computed. Movement is relative, so a few models that cannot write a form also raise the movement of all others.
- The three tests with the reader before the repair (`ca278822…`, `python/fmt_read_before.py`), in numbers, computed after the verdicts are saved (`python/fmt_before.py store nov`, `Rscript R/fmt_before.R nov`).
- Unread only; reader A on all prompts; each form by itself; the three forms without short XML, where the rule for missing types matters most.
- December. It is never called a confirmation or a second test: 25 of its models are the same, and so are the questions and prompts.
- The variance and the share of the largest model; S when nothing moves; the movement of every model, with the 9 that did not answer in August marked in `results/fmt_models.csv`; averages by prompt.
- The error of a link: a model's score under one prompt predicted from its score under another of the same form, by a line fitted on the other families and by taking the same score, for each reading. Beside it the spread between models, because a reader that brings models closer together also makes this error smaller.

## 8. What the development data gave

| Movement of a typical model, points | Models | Official | Reader A | Reader B | Control for B |
|---|---|---|---|---|---|
| All 26 prompts, August | 9 | 17.4 | 6.5 (6.6) | 2.0 (2.5) | 5.8 (6.0) |
| Within one form, August | 9 | 12.0 | 3.0 (3.0) | 1.0 (1.2) | 5.2 (5.2) |
| All 26, models that can write every form, by themselves | 5 | 6.9 | 6.8 (6.9) | 1.3 (1.3) | 4.2 (4.2) |
| Within one form, the same five | 5 | 3.2 | 2.1 (2.1) | 0.6 (0.7) | 1.9 (1.9) |
| B2, a real update (identical call questions) | 38 | 3.5 | 0.9 (1.2) | 0.9 (1.2) | 2.0 (2.1) |
| B2, models whose set-up did not change | 20 | 0.3 | 0.1 (0.1) | 0.1 (0.1) | 0.3 (0.3) |

In brackets: the reader before the repair. **The repair moves every one of these numbers towards our prediction or leaves it.** For the nine models taken by themselves F1 would go from undecided to pass, and F2 and F3, not judged before, would then pass too. Any reader that misses fewer calls does this.

Reading only what was not read at all: 12.0 to 3.1 points (3.2) for the nine within one form, but 3.2 to 2.6 for the five. For the five, short XML alone goes from 4.2 (official) to 4.0 (A) to 0.1 (B): there the whole fall is the rule for missing types.

*Rehearsal of the blind check* on 1,000 development replies with the reader before the repair: 1 error among 600, 2 among 300, none among 100. It gave 2 of 300 where November gave 18.

The numbers in brackets made the prediction. The others were computed after the repair, which used these replies. Neither is evidence for it.

## 9. Programs and order of work

1. On a later day: `python/fmt_sample.py draw nov 2`, blind reading, `check`, second reading, `close`; then `python/fmt_before.py check nov 2`.
2. `python/fmt_store.py real`, then `Rscript R/fmt_test.R real`, once. The verdicts are saved before anything else is shown.
3. The second program (`python/second_format.py`), written from this text without sight of the first, on the same store. The verdicts count when both agree to 0.01 points (`python/compare_format.py`). For December only the numbers are compared, and no verdict of the second program is read or kept. Then the tests with the reader before the repair (section 7).
4. A separate check of the text against the tables before anything enters the README.

The programs stop if this file was committed today, has changes, if a file below differs, or if another version of the reader passed the blind check.

| File | SHA-256 |
|---|---|
| `python/fmt_read.py` | `ff35f4f9db45ace7b0bf7ff6dcd7d3485a90fcdf6bd5d16966b42df39c7c658b` |
| `python/fmt_check.py` | `2107baeb6f852ac1850581b55a2d4cc298d1a9deff950f82ff4cdba847345559` |
| `python/fmt_sample.py` | `bde170533201d4a9194edb03cf56f13e8fe8035df55146445cc3751058d772de` |
| `python/fmt_store.py` | `e63199df7f2263170001067af33a8435125e549f7895dd0eef6f49e61af52555` |
| `R/fmt_test.R` | `a3880d75275f5a60d3f3c8d9b728ac05132236bdf603ba8d27d6a9c393520349` |
| `python/second_format.py` | `c87e3179c4b4014bc81b09f10c33e8d5dd61cb8d2f0b2a6b4d701fad56305f8f` |
| `python/compare_format.py` | `dad0eba25034ef637e4f94d86e032eb9f330265df4b59bd88700c2d27d7165bf` |
| `notes/reading_instructions.md` | `f3fff1c3f135221c059087f59be282f5c7cc8ea26e0ce94337df0ebf02f2bf20` |
| `results/fmt_models.csv` | `8f79187f0fa1d69611b23ace52ecfe65ccabc5cf736517b3e7c15958a14757c1` |
| `python/fmt_before.py` | `a6be387dcb90c7bf53c4854c77886d765abbb53d54326b831e6b134ffeb1681b` |
| `python/fmt_read_before.py` | `ca278822a4e1117f585f2f9d04727b63c2fb5974020927e150cd0c5f64964b1d` |
| `R/fmt_before.R` | `b2c04b47d1e09df0f7d8e7ff1f2b8c5d8cadc4bf29d7454377519c4c6821fc7f` |
| `results/fmt_reader_check_round1.json` | `63afbb345e5484858803e6a647b9bec492c3a7f8daac31b1bdffe2a61ad6ddad` |
