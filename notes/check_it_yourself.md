# Check one of our tests yourself

*So far nobody outside this project has rerun any of our tests. This page is for the first person who wants to. It takes the HellaSwag test, because one number decides it and its data are public.*

**The question.** A line is drawn through the results of many models on two pools of HellaSwag questions, ActivityNet and WikiHow. It then forecasts one model's WikiHow result from its ActivityNet result. How far off is that, typically, beyond the noise of the questions? This error is called **K**. The threshold fixed beforehand was 1.5 points. Rules, frozen before any score was read: [`rules_hellaswag.md`](rules_hellaswag.md).

There are two ways to check our answer. **B is worth much more than A.** If you want to do B, please do not open the results page or the folded table below before you have your own numbers.

*Words: the rules say "miss", "limit" and "maker" where our paper says prediction error, threshold and developer.*

## What you need

A Mac or Linux (with `shasum`, which comes with Perl), Python 3.9 to 3.12, and about 70 MB of download from Hugging Face, no account. For part A also R 4 with the package `data.table`.

## Get the data (A and B)

```bash
git clone https://github.com/mian-abd/longitudinal-llm-eval.git
cd longitudinal-llm-eval
python3 -m venv .venv
.venv/bin/pip install pandas==2.3.3 numpy==2.0.2 pyarrow==21.0.0
.venv/bin/python -I python/hellaswag_store.py fetch
.venv/bin/python -I python/hellaswag_store.py real
```

`fetch` should end with `models 360, not usable 0`. If some are not usable, run it again; it goes on where it stopped. The site may slow you down; the program then waits up to six minutes and goes on by itself. `real` should say `written: 359 models, 10042 questions, real`. Run it before you move or change any file.

| If `real` says | then |
|---|---|
| `file changed` | Your computer has packed the same verdicts in another way than ours. Use `.venv/bin/python -I python/hellaswag_table.py`, which compares the content |
| `not pushed` | We have pushed something since you cloned. `git pull`, then again |
| `something is not committed` | A file of the repository was moved or changed. `git status` shows which |
| `already opened` | You have done this step before. Delete `data/derived/hellaswag/real.csv.gz` to repeat it |

## A. Run our program

It refuses to run while our own result lies in the folder, so move that away first:

```bash
mkdir original
mv results/hellaswag_{numbers,control,curve}.csv results/hellaswag_verdict.txt original/
export RENV_CONFIG_AUTOLOADER_ENABLED=FALSE
Rscript -e 'if (!requireNamespace("data.table")) install.packages("data.table", repos = "https://cloud.r-project.org")'
Rscript R/hellaswag.R real
diff original/hellaswag_numbers.csv results/hellaswag_numbers.csv
```

The third line keeps R from installing every package of the project. The R program needs about eight minutes of processor time, which is under two minutes on a computer with 15 cores. No output from `diff` means the same result to the last digit; if it prints lines, compare K and both ends of its interval: differences under 0.05 points count as the same.

**What this shows:** that the public files give the published number. It does not show that the program does what the rules say.

## B. Write your own program from the rules

Please do not read `R/hellaswag.R`, `python/second_hellaswag.py` or [`results_hellaswag.md`](results_hellaswag.md) before you are done.

1. The table is `data/derived/hellaswag/real.csv.gz`, with the columns `model, id, right, plain`; `right` is the verdict that counts.
2. Two small tables go with it: `results/hellaswag_questions.csv` (source, part and unit of each question; questions of one unit stay together) and `results/hellaswag_models.csv` (who made each model).
3. Compute K and its interval from sections 4 and 5 of [`rules_hellaswag.md`](rules_hellaswag.md) and section 4, steps 1 to 7, of [`rules_mmbench.md`](rules_mmbench.md). Any language will do. A check on the way that gives nothing away: after the rule on 35% there should be 357 models of 45 makers, and 355 of 44 lie inside the range of all other makers.
4. Write down K, both ends of its interval and the verdict, for the straight line and for the parabola. Then open this:

<details>
<summary>Our numbers. Open only after you have written down yours</summary>

| ActivityNet to WikiHow | K | Lower end | Upper end |
|---|---|---|---|
| Straight line | 1.90 | 1.57 | 2.35 |
| Parabola | 1.89 | 1.54 | 2.38 |

The verdict was *above 1.5*, narrowly.

We would call it the same result if K and both ends are within 0.05 points of these and the verdict is the same. Our second program, written from the rules alone, differs by less than 0.01. The blocks of questions are drawn at random, so the last digit may move.

If your numbers differ, look first at step 5 of the rules for MMBench. It does not say outright that the line is fitted again for each block that is left out. Our programs do fit it again.
</details>

## What to send us

Open an issue in this repository, whatever comes out. A result that differs is the most useful one. Please say:

- which part you did, A or B, and on what day;
- your K with both ends of its interval, for both lines, and the verdict;
- whether you wrote your numbers down before you saw ours, and whether you had met our result before;
- for B, whether you wrote the program yourself or with an assistant, and which one;
- anything in the rules that can be read in two ways, and how you read it;
- your computer and the versions of Python, R and `pyarrow`;
- whether you know anybody in the project.

## What a check cannot settle

The threshold was our choice. The two pools also differ in subject, length and number of topics, so the result speaks of *another pool*, not of the source as the reason. How narrow the result is stands in [`results_hellaswag.md`](results_hellaswag.md).
