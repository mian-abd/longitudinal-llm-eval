# A description on somebody else's data: what we will compute (29 December 2026)

*Written after we had read the paper with its table of results, and before we opened any grade in the data or the result of our own test on the leaderboard. So this is a description and never a test. It gets no verdict. Computed on 30 December 2026, after the leaderboard test had been reported as not held: [`results_dash.md`](results_dash.md).*

## 1. Why

Our test on the function-calling leaderboard ([`rules_format_frozen.md`](rules_format_frozen.md)) asks how much of the movement of single models between prompts is left when their replies are read again. It covers one benchmark. No store fits a blind test on a second one ([`plan_second_benchmark.md`](plan_second_benchmark.md)). Dash (2026) publishes grades that let us apply the same measure to other tasks, with a tolerant reader that is not ours.

## 2. Data

"Data and code for: Prompt-robustness tests mostly measure format compliance", Zenodo 23780599, release of 30 October 2026, CC BY 4.0, one zip (sha256 `9e5c884dbb5f…`). 12 models from 7 makers (they count for 5.5 of equal size), 800 questions (400 ARC-Challenge, 400 GSM8K), 5 prompts, 48,000 cells, none missing, none double.

- *Strict grade:* `success`, as in the paper: the call was finished, exactly one answer line was found, and it was right.
- *Lenient grade:* the author's rules, applied only to finished replies that the strict reader could not read (7,492). Every other cell keeps its strict grade. It can only turn wrong into right. This is the narrower reading ("only where theirs found nothing"), not a full second reading, and it is not our reader A or B.
- *Still unread:* by the paper, 1,932 of the 7,492 replies stay unread, most of them from Llama 3.2 3B. So what is left under the lenient reading is not what would be left if every reply were read.
- *Unfinished:* 85 of the 48,000 replies (counted without grades), 51 of them from Llama 3.1 8B. They count as wrong in both readings and can shift one model by at most 1.0 point between two prompts, every other by at most 0.5.
- Replies are not published, so nobody but the author can check either reader.

## 3. What we compute

The functions of the frozen test (`R/fmt_test.R`), unchanged. Every question is its own unit.

1. S = typical movement of one model between the 5 prompts, relative to the others, for the strict grades, the lenient grades and the control with as much credit at random. D = ½ S(strict) − S(lenient) and E = S(random) − S(lenient), with 90% intervals over makers and questions.
2. The same for ARC-Challenge and GSM8K by themselves.
3. For every model: S, and its *own movement*, where only its own mean over the prompts is taken off. S is measured against the other models. If five of 12 fall together, the average falls, and models that do not move at all get an S about 70% as large as theirs. So S is read as one number for all 12, and only the own movement is read model by model. Beside it stand the largest change from the baseline prompt, as the paper counts it, and the share of one model in what is left (its own movement squared, divided by the sum over the 12).
4. The error of a link: a model's score under one prompt predicted from its score under another, by a line fitted on the other makers and by simply taking the same score. Both contain the noise of the questions. With 12 models a few weak ones decide the line, so the same score comes first.
5. S when nothing moves (grades dealt anew over the prompts).

*Check first:* our strict and lenient changes against baseline must equal the author's table for all 48 pairs of model and prompt (it is in the package; the paper prints 11 of them) to 0.05 points. If not, the program writes no table, and nothing is reported before the reason is found.

## 4. What we know already, and what we expect

- Known from the paper: seven strong models change by at most 1.8 points; most changes of the five weaker ones nearly vanish under the lenient reading; one model still loses 24 points. So a clear fall from S(strict) to S(lenient) is expected and proves nothing new.
- *Most of the outcome can be worked out from the paper.* From the 11 pairs it prints, with the other 37 set to 0: S(strict) about 6 points, S(lenient) 2.1 to 2.5, S(random) 2.4 to 3.6 (rough), D about +0.5 to +0.9 and E about 0 to +1.5. Makers alone give about ±3.5 for D and ±2 for E, so both intervals will very probably include 0. Nearly all that is left is one model's (Llama 3.2 3B); without its maker S(lenient) is about 0.5.
- Not in the paper: the control. The weak models' wrong answers are mostly unread ones, so credit at random would shrink their movement a lot as well. By the formula of the control it shrinks a model's own movement by exactly the share of its wrong answers that the lenient reading makes right. If that share is above one half, credit at random halves the movement too. So D above 0 says nothing here without E, and E may be small.
- The five weaker models come from three makers. Intervals over makers will be wide and rough: if few makers carry the movement, a 90% interval of this kind covers the truth in about 80% of cases (made-up numbers, to check the formula). The author chose the 12 models; they are no sample of all models.

## 5. What may be said

One paragraph, whatever comes out: "*A description, not a test.* We knew the results of Dash (2026) before we computed this, and both readings are that author's. Measured against the other models, the typical movement of a model between five prompts is {strict} points with the strict reading, {lenient} with the lenient one, which reads again only what the strict one could not read, and {random} with as much credit at random. By themselves {a} of the 12 models move by more than 2 points with the strict reading and {b} with the lenient one; counted in squares, {share}% of what is left is one model's. That most of the large changes are format is that author's finding; ours are only the control and the intervals over makers. [Here the sentences on intervals that include 0, see below.] These numbers do not replace our test on the leaderboard, which was not held: other tasks, another reader, and no prediction made before."

The intervals stand in the table only, with the sentence: "They show how much a number hangs on single makers. They decide nothing. An interval that leaves out 0 is no verdict either: the results were known before, and intervals of this kind are somewhat too narrow." If the interval for D includes 0, the table and the paragraph add: "These data do not show whether the movement is at least halved." If the one for E does: "These data do not show whether reading again does better than credit at random."

Everything in section 3 is shown in one table on a page of its own (`notes/results_dash.md`) and in `results/dash_*.csv`. README and `context.md` carry only the paragraph. Outside this paragraph the words pass, fail, confirm and replicate are not used for these data. a and b are counts of `strict_alone` and `lenient_alone` above 2, and share is the largest `share_left`, all from the rows for all 800 questions in `dash_models.csv`. If b is 0, the clause on the share is left out, because the share means something only if a model moves. In the table of claims the row is marked "description, results known before". There is no chart beside the chart of the test. It has its own section after the one on the leaderboard test, never in the same sentence as a verdict, and it is reported also if it goes against us. No other cut of these data is reported unless it is marked as found afterwards.

## 6. When

After the leaderboard test has been reported, held or not held. The program refuses before. Then a second program and a separate check, as for every number of ours.

## 7. A possible test later

The author announces two further runs: a third pilot with items of MMLU-Pro, and a larger main run. Rules frozen before one of them appears would be blind. They are not written yet, and the test may turn out too weak: the five models that move here come from three makers and count for 2.8 families, where we ask for 4. If it is held:

- one named run, first public release only, with an end date; before the freeze we check that nothing is out;
- the author's strict and lenient programs by checksum; if they change, there is no test;
- only questions answered under all five prompts; one number, over all prompts and questions together;
- at least 4 families of equal size, also among the models that move under the strict reading;
- the chance of a verdict estimated first, with the grades of this page as development data; below one half it is a description again;
- nobody reads its abstract, tables or README before the program has run, and any contact with the author is disclosed;
- said beforehand: some models are the same, so it holds out a benchmark, not models; without the replies the reader cannot be checked; it says nothing about our repair for tool calls and is never pooled with the leaderboard test.
