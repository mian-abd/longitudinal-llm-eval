"""Writes notes/results_mmbench.md from the result tables. Written before the opening and tried on made-up verdicts.

    .venv/bin/python -I python/mmbench_page.py dry|real
"""
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODE = sys.argv[1] if len(sys.argv) == 2 and sys.argv[1] in ("dry", "real") else sys.exit(__doc__)
SRC = os.path.join(ROOT, "results" if MODE == "real" else "data/derived/mmbench/dry")
OUT = os.path.join(ROOT, "notes/results_mmbench.md") if MODE == "real" else os.path.join(SRC, "results_mmbench.md")

n = pd.read_csv(os.path.join(SRC, "mmbench_numbers.csv")).set_index("row")
kinds = pd.read_csv(os.path.join(SRC, "mmbench_groups.csv"))
control = pd.read_csv(os.path.join(SRC, "mmbench_control.csv"))
text = open(os.path.join(SRC, "mmbench_verdict.txt")).read().splitlines()
verdict = next(x for x in text if x.startswith("verdict: ")).split(": ")[1]
say = text[text.index("verdict: " + verdict) + 1 + any(x.startswith("NOT USED") for x in text)]
main = n.loc["the test: added questions"]
rnd, mix = control[control.how == "random"], control[control.how == "mix"]
above = int((rnd.verdict == "above").sum())
faulty = any(x.startswith("NOT USED") for x in text)


def number(k, low, high):
    if pd.isna(k):
        return ""
    return ("not above noise (upper limit %.1f)" % max(high, 0)) if k <= 0 else "%.1f (%.1f to %.1f)" % (k, max(low, 0), high)


def table(names, head):
    rows = ["| %s | Models | Makers | Questions | K, points (limits) |" % head, "|---|---|---|---|---|"]
    for r in names:
        x = n.loc[r]
        rows.append("| %s | %d | %d | %d to %d | %s |" % (r, x.models, x.makers, x.common, x.target, number(x.K, x.low, x.high)))
    return rows


beside = list(n.index[n.kind == "beside"])
cats = [r for r in beside if r.startswith("without category")]
makers = [r for r in beside if r.startswith("without maker")]
rest = [r for r in beside if r not in cats + makers]
span = lambda rows: "%.1f to %.1f" % (n.loc[rows].K.min(), n.loc[rows].K.max())
meaning = {
    "above": "**What it says.** In this revision, keeping the same list of categories was not enough: the new questions placed single models differently from the questions that stayed. The test does not say why.",
    "below": "**What it says.** In this revision, new questions for the same list of categories placed single models as the old ones did. This fits the reading that the large misses in other sets come from the kind of question. It does not show it.",
    "undecided": "**What it says.** Nothing either way. The limits lie on both sides of 2 points, and this set is now used up."}[verdict]

page = ["# MMBench 1.0 to 1.1: what new questions do to a single model", "",
        "*Opened once, on 30 December 2026. Rules, frozen first: [`rules_mmbench.md`](rules_mmbench.md). Program: `R/mmbench.R`; page written by `python/mmbench_page.py`.*" if MODE == "real" else "*MADE-UP VERDICTS, only to try the program.*", "",
        "## The result", "", *(["**The verdict below is not used: the random control failed** (rules, section 6).", ""] if faulty else []), "**Verdict: %s.** %s" % (verdict, say), "", *([] if faulty else [meaning, ""]),
        "- In the whole score, of which the added questions are 22%%, that is %.1f points." % (.22 * max(main.K, 0)),
        "- %d models of %d makers. Before the noise of the questions is taken off, the typical miss is %.1f points; the noise is %.1f. The models themselves spread by %.1f points (standard deviation) on the added questions." % (main.models, main.makers, main.miss, main.noise, main.spread),
        "- On average over models the miss is %+.1f points: this is not about all models moving together." % main.mean_miss,
        "- Random control: %d common questions dealt out as if they were new, 200 times. K squared was %.1f on average and up to %.1f in 95%% of the draws; the test has %.1f. \"Above\" came out in %d draws. More than 10, or an average further than 1 from 0, would have voided the test." % (rnd.target.max(), rnd.K2.mean(), rnd.K2.quantile(.95), main.K * abs(main.K), above),
        "- The same with the categories of the added questions: K squared %.1f on average. That is what the other mix of categories does by itself." % mix.K2.mean(), "",
        "## The guards", "", "The same test without the maker that misses most, without each group of categories, and with the common questions weighted to the categories of the added ones:", "", *table(list(n.index[n.kind == "guard"]), "Guard"), "",
        "## Beside, without a verdict", "", *table(rest, "What"), "",
        "Without each of the 20 categories K is %s; without each maker that has two models or more, %s." % (span(cats), span(makers)), "",
        "| Groups of models, signed miss (foretold minus real) | Models | Points (90% limits) |", "|---|---|---|"]
for r in n.index[n.kind == "signed"]:
    x = n.loc[r]
    page.append("| %s | %d | %+.1f%s |" % (r, x.models, x.mean_miss, "" if pd.isna(x.low) else " (%+.1f to %+.1f)" % (x.low, x.high)))
page += ["", "## By kind of question", "", "The added questions of one kind, foretold from all common questions. Few questions each, so the limits are wide.", "",
         "| Kind | Added questions | Average miss | K, points (limits) |", "|---|---|---|---|"]
for x in kinds.itertuples():
    page.append("| %s | %d | %+.1f | %s |" % (("**%s**" % x.kind) if x.Index < 6 else x.kind.replace("_", " "), x.target, x.mean_miss, number(x.K, x.low, x.high)))
page += ["", "## How many questions separate no models", "", *["- " + x for x in text if x.split(":")[0] in ("identical", "added", "removed")], "",
         "## What this cannot show", "",
         "- Why the misses arise: the changed mix of categories, the subject of the new questions, or old questions that models had seen in training.",
         "- Whether new questions share a picture: the files do not say. If many do, the noise is larger than what we took off, and K is smaller."
         + (" The verdict \"above\" would hold until the squared noise were %.1f times as large." % ((main.low ** 2 + main.noise ** 2 - 4) / main.noise ** 2) if verdict == "above" else ""),
         "- Whether the two parts were run alike. For 90 models all replies to the common questions are equal in both files, so the old ones may be copies and only the new questions run later.",
         "- Anything about the models left out. The rules take out every model of OpenAI, Anthropic, Google, Meta, Mistral and xAI, because too many of their replies name no option.",
         "- Anything about noise between reruns or a changed prompt.",
         "- Anything about other benchmarks. This is one revision, with models from makers who often build on each other's work.", ""]
open(OUT, "w").write("\n".join(page))
print("wrote", os.path.relpath(OUT, ROOT))
