# Rules for the test on reading replies

*Frozen on 28 December 2026. After the freeze only faults may be corrected, with a dated commit, both reviews and a log entry. The data may be opened on the day after the last commit of this file at the earliest.*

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
- **Reader A: every call as written.** Any wrapper and any of the four forms, whatever was asked for: code blocks, missing tag, text around the call, several blocks, tool name as tag, missing closing brackets, stray quotation marks, `true` in a Python call, values without a name in the order of the description. The usual words for a type count (`int`, `str`, `list[float]`). In XML a value has the type that the reply writes beside it, and is text if it writes none. In Python and JSON a number in quotation marks stays text.
- **Reader B: A, plus the described type.** In XML a value *without* a written type gets the type in the tool's description. A written type that we know is never overridden; a word that is no type we know (`any`, `optional[int]`) counts as none.
- **Unread only.** The verdict of A where the official reader finds no call (it stops, or its list of calls is empty); the official verdict elsewhere.

*For A and B.* The same call written twice counts once. A call shown in running text counts as a call. A call to a tool that is not offered counts when it stands beside one that is and its values have names, so the reply is wrong; without named values it can be overlooked (in development 23 of 46,794 replies name such a tool, one of them beside an offered one, and none is right by B). The separate check counts the replies that B turns right although the official reader finds such a name. Thinking is no reply, also when it never ends. If a reader finds no call to an offered tool, the official verdict stays. A missing reply is wrong in every reading. Reading can also turn right into wrong, for example when the official reader saw only the first of two calls.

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

Added sentences stand directly behind the first one wherever it appears, also in a title, an abstract or the first lines of the README. If there is no room for them, the result is not mentioned there.

A pass replaces both published scores by reread ones; it does not link the published scores. We never write that the models' behaviour does or does not change without naming what the reader forgives.

*Our expectation, for the record.* Drawn from real development answers, F1 passes in 45% (general models), 61% (a mixture) and 94% (all nine) of draws. F2 then passes in 15%, 35% and 73%, and in 8% of draws from B2, where F1 cannot be computed. For prompts of the same form the likeliest result is therefore no pass: undecided, not eligible or not judged. F3 passes in 0%, 19% and 48%; we expect it not to pass.

## 7. Shown beside, without a verdict

- *The models that can write every form:* those of whose replies the official reader finds no call in at most a quarter, in each of the four forms (missing replies count as read). The three tests computed for them alone, as a table of their own, with their own number of models, families and degrees of freedom; who belongs to the set is not decided again when something is left out. If no model is outside the set, this table and its added sentence fall away; with fewer than three models or three families in it, it cannot be computed. Movement is relative, so a few models that cannot write a form also raise the movement of all others.
- Unread only; reader A on all prompts; each form by itself; the three forms without short XML, where the rule for missing types matters most.
- December. It is never called a confirmation or a second test: 25 of its models are the same, and so are the questions and prompts.
- The variance and the share of the largest model; S when nothing moves; the movement of every model, with the 9 that did not answer in August marked in `results/fmt_models.csv`; averages by prompt.
- The error of a link: a model's score under one prompt predicted from its score under another of the same form, by a line fitted on the other families and by taking the same score, for each reading. Beside it the spread between models, because a reader that brings models closer together also makes this error smaller.

## 8. What the development data gave

| Movement of a typical model, points | Models | Official | Reader A | Reader B | Control for B |
|---|---|---|---|---|---|
| All 26 prompts, August | 9 | 17.4 | 6.6 | 2.5 | 6.0 |
| Within one form, August | 9 | 12.0 | 3.0 | 1.2 | 5.2 |
| All 26, models that can write every form, by themselves | 5 | 6.9 | 6.9 | 1.3 | 4.2 |
| Within one form, the same five | 5 | 3.2 | 2.1 | 0.7 | 1.9 |
| B2, a real update (identical call questions) | 38 | 3.5 | 1.2 | 1.2 | 2.1 |
| B2, models whose set-up did not change | 20 | 0.3 | 0.1 | 0.1 | 0.3 |

Reading only what was not read at all: 12.0 to 3.2 points for the nine within one form, but 3.2 to 2.6 for the five. For the five, short XML alone goes from 4.2 (official) to 4.0 (A) to 0.1 (B): there the whole fall is the rule for missing types.

*Rehearsal of the blind check* on 1,000 development replies with the final reader: 1 error among 600, 2 among 300, none among 100.

These numbers made the prediction. They are no evidence for it.

## 9. Programs and order of work

1. On a later day: `python/fmt_sample.py draw nov 1`, blind reading, `check`, second reading, `close`.
2. `python/fmt_store.py real`, then `Rscript R/fmt_test.R real`, once. The verdicts are saved before anything else is shown.
3. The second program (`python/second_format.py`), written from this text without sight of the first, on the same store. The verdicts count when both agree to 0.01 points (`python/compare_format.py`). For December only the numbers are compared, and no verdict of the second program is read or kept.
4. A separate check of the text against the tables before anything enters the README.

The programs stop if this file was committed today, has changes, if a file below differs, or if another version of the reader passed the blind check.

| File | SHA-256 |
|---|---|
| `python/fmt_read.py` | `ca278822a4e1117f585f2f9d04727b63c2fb5974020927e150cd0c5f64964b1d` |
| `python/fmt_check.py` | `2107baeb6f852ac1850581b55a2d4cc298d1a9deff950f82ff4cdba847345559` |
| `python/fmt_sample.py` | `bde170533201d4a9194edb03cf56f13e8fe8035df55146445cc3751058d772de` |
| `python/fmt_store.py` | `e63199df7f2263170001067af33a8435125e549f7895dd0eef6f49e61af52555` |
| `R/fmt_test.R` | `a3880d75275f5a60d3f3c8d9b728ac05132236bdf603ba8d27d6a9c393520349` |
| `python/second_format.py` | `c87e3179c4b4014bc81b09f10c33e8d5dd61cb8d2f0b2a6b4d701fad56305f8f` |
| `python/compare_format.py` | `dad0eba25034ef637e4f94d86e032eb9f330265df4b59bd88700c2d27d7165bf` |
| `notes/reading_instructions.md` | `964e1a002b2c595323a4fab25eab88becd9cebb206e7ffd8eb635a994e5eee83` |
| `results/fmt_models.csv` | `8f79187f0fa1d69611b23ace52ecfe65ccabc5cf736517b3e7c15958a14757c1` |
