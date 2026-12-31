# Check one of our tests yourself

*So far nobody outside this project has rerun any of our tests. This page is for the first person who wants to. It takes the HellaSwag test, because one number decides it and its data are public.*

**The claim.** A line is drawn through the results of many models on two pools of HellaSwag questions, ActivityNet and WikiHow. It then forecasts one model's WikiHow result from its ActivityNet result. The typical miss, beyond the noise of the questions, is **K = 1.90 points (1.57 to 2.35)**. The limit fixed beforehand was 1.5, so the verdict is *above*, narrowly. Rules, frozen before any score was read: [`rules_hellaswag.md`](rules_hellaswag.md).

There are two ways to check it. The second is worth more.

## A. Run our program on files you fetch yourself

You need a Mac or Linux, Python 3.9 to 3.12, R 4 with the package `data.table`, and about 70 MB of download from Hugging Face (no account).

```bash
git clone https://github.com/mian-abd/longitudinal-llm-eval.git
cd longitudinal-llm-eval
python3 -m venv .venv
.venv/bin/pip install pandas==2.3.3 numpy==2.0.2 pyarrow==21.0.0
.venv/bin/python -I python/hellaswag_store.py fetch
.venv/bin/python -I python/hellaswag_store.py real
```

The last command should say `written: 359 models, 10042 questions, real`. If it says `file changed`, your computer has packed the same verdicts in another way than ours; then use `.venv/bin/python -I python/hellaswag_table.py`, which compares the content.

The test refuses to run while our own result lies in the folder, so move that away first:

```bash
mkdir original
mv results/hellaswag_{numbers,control,curve}.csv results/hellaswag_verdict.txt original/
export RENV_CONFIG_AUTOLOADER_ENABLED=FALSE
Rscript -e 'if (!requireNamespace("data.table")) install.packages("data.table", repos = "https://cloud.r-project.org")'
Rscript R/hellaswag.R real
.venv/bin/python -I python/second_hellaswag.py
diff original/hellaswag_numbers.csv results/hellaswag_numbers.csv
```

The setting in the third line keeps R from installing every package of the project; this test needs only `data.table`. No output from `diff` means the same result to the last digit. The R program needs about eight minutes of processor time, which is under two minutes on a computer with 15 cores.

**What this shows:** that the published files give the published number. It does not show that the program does what the rules say.

## B. Write your own program from the rules

Please do this *before* reading `R/hellaswag.R`, `python/second_hellaswag.py` or the results page.

1. Do part A up to `written: 359 models`. You now have `data/derived/hellaswag/real.csv.gz` with the columns `model, id, right, plain`; `right` is the verdict that counts.
2. Two small tables go with it: `results/hellaswag_questions.csv` (source, part and unit of each question; questions of one unit stay together) and `results/hellaswag_models.csv` (who made each model).
3. Compute K and its limits from sections 4 and 5 of [`rules_hellaswag.md`](rules_hellaswag.md) and section 4, steps 1 to 7, of [`rules_mmbench.md`](rules_mmbench.md). Any language will do.

| ActivityNet to WikiHow | K | Lower limit | Upper limit |
|---|---|---|---|
| Straight line | 1.90 | 1.57 | 2.35 |
| Parabola | 1.89 | 1.54 | 2.38 |

We would call it the same result if K and both limits are within 0.05 points of these and the verdict is the same. Our two programs differ by less than 0.01. The blocks of questions are drawn at random, so the last digit may move.

## What to send us

Open an issue in this repository, whatever comes out. A result that differs is the most useful one. Please say:

- which part you did, A or B, and on what day;
- your K with both limits, for both lines, and the verdict;
- your computer and the versions of Python, R and `pyarrow`;
- anything in the rules that could be read in two ways, and how you read it;
- whether you had seen our result before, and whether you know anybody in the project.

## What a check cannot settle

The test is narrow: leaving out any one of four makers takes the lower limit just under 1.5. The two pools also differ in subject, length and number of topics, so the result speaks of *another pool*, not of the source as the reason ([`results_hellaswag.md`](results_hellaswag.md)).
