"""The results page of the test on kinds of question, written before bAbI is opened.

    .venv/bin/python -I python/helm_page.py dry     on made-up verdicts, printed only
    .venv/bin/python -I python/helm_page.py real    notes/results_helm.md from results/helm_*

The sentences are those fixed in notes/rules_helm.md, section 4; the program puts in the numbers.
"""
import csv
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TASKS = ("one fact|two facts|three facts|two-way relations|three-way relations|yes or no|counting|lists|negation|"
         "not certain|he and she|and|they|before and after|deduction|induction|position|size|path|reasons").split("|")


def name(k):
    return "%s (kind %s)" % (TASKS[int(k) - 1], k)


def f(x, n=1):
    return ("%.*f" % (n, float(x))).replace("-", "−")


def page(at):
    num = {r["what"]: r for r in csv.DictReader(open(at + "numbers.csv"))}
    kinds = list(csv.DictReader(open(at + "kinds.csv")))
    said = dict(x.strip().split(": ", 1) for x in open(at + "verdict.txt") if ": " in x)
    first, second, top = said["first part"], said["second part"], said["kind that moves most"]
    miss_kind, miss_pair, miss = said["largest miss"].split(", ")
    K = lambda w: "%s points (%s to %s)" % (f(num[w]["K"]), f(num[w]["low"]), f(num[w]["high"]))
    Z = f(num["no shift at all"]["K"])
    G = float(num["gain of a kind from an example of its own"]["K"])
    share = round(100 * max(float(r["share"]) for r in kinds))
    never = "kinds that never have an example of their own"

    if first == "pass":
        s = ["On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question by "
             "different amounts, on average over 38 models. The average shift of the other kinds typically misses the shift of "
             "one kind by %s, more than the 2 points we allow; taking no shift at all would have missed it by %s. The kind that "
             "moved most on its own makes up %d%% of the squares. This does not separate the kind of a question from its "
             "difficulty or from its sort of answer." % (K("all kinds"), Z, share)]
        s.append({"pass": "This also holds among the 11 kinds that never had an example of their own: %s." % K(never),
                  "fail": "Among the 11 kinds that never had an example of their own it does not hold: %s. The kinds that moved "
                          "apart are among the nine that had one in some draw. With an example of its own, such a kind changed "
                          "by %s points on average (no test)." % (K(never), f(G))}.get(
                              second, "Among the 11 kinds that never had an example of their own this is not decided: %s." % K(never)))
        if float(num["yes and no count the same"]["K"]) <= 2:
            s.append("If yes and no count the same in the yes-or-no kinds, it is %s points: models say yes more or less often."
                     % f(num["yes and no count the same"]["K"]))
        if float(num["start of the reply counts"]["K"]) <= 2:
            s.append("If only the start of the reply has to match, it is %s points: part of it is the form of the reply."
                     % f(num["start of the reply counts"]["K"]))
    elif first == "fail":
        s = ["On bAbI, exchanging the five examples in the prompt (three sets of examples) moved the kinds of question alike to "
             "within 2 points on average: %s, on average over 38 models. Single kinds can be further off; the largest miss was "
             "%s points (%s), with the noise of its questions in it. Taking no shift at all would have missed by %s."
             % (K("all kinds"), f(miss), name(miss_kind), Z)]
    elif first == "undecided":
        s = ["The test did not decide: %s." % K("all kinds")]
        if float(num["all kinds"]["low"]) > 2:
            s.append("Without %s it is %s." % (name(top), K("without the kind that moves most")))
    else:
        s = ["bAbI is too noisy for a fair test; K is described: %s." % K("all kinds")]

    word = {"pass": "Passed", "fail": "Failed", "undecided": "Undecided"}
    o = ["# Do all kinds of question move together? bAbI in HELM Classic", "",
         "*Written by `python/helm_page.py`, which was finished before bAbI was opened. Rules, frozen on 30 December 2026: "
         "[`rules_helm.md`](rules_helm.md).*", "",
         "## Verdict", "",
         "| | |", "|---|---|",
         "| First part, all 20 kinds | **%s** |" % word.get(first, "No verdict, too noisy"),
         "| Second part, the 11 kinds that never had an example of their own | **%s** |" % word.get(
             second, "Not judged" if second == "not judged" else "No verdict, too noisy"), "",
         " ".join(s), "",
         "**By the rule in our plan of 29 December this test would have been stopped**, narrowly, because of the noise in one of "
         "the development benchmarks. The rule was changed and pushed before those files were opened. A reader who prefers the "
         "old rule should take the result as a description (rules, sections 5 and 9).", "",
         "*Opened without the waiting day.* The rules first asked for one. The owner dropped it after the freeze, to save time, "
         "before anything of bAbI had been read (rules, heading; log, D-071).", "",
         "*What it speaks for:* these 20 kinds, these three sets of examples and the average of these 38 models of 2020 to 2023. "
         "Not for single models, other sets of examples, other benchmarks, revised questions or models of 2026. We expected a "
         "pass in the first part and called it weak evidence beforehand; the second part was open.", "",
         "## All numbers", "", "Points. K is the typical miss of the average shift of the other kinds. Only the first four rows "
         "bear on the verdict.", "",
         "| | Kinds | K | 90% interval |", "|---|---|---|---|"]
    right = {"ai21": "AI21", "AlephAlpha": "Aleph Alpha", "anthropic": "Anthropic", "cohere": "Cohere",
             "microsoft": "Microsoft", "openai": "OpenAI", "writer": "Writer"}
    for w, r in num.items():
        if w.startswith("gain"):    # only the kinds that have one in some draws and none in others
            r = dict(r, kinds=sum("0" in x["own_examples"].split() and x["own_examples"] != "0 0 0" for x in kinds))
        if w.startswith("without ") and w.split(" ", 1)[1] in right:
            w = "without " + right[w.split(" ", 1)[1]]
        if w == "kinds dealt anew among questions of like level":
            w += " (no sentence rests on it)"
        o.append("| %s | %s | %s | %s |" % (w[0].upper() + w[1:], r["kinds"], f(r["K"]),
                                          "" if r["low"] in ("", "NA") else "%s to %s" % (f(r["low"]), f(r["high"]))))
    o += ["", "The rows \"average shift\" and \"gain\" are shifts and not misses.", "", "## Kind by kind", "",
          "Share of right answers in each draw, and how far the average shift of the other kinds misses the shift of this kind "
          "(noise of its questions still in it).", "",
          "| Kind | Questions | Own examples in draws 1, 2, 3 | Draw 1 | Draw 2 | Draw 3 | Miss 1 to 2 | Miss 1 to 3 | Miss 2 to 3 | Share of the squares |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(kinds, key=lambda r: int(r["kind"])):
        o.append("| %s | %s | %s | %s | %s%% |" % (
            TASKS[int(r["kind"]) - 1], r["questions"], r["own_examples"].replace(" ", ", "),
            " | ".join(f(r[c]) for c in ("draw 1", "draw 2", "draw 3", "miss 1 and 2", "miss 1 and 3", "miss 2 and 3")),
            f(100 * float(r["share"]), 0)))
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["dry"]:
        print("MADE-UP VERDICTS\n" + page(os.path.join(ROOT, "data", "derived", "helm", "dry_")))
    elif sys.argv[1:] == ["real"]:
        text = page(os.path.join(ROOT, "results", "helm_"))
        with open(os.path.join(ROOT, "notes", "results_helm.md"), "x") as g:
            g.write(text)
        print(text)
    else:
        sys.exit(__doc__)
