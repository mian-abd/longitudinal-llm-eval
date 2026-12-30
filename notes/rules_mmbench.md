# Rules for the test on MMBench 1.0 to 1.1

*Frozen on 30 December 2026, after three rounds with two reviews. No score had been read.*

## 1. The question

In April 2024 MMBench 1.1 took 439 questions out and put 708 new ones in. 2,509 questions stayed, word for word and picture for picture. The replies to them show that their prompt stayed too, and we grade both versions in the same way.

**If we know how a model did on the questions that stayed, how far off are we, for that one model, on the questions that came in?**

**Why it is worth a test.** We measured the same thing on every revision we had already opened (`R/single_models.R`, `results/single_models.csv`; exploratory, all rows are in the file). Limits in brackets, in points.

| New questions | Typical miss for one model | The same, old questions weighted to the subjects of the new ones |
|---|---|---|
| **Of another kind, or from a later period**, foretold from the questions that stayed | | |
| MMLU to MMLU-Pro: other subjects and sources; 134 open models | 3.8 (3.1 to 4.8) | 3.5 (1.9 to 5.3) |
| the same, 140 chat models | 2.3 (1.9 to 3.0) | 1.9 (0 to 3.8) |
| LiveCodeBench: later months, more hard tasks; 28 models | 7.1 (about 2 to 20) | 7.0 (about 2 to 20) |
| LiveBench: whole tasks exchanged; 38 models | 7.6 (4.4 to 12.9) | 7.1 (3.2 to 13.3) |
| **Made to be like the old ones, all questions new**, foretold from the old score | | |
| CIFAR-10 to CIFAR-10.1, two versions; 30 image classifiers | 0.6 (up to 1.5) twice | |
| GSM8K to GSM1k; 63 models, our fit of the published table | 2.5 around the line, with the noise of the questions still in it | |

The questions that were taken out (6 rows of five revisions) give: not above noise, 1.3, 2.4, 3.9, 5.1 and 7.9. Questions that were changed (12 rows) give 0.7 to 13.5. The whole new score, foretold from the whole old one with an unchanged set-up, was off by 0.0 to 2.1 points in 14 sets; by our own rule 8 of them are below 2 points and 6 undecided. With a changed set-up it was off by 1.5 to 4.9 (5 sets).

So new questions of another kind were far off for single models, and new questions made like the old ones were less so. How far this carries:

- *Few and not independent.* The rows share revisions, questions and models. LiveBench has 50 new questions, LiveCodeBench 9 makers; without one of them its 7.1 becomes 3.3. The 2.3 is undecided by our own limits.
- *Points are not the same size everywhere.* The models spread by 7 points on MMLU-Pro and by 17 on LiveCodeBench. Measured against that spread the first four misses are alike: 0.3 to 0.5 of it.
- *Whether the kind of question explains the misses is open.* Weighting to the subjects of the new questions changes the estimates little. But the limits are wide and the subjects are coarse: on LiveBench none of the new questions belongs to a task that stayed, and 29% of the new MMLU-Pro questions have a subject that no question that stayed has.
- These benchmarks also differ in models, task and size.

MMBench lies in between. The new questions fall into the same 20 categories, but in other shares: a quarter of them would have to change category to match the old mix. Future prediction, image quality and physical relation grew from 2 to 5% of the questions to 9 to 11%.

What each outcome will mean, for this revision only:

- **above 2 points:** keeping the same list of categories was not enough. The new questions placed single models differently from the questions that stayed. The test does not say why (section 7).
- **below 2 points:** new questions for the same list of categories placed single models as the old ones did. This fits the reading that the large misses in other sets come from the kind of question. It does not show it.
- **undecided:** nothing either way. This is likely if the true K lies between 1.4 and 2.6 (section 4).

*What this test is not.* It is not a repeat of T1 of design v6 (identical questions against ten reruns). Most replies here are copies from one version to the other, so nothing can be learnt about reruns. A comparison with ten reruns also cannot turn out against the identical questions here, because they make up 78% of the new version. T1 stays undecided.

*A change to say openly.* `context.md` said that MMBench stays closed because it cannot test the claim of design v6. That is still so. This test asks another question: what new content does to single models. It belongs to the project's main question ("model by model").

## 2. The data

- Public answer files of the OpenVLMRecords collection, downloaded on 26 December 2026. Their checksums are in `results/mmbench_checksums.csv`.
- "No score has been read" means that we have not looked. The totals of both versions are on public leaderboards, and graded replies to 1.1 exist in public.
- Checked without scores: wording, options and key are equal for all common questions; on no common question did more than half of the models change their reply, so the pictures are the same.
- A question counts as right only if the model is right on every rotated copy of it (2 to 4 copies): the official rule. In 88 common and 58 removed questions one rotation is missing from the files, in no added one.
- *Why questions left, as the maintainers describe it:* questions that can be solved without the picture and questions that several known models all miss were read again and taken out if faulty. So the removed part was chosen with the help of model replies. That is why the **added** questions decide here and the removed ones are only shown beside.
- *The closest published work* (MMBench-Live, arXiv 2607.01813, read in full except for its figures) adds new questions to MMBench and reports correlations over six models. It gives no error for a single model and no link.
- *What is known about new test sets:* across models, the score on a rebuilt test lies close to a straight line over the old score (Recht et al. 2019, arXiv 1902.10811; Miller et al. 2021, arXiv 2107.04649, who also show cases where the line fails). On GSM1k, a newly written twin of GSM8K, some families of models fell by up to 8 points and others hardly (Zhang et al. 2024, arXiv 2405.00332). A model's score on a whole benchmark can be foretold from its scores on others with a median error of about 4.6 points (Zeng and Papailiopoulos 2026, arXiv 2606.24020). These four were read as abstracts. So neither the line nor models that lie off it are new. New would be the size of the miss for one model, freed of the noise of the questions, for a revision whose questions stayed in part.

## 3. The models

All rules below use no score, except the last one.

1. Both files are complete.
2. At least 90% of the replies to the common questions are equal in both files.
3. At most 2% of the questions of any part are lost because a reply cannot be read as a letter.
4. The same weights or the same service count once (column `same_as` in `results/mmbench_models.csv`).
5. Models of one maker belong together (column `maker`, set by hand from public sources).
6. Models with less than 20% right on the common questions are left out. They are near chance and bend the line. The program prints how many.

Rules 1 to 5 leave 135 models of 41 makers. The makers are very unequal in size: they are worth about 12 of equal size, which is why every maker counts the same below.

**Who is left out.** Rules 2 and 3 take out every model of OpenAI, Anthropic, Google, Meta, Mistral and xAI in this collection, nearly all because on more than 2% of the questions of some part they answer in words, or do not choose at all. The result speaks for models that answer with an option, most of them open. Limits of 5% and 10% are shown beside: the first brings back one model each of Google, Mistral and xAI, the second also some of OpenAI.

## 4. The deciding number

Program: `R/single_model_miss.R`, used by `R/mmbench.R`.

**K, the typical miss for one model, in points.** English version, all replies from the files of version 1.1.

1. For each model take the share right on the 2,509 common questions and on the 708 added ones, both as logits (with half a question added on each side).
2. Fit a straight line from the first to the second, on the models of **all other makers**. Every maker counts the same.
3. The model's miss *e* is the foretold share minus the real share on the added questions, in points.
4. *M* is the mean of *e²*, within makers first and then over makers.
5. *N* is the part of *M* that comes from having only so many questions. Deal the questions into 20 blocks, evenly over categories, with questions that share a picture address or a hint kept together (the files give neither for the added questions, so each of them counts by itself). Leave out one block at a time and take the jackknife variance of each *e*; average as in step 4. Do this for 100 deals and take the mean.
6. **K = √(M − N)**, with a minus sign if M is smaller than N.
7. Limits: *s* is the jackknife error of *M − N* over makers. The lower limit of K² is *M·exp(−t·s/M) − N* with the 95% point of t, the upper one *M·exp(t·s/M) − N* with the 97.5% point; degrees of freedom are the number of makers minus one.

**Verdict, with the limit of 2 points used in all tests of this project:**

| Verdict | When |
|---|---|
| **below** | upper limit of K under 2 |
| **above** | lower limit of K over 2 |
| **undecided** | otherwise |

The upper limit is stricter because plain limits on K² were too short on that side in trials of the formula.

*How often the verdict is wrong.* Tried on made-up replies with the shape of this test: 135 models, the 41 makers with their real sizes, the real categories and copies, four ways in which models can differ, 2,000 tables each. At a true K of 2 a wrong "below" came out in 6 and a wrong "above" in 3 of 100 cases. At a true K of 3 "above" came out in 77 of 100, at 3.8 in 98. "Below" came out in 99 of 100 at a true K of 0, in 89 at 0.9, in 53 at 1.4. Between 1.4 and 2.6 "undecided" is a likely answer.

*What the noise cannot see.* If many of the added questions share a picture, *N* is too small and "above" comes out too easily. The files do not show it. The row with blocks of the same wording (section 6) is the only check.

## 5. The sentences, fixed now

- **below:** "On the questions that came in with version 1.1, a model typically lies less than 2 points above or below the place where its result on the common questions puts it: K points (limits)." If K is negative: "… puts it: the miss is not above the noise of the questions (upper limit)."
- **above:** "On the questions that came in with version 1.1, a model typically lies K points (limits) above or below the place where its result on the common questions puts it."
- **undecided:** "The test did not decide: K points (limits), limit 2."
- **random control failed** (section 6, point 1): "The random control failed, so this test says nothing."

K is a typical miss after the noise of the questions is taken off (a root of mean squares). It is not a fall in the score, and the miss that one sees in a table is larger.

Always beside it: the same number for the whole score, in which the added questions weigh 22%. All sentences are about this one revision.

**Guards for "above".** The test is run again without the maker that misses most, with the common questions weighted to the categories of the added ones (because the mix changed), and without each of the benchmark's six middle groups of categories (taken out of both parts):

| Group | Categories |
|---|---|
| coarse perception | image style, scene, emotion, quality, topic |
| fine perception, one object | object localization, attribute recognition, celebrity recognition, ocr |
| fine perception, several objects | spatial relationship, attribute comparison, action recognition |
| attribute reasoning | physical property, function, identity |
| relation reasoning | social, nature, physical relation |
| logic reasoning | future prediction, structuralized image-text understanding |

If the lower limit falls to 2 or less in some of them, a second sentence follows: "Without … the lower limit is 2 points or less" (or "With the common questions weighted to the categories of the added ones …"). If it falls in none: "This also holds without the maker that misses most, without any of the six groups of categories, and with the common questions weighted to the categories of the added ones." A fall does not mean that this group or maker carries the result: at a true K of 3 at least one of the eight falls in 25 to 30 of 100 cases in which nothing carries it, at 3.8 in 4. The weighted one says more: in trials at a K of about 3 it fell in 5 of 100 cases when the mix had no part in the miss, and always when the mix was the whole cause. The guards change the sentence, not the verdict. We learnt this from the bAbI test, where two kinds of one family carried a result.

## 6. Shown beside, without a verdict

All of it is written and has run on made-up verdicts. It is published whatever it says.

1. **Two controls, 200 draws each.** *Random:* as many common questions as were added are dealt out as if they were new, without regard to their category. This checks the method, and K should be 0. **If "above" comes out in more than 10 of 200 draws, or if the mean of K² lies further than 1 from 0, the method is faulty and the verdict is not used, whichever it is.** The draws share the same models, so this is a stop rule and no test. It cannot see pictures shared among the added questions. *Mix:* the same with the categories of the added questions, as far as the common part has enough of them (at most half of a category, 553 to 636 questions). This shows how much the other mix of categories does by itself. It stops nothing, because a K over 2 here can be a true effect of the categories.
2. The removed questions, from the files of the old version, without the five models the maintainers used to find faulty questions; the same without the questions from school books.
3. Whole old score to whole new score, by a line and without any link; common to added questions without a link.
4. The common questions weighted to the categories and the number of copies of the added ones; the test without each of the 20 categories; K for each category and group by itself.
5. Lost questions left out; limits of 1%, 5% and 10% for lost questions; only models that answer with a bare letter; letters read by a short form of the maintainers' rule; one reply per question instead of all rotated copies.
6. Only models whose replies are all equal, and only the others; models near chance kept; without each maker that has two models or more.
7. The development and the test split apart (the key of the first was public).
8. Blocks made of questions with the same wording, and of whole categories.
9. Signed misses: the stronger half of the makers with a line from the weaker half; models released up to April 2024 with a line from those released after May 2024 (months from public sources, some only likely); the ten strongest models.
10. The Chinese version. The same questions translated, so it is no second confirmation.
11. How many questions of each part no model or every model gets right.

## 7. What we expect

**We do not predict the verdict.** For a small K speak CIFAR-10.1, collected anew by the old recipe, and real MMLU replies cut at random to this shape (K 0.5 in the middle, under 1.2 in 95 of 100 cuts), where nothing but the choice of questions changed. For a large one speak MMLU-Pro, LiveCodeBench and LiveBench, the changed mix of categories, and that the new questions were written later. One review expects a K between 1.5 and 3, and "undecided" as the single most likely verdict; the other has no expectation. That the added questions move the whole score by less than 2 points follows from their weight of 22% unless K is above 9. It is arithmetic and will not be called a result.

**What a result cannot show:**

- *Why the misses arise.* Open causes are the changed mix of categories (in trials the mix alone gives a K of about 1.2 if a model's results scatter by 8 points between categories), the subject of the new questions, and old questions that models had seen in training: the key of the development part has been public.
- *Whether the two parts were run alike.* For 90 of the 135 models all replies to the common questions are equal in both files. The old replies may have been copied and only the added questions run later, with other code or, for a service, another model. 12 of these 90 models, and 4 of the other 45, give a bare letter more or less often on the added questions, by over 2 points. The rows "only models with all replies equal" and "only models with some replies changed" show whether it matters.
- *Difficulty by itself* is an unlikely cause: with one skill and another spread of difficulty, trials gave a K of at most 0.2.
- Anything about the models left out (section 3), other revisions, other benchmarks, or noise between reruns.

## 8. Order of work

1. Both reviews sign these rules and the programs. Then the rules are frozen, with checksums, and pushed.
2. `python/mmbench_store.py real` grades the replies. It refuses unless the rules are frozen, all listed files are in the repository, everything is committed and pushed, all checksums fit and nothing was opened before. `R/mmbench.R real` then runs once, directly after it. It checks the same checksums. If a program stops with an error before the verdict is written, only the fault is corrected; the change and the new checksum are pushed before the next run, both reviews see them, and the page says so.
3. The verdict is pushed as it comes out, before anything is explained.
4. A second program, written from this text alone, computes the test, the guards and the mean of the random control. If its verdict differs, the first program decides and the page says both.
5. Both reviews check the result separately before it goes into the README.

## 9. Checksums

The opening is refused if one of these files has another checksum (sha256).

| File | sha256 |
|---|---|
| `R/mmbench.R` | `b0d7c245785f9b1085479ad016d14f7f9f18b9debd69b6c71b3b5204b2464379` |
| `R/single_model_miss.R` | `a8763881ac6db78334e2b48c5cdf1e332c4b072a6b8e6e9545e82fae63d6c6d9` |
| `python/mmbench_store.py` | `893170d31f4d7832ea9ca78677873f8e2ac028a42646d6c8a97781ae0f27bb80` |
| `python/mmbench_blind.py` | `5d39b8363daf2f30caf18eddb45ec56e4b78ae7b324b826d0887c54a052171b2` |
| `python/mmbench_page.py` | `1b9c9eb97c4cc06d93e9b005d7c78074979057a3159e8ee14165b4c3358f0e55` |
| `results/mmbench_questions.csv` | `be9b76d99132af21ac68112c229d58e74a977bfb33a3bcf444156dbfa0645297` |
| `results/mmbench_replies.csv` | `2fa143f02895ac62edeb80668553334796a9fa4b7a4abe50cbee969b025a2864` |
| `results/mmbench_models.csv` | `7d0e86da5359d38be508643120f5c159f018a9d8943e19aea7803cf1a3c783a2` |
| `results/mmbench_checksums.csv` | `72a7e03a5497db22a16e46e9af8da78bdac7ae1cf11a431013871dbec82f1ef4` |
