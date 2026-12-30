# A description on the grades of Dash (2026)

*What was computed and what may be said was written down before any grade was opened: [`describe_dash.md`](describe_dash.md). Results known before, so there is no verdict.*

Paper: Dash 2026, *Prompt-Robustness Tests Mostly Measure Format Compliance*, [doi 10.20944/preprints202611.0378.v1](https://doi.org/10.20944/preprints202611.0378.v1), not peer-reviewed. *Credit at random:* each model gets as many wrong answers turned right as under the lenient reading, spread evenly over its wrong answers.

*A description, not a test.* We knew the results of Dash (2026) before we computed this, and both readings are that author's. Measured against the other models, the typical movement of a model between five prompts is 5.9 points with the strict reading, 2.0 with the lenient one, which reads again only what the strict one could not read, and 2.5 with as much credit at random. By themselves 5 of the 12 models move by more than 2 points with the strict reading and 1 with the lenient one; counted in squares, 95% of what is left is one model's. That most of the large changes are format is that author's finding; ours are only the control and the intervals over makers. These data do not show whether the movement is at least halved. These data do not show whether reading again does better than credit at random. These numbers do not replace our test on the leaderboard, which was not held: other tasks, another reader, and no prediction made before.

## 1. Typical movement of a model between five prompts, relative to the other models

| Points | All 800 questions | ARC-Challenge | GSM8K |
|---|---|---|---|
| Strict reading | 5.9 (2.9 to 8.9) | 8.5 (3.3 to 13.6) | 7.0 (−2.1 to 16.1) |
| Lenient reading | 2.0 (−1.3 to 5.3) | 2.1 (−2.0 to 6.1) | 1.9 (−0.9 to 4.7) |
| As much credit at random | 2.5 (0.7 to 4.3) | 4.1 (−0.6 to 8.8) | 2.1 (0.2 to 3.9) |
| Half of strict minus lenient (D) | 1.0 (−2.3 to 4.3) | 2.1 (−1.3 to 5.6) | 1.6 (−4.1 to 7.3) |
| Random minus lenient (E) | 0.5 (−1.2 to 2.3) | 2.0 (0.7 to 3.2) | 0.2 (−3.7 to 4.0) |
| If nothing moved: strict / lenient | 0.2 / 0.2 | 0.3 / 0.2 | 0.3 / 0.3 |

In brackets: 90% intervals over makers and questions, with 4.5 degrees of freedom. They show how much a number hangs on single makers. They decide nothing. An interval that leaves out 0 is no verdict either: the results were known before, and intervals of this kind are somewhat too narrow. For all 800 questions: These data do not show whether the movement is at least halved. These data do not show whether reading again does better than credit at random.

For ARC-Challenge the bracket of E leaves out 0. That is no finding: it is one of three, GSM8K gives 0.2 (−3.7 to 4.0), and D includes 0 in all three columns.

## 2. Model by model

| Model | Own movement, strict | lenient | random | Largest change from baseline, strict | lenient | Wrong answers made right | Share of what is left | Relative to the others, strict | lenient |
|---|---|---|---|---|---|---|---|---|---|
| Gemma 3 12B | 16.2 | 1.4 | 5.0 | 32.6 | −3.8 | 69% | 1% | 14.7 | 2.3 |
| Mistral Small 4 | 16.1 | 1.2 | 3.2 | 31.9 | −2.8 | 80% | 1% | 15.1 | 1.0 |
| Llama 3.2 3B Instruct | 13.0 | 11.8 | 9.8 | −25.6 | −23.8 | 24% | 95% | 13.9 | 11.1 |
| Llama 3.1 8B Instruct | 8.5 | 1.6 | 3.8 | 20.1 | 4.6 | 55% | 2% | 6.3 | 1.7 |
| Gemma 3 4B | 3.5 | 0.7 | 2.7 | 6.2 | 2.2 | 22% | 0% | 1.3 | 0.0 |
| Gemini 3.5 Flash Lite | 0.7 | 0.4 | 0.6 | −1.8 | −1.2 | 7% | 0% | 2.9 | 1.1 |
| Claude Haiku 4.5 | 0.7 | 0.7 | 0.7 | −1.1 | −1.1 | 0% | 0% | 2.3 | 1.2 |
| Llama 3.3 70B | 0.5 | 0.5 | 0.5 | −1.2 | −1.2 | 0% | 0% | 2.6 | 0.9 |
| GPT-OSS-20B | 0.3 | 0.0 | 0.3 | −1.6 | −1.0 | 14% | 0% | 3.4 | 1.0 |
| Qwen 3.8 27B | 0.2 | 0.2 | 0.2 | −0.8 | −0.8 | 0% | 0% | 3.1 | 1.2 |
| DeepSeek V3.2 | 0.0 | 0.0 | 0.0 | −0.6 | −0.5 | 1% | 0% | 2.8 | 1.0 |
| GPT-OSS-120B | 0.0 | 0.2 | 0.0 | −0.9 | −0.9 | 4% | 0% | 2.9 | 1.1 |

All 800 questions, in points. *Own movement:* only the model's own mean over the prompts is taken off, and the noise of the questions. The share counts squares. The last two columns compare a model with the average of the others. They are not to be read model by model: when some models fall together, the others seem to move as well.

The largest strict and lenient changes can belong to different prompts: the +32.6 of Gemma 3 12B becomes 0.0 under the same prompt. That Llama 3.2 3B Instruct keeps its movement is also the paper's finding.

## 3. Error of a link between two prompts

| Points | All 800 questions | ARC-Challenge | GSM8K |
|---|---|---|---|
| Taking the same score, strict | 11.4 | 17.2 | 15.7 |
| Taking the same score, lenient | 5.1 | 6.1 | 4.9 |
| Line fitted on the other makers, strict | 20.4 | 21.8 | 44.6 |
| Line fitted on the other makers, lenient | 4.7 | 6.1 | 6.2 |
| For comparison: spread between models, strict | 25.6 | 20.3 | 36.9 |
| For comparison: spread between models, lenient | 15.5 | 9.9 | 21.7 |

Root mean square error of one model's score under one prompt, predicted from its score under another. No adjustment is made for the same score. With the strict reading nearly all of it comes from the five weaker models, with the lenient one 92% of the squares from Llama 3.2 3B Instruct (without it 1.5 instead of 5.1). The two prompts stand for an old and a new version; no real update is tested. The error contains the noise of the questions, and with 12 models a few weak ones decide the line, so the same score is the number to look at.

A reader that gives more credit brings models closer together, and that alone makes the error smaller. *Found afterwards:* with as much credit at random the same score errs by 5.1 points too (ARC-Challenge 8.6, GSM8K 3.9). **So the fall from 11.4 to 5.1 does not show that reading again makes a link better.**

## 4. Beside what we had expected

| All 800 questions | Worked out before from the paper's printed table | Computed |
|---|---|---|
| Strict | about 6 | 5.9 |
| Lenient | 2.1 to 2.5 | 2.0 |
| Random | 2.4 to 3.6 (rough) | 2.5 |
| D | +0.5 to +0.9 | 1.0 |
| E | 0 to +1.5 | 0.5 |

The lenient number and D lie just outside the range worked out before.

## 5. Limits

- *Reading again can also uncover movement* (found afterwards): on GSM8K, Llama 3.2 3B Instruct has 0 to 1% right under every prompt with the strict reading and 8 to 38% with the lenient one. We had expected movement only to fall.
- The seven strong models score 93 to 97%, so they have little room to move.
- The replies are not published. Nobody but the author can check either reading.
- 1,932 of the 48,000 replies stay unread under the lenient rules, by the paper, most of them from Llama 3.2 3B. So part of what is left may still be reading.
- The author chose the 12 models. The five that move come from three makers.
- Multiple choice and school maths, one answer for each question and prompt.

## 6. How it was checked

- Our strict and lenient changes equal the author's table for all 48 pairs of model and prompt.
- A second program, written from the text without sight of the first, gives the same numbers to far less than 0.01 points (`python/second_dash.py`, `results/second_dash_*.csv`). It does not compute the row "If nothing moved", the random column of table 2 and the spread between models in table 3. A separate check recomputed all numbers of tables 1 to 3 from the package, these too.
- Programs: `python/dash_store.py`, `R/describe_dash.R`, `python/dash_page.py`. Tables: `results/dash_*.csv`. Data: [Zenodo 23780599](https://zenodo.org/records/23780599), CC BY 4.0.
