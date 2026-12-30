# Rules: HellaSwag, from one pool of questions to another

*30 December 2026. The files are on disk. Questions, topics and layouts were counted; no score by source or by topic was read. This page is frozen by the table of checksums in section 12.*

## 1. The question
A model's result on some questions, and the line of all other makers, foretell its result on other questions. Does the forecast for **one model fail when the other questions come from another pool**, here from WikiHow instead of ActivityNet?

HellaSwag is not a revision. It is used because both pools sit in one benchmark, one prompt, one run and one grader. The test concerns only condition 3 of our working thesis ("the connecting questions come from the same pool as the questions they stand for"). It says nothing about condition 1 (the connecting questions did not change) and condition 2 (they are asked and graded the same way).

**What this test can do: refute condition 3 here, or leave it open. It cannot support it** (section 2).

## 2. Two arms, same models, same run

| | Arm O: other pool, **decides** | Arm S: same source, other topics, **beside, no verdict** |
|---|---|---|
| From | the 3,243 questions from ActivityNet (173 activities, 1,608 videos) | half of ActivityNet's activities |
| To | the 6,799 questions from WikiHow (19 labels, 6,799 articles) | the other half |
| Deals | one | 200 random deals of the activities; K² and noise averaged over the deals, then limits over makers |

**Why arm S has no verdict.** It was planned as the second half of the test: if the forecast fails for the other source and holds inside one source, the source matters. A limit was set before anyone had counted: 30 or more effective topics in the poorer half of the median deal (1/Σw², w = a topic's share of the questions, topic = `activity_label`). The count gave **23.6**: 11 of the 173 activities have 97 to 140 questions each, the median activity has 11. So arm S is **not held**. With so few topics it could miss for that reason alone (halves of MMLU's 57 subjects give K 1.3 to 1.5).

A cure was thought of after the count, at most 50 questions of an activity, which would give 48.6 effective topics. It is not used for a verdict, because the limit was there to stop exactly such steps. Both forms of arm S are shown beside, with limits and without a verdict.

**Arm O has the same weakness.** WikiHow has only 5.2 effective labels ("Personal Care and Style" alone is 39%). From the spread between MMLU's subjects one would expect K of about 1.8 for so few topics, with no effect of the source at all (rough). So arm O can be *above* because of few topics alone, and *above* cannot support condition 3 as a statement on sources. *Below* would speak against it all the more.

The official split of the benchmark (in-domain and zero-shot topics) cannot replace arm S, for the same reason. It is shown beside.

## 3. The data
- Verdicts: `open-llm-leaderboard-old/details_{org}__{model}`, file `details_harness|hellaswag|10_{time}.parquet`, columns `acc_norm` and `acc`, the key where there is one, and three small pieces of the question column. With several runs the latest counts.
- Questions: `Rowan/hellaswag`, validation part: `source_id`, `split_type`, `activity_label`, `label`, `ind`. Texts and key of `huggyllama/llama-13b` give the order: all 10,042 questions were found, 6 of them have a twin with the same text and key.
- **Same questions in every file.** 64 older files carry the key; it must be the same for every question. 296 newer files carry none; there the packed question column must have the same sizes in all blocks and the same bytes in three pieces of 4,000 as in `huggyllama/llama-7b`, whose 10,042 texts are, one by one, equal to those of the older file. Each file's verdicts must correlate over 0.05 with the sum of the others; only passed or failed is printed. Five older files hold 0 and 1 as text; they are read as numbers. **Result: 359 of 360 passed.** `openbmb/MiniCPM-2B-dpo-bf16-llama-format` does not go with the others and is left out. These checks are not loosened or tightened after the opening.
- No licence is stated on either card: only IDs, counts and derived numbers are published.

## 4. The models
1. Models of the leaderboard whose maker trained them from scratch, at most 6 for a maker (chosen from names and public model pages, no score read), and the 276 we already use for MMLU. The list with makers is `results/hellaswag_models.csv`. Makers whose models were trained mainly on another language than English, or where this is unclear, are left out (15 makers): 360 models of 46 makers, 359 of 45 after section 3.
2. **Maker** = who trained the base model from scratch. Fine-tuned models belong to the maker of their base. Lines of one maker are merged (Llama 1 to 3; Qwen 1 to 2; Mistral and Mixtral; Phi). Models built from another maker's weights belong to that maker (SOLAR to Mistral AI).
3. Models whose 10,042 verdicts are all equal to another's count once (none found).
4. Under 35% on the ActivityNet questions: left out (chance is 25%). **At least 25 makers after this, or the test is not held.** About 30 are expected.
5. Every maker counts the same.

## 5. The deciding number
**K of `R/single_model_miss.R`:** the typical miss for one model in points, noise of the questions taken off, line on logits from the models of all other makers, limits over makers. Questions from the same video or article (`source_id`) stay in one block. Verdict column: `acc_norm`, the one the leaderboard uses.

*In steps:* 1 to 7 of section 4 in [`rules_mmbench.md`](rules_mmbench.md), with the common questions = ActivityNet and the added ones = WikiHow. The 20 blocks are spread evenly over source and part (in-domain, zero-shot); 100 deals. Every model is in the lines of the others. Only models inside the range (below) enter M and N; when a maker is left out for the limits, the range is worked out again without it, and the noise of each model is kept. A maker with no model inside the range still counts among the makers for the limits.

K of arm O is measured with two lines on the logits: the **straight line** and a **parabola** (the same fit with a squared term, `R/hellaswag.R`). **Limit: 1.5 points.**

| Verdict | when |
|---|---|
| above | lower limit of K over 1.5 (one-sided 95%) **with both lines** |
| below | upper limit under 1.5 (97.5%) **with both lines** |
| undecided | otherwise |

*Why both lines.* The straight line alone can make up a miss: with made-up models of one single ability and 25% guessing, from 35 to 95% right, arm O missed by 0.6 to 2.7 points with the straight line and by 0.2 to 0.8 with the parabola. On opened data the parabola costs little (MMLU-Pro, other sources: 2.8 and 2.1, against 2.9 and 2.1).

*Range.* A model whose result on ActivityNet lies outside the range of all other makers' models is not scored, with either line. It stays in the lines of the others. (Otherwise one weak maker far below the rest makes the parabola miss by 6 to 14 points.) The program prints how many.

*Chance that O comes out above* (made-up models, 30 makers, both lines; in brackets with the true relation bent by guessing in three ways): true K 0: 0% (0); 1.5: 6% (7 to 12); 2: 81% (83 to 86); 2.5: 100% (99 to 100).

*Why K decides and not the ratio to the textbook error.* The ratio grows with the number of questions: with enough of them any miss, however small, passes a limit of 2. K does not depend on it and is in points. The ratio with its limits and the share of bars that hold stand beside it, with the number of questions. "The usual bar is too narrow" may be written only if the lower limit of the ratio is over 1.

*Why 1.5.* Our open data say: other sources in MMLU-Pro 2.9 and 2.1 (lower limit of the second 1.9), CIFAR-10.1 0.6, MMBench 2.0. A limit of 2, as used for MMBench, sits on the values we expect. So 1.5 is informed by known data and is a weaker claim than 2. At this limit MMBench (1.61 to 2.46) would have been *above*; its verdict stays undecided. Set before any download.

## 6. What each outcome means

| O | We write |
|---|---|
| above | "On HellaSwag the forecast for one model fails from ActivityNet to WikiHow (K); random halves do not show it." Always with: **condition 3 is not settled by this test.** The two pools differ in more than the source: in subject, in length and in the number of topics (WikiHow 5 effective labels, a half of ActivityNet 24). This speaks for another pool of questions, not for the source as the reason. A miss was expected even without any effect of the source (section 2) |
| below | **Condition 3 was not needed here**: from ActivityNet to WikiHow the typical miss for one model is under 1.5 points (K) |
| undecided | Not settled. No tendency is written |

Always "here", never "in general". Nothing on arm S is written as a verdict, whichever way it comes out. MMBench stays undecided beside it.

## 7. Stop rule
Random halves of all questions, 200 draws, the size of the smaller side of arm O: if "above" comes out in more than 10 draws, or the mean of K² lies further than 1 from 0, no verdict is used.

## 8. Rivals, named now, shown beside without a verdict
1. **Faulty questions.** ActivityNet has more of them (known from others). A row without the questions that nearly all models miss is not blind to scores and is marked so.
2. **Length.** WikiHow endings are longer and `acc_norm` divides by length: the same with `acc`; and WikiHow questions matched to the lengths of ActivityNet.
3. **Level.** Points shrink near the top of the scale. K on logits beside, and the spread of the models on both sides.
4. **One maker.** Both arms without the maker that misses most, and without each maker with 5 models or more.
5. **Base or fine-tuned.** Each group by itself.
6. **Few topics.** Arm S with at most 50 questions of an activity. Arm O with at most 250 questions of a WikiHow label (about 14 effective labels instead of 5).
7. **Direction.** WikiHow to ActivityNet. The official split, with the sources weighted alike, and inside each source.
8. **Number of questions.** The curve of `R/floor.R`: other source, other topics, random halves, textbook.
9. The models already used for MMLU by themselves (column `pool`).
10. **Topics by themselves.** One group of topics against another inside WikiHow, named from the site's categories before any label was read. *Things:* Cars and Other Vehicles, Computers and Electronics, Food and Entertaining, Hobbies and Crafts, Home and Garden. *People:* Education and Communications, Family Life, Philosophy and Religion, Relationships, Work World, Youth. All others in no group. Counted: things 1,409 questions of 4 labels, people 1,565 of 6. (Inside MMLU, from science to the humanities and back, K is 2.8 to 3.2, as much as between the sources of MMLU-Pro.)
11. **Models with a second, quantised run** (column `quantised_run_listed`): both arms without them. Merged models left out.

K² of O minus K² of S also stands beside.

## 9. What is known already
- **By source, in public:** the paper of the benchmark (a table with both columns, a figure with transfer between them), its authors' leaderboard (about 20 early models), and an appendix of arXiv 2504.07825. So the test is blind for us, not for the field. That averages differ by source is no news and will not be called a result. We found nobody who holds one model's miss against its error bar.
- **On our side:** both reviews remember results by source for a few early models from the paper (as far as they know not in our list); the author of the rules met one sentence in a search, that WikiHow was hard for an early model; one review saw the overall average of one model by accident. No signature is therefore fully blind. None of this is about K.
- Our first stage analysed HellaSwag in nine blocks of questions without their source (`notes/dimensionality.md`). They are not mapped to the source before the opening.

## 10. What we expect
O above, K about 2 to 3. Undecided is likely if K is near 1.8.

## 11. Order
Freeze and push → open once, the same day → push the verdict as it comes out → second program from this text alone → separate checks → page of results.

## 12. What is frozen
The opening is refused if one of these files has another checksum (sha256), if something is not committed and pushed, or if it was opened before.

| File | sha256 |
|---|---|
| `python/hellaswag_store.py` | `9e374c4d92e1d89363812f3dc5a9b549d5448a475bc6be6d3e9397bf65e6f0f4` |
| `R/hellaswag.R` | `bc31893474435255fadcf49e618ed09bd54766a4d1399f8ece43622107185920` |
| `R/single_model_miss.R` | `a8763881ac6db78334e2b48c5cdf1e332c4b072a6b8e6e9545e82fae63d6c6d9` |
| `results/hellaswag_models.csv` | `f5f376fc2875d787a85947e9888310a7deb155ee37b2c4d26accab1707733227` |
| `results/hellaswag_questions.csv` | `8fef8c54f07401bcd77a54ab64c473326a442b883b2a58eded011a19d8483e11` |
| `results/hellaswag_checksums.csv` | `1ad892925f4126783d8464f0cbfab02f4a5a61430ab5de65bf52e8fc51a70089` |
