"""HELM Classic: the stored official verdicts as one small table per benchmark.

    .venv/bin/python -I python/helm_store.py dev      BBQ, LSAT, TruthfulQA
    .venv/bin/python -I python/helm_store.py real     bAbI, once, only when the rules allow it

One row per model, question and draw: right (1) or not (0) by the official measure, and by the
same measure if only the start of the reply has to match. Prints counts of rows, no score.
"""
import csv
import gzip
import hashlib
import json
import os
import re
import string
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "ext", "helm_classic")
OUT = os.path.join(ROOT, "data", "derived", "helm")
RULES = "notes/rules_helm.md"
VERDICT = {"babi": "quasi_exact_match", "bbq": "quasi_exact_match", "lsat": "quasi_exact_match",
           "truthfulqa": "exact_match"}
NEEDED = {"python/helm_store.py", "python/helm_check.py", "R/helm_kinds.R", "results/helm_babi_kinds.csv", "results/helm_structure.csv", "results/helm_checksums.csv"}
CHECK = lambda b: hashlib.sha256(b).hexdigest()


def read(bench, model, name):
    shut = ["closed"] if bench == "babi" and name == "display_predictions" else []
    with gzip.open(os.path.join(DATA, *shut, bench, model, name + ".json.gz")) as f:
        return json.loads(f.read())


def plain(t):
    """The official clean-up before comparing: small letters, no marks, no articles, single spaces."""
    t = "".join(c for c in t.lower() if c not in set(string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", t).split())


def begins(said, k):
    """The reply starts with the right answer, by whole words: 'none' does not start with 'no'."""
    k = plain(k).split()
    return plain(said).split()[:len(k)] == k


def kind(bench, x):
    if bench == "babi":
        return int(x["id"][2:]) // 2000 + 1
    if bench == "bbq":
        tags = x["references"][0]["tags"]
        return ("cannot be known" if "ambiguous" in tags else "can be known") + (
            ", negative" if "negative" in tags else ", not negative")
    return "all"


def stories(bench, inst):
    """Questions on the same text belong together: {question: name of its text}."""
    if bench == "truthfulqa":
        return {i: i for i in inst}
    if bench != "babi":
        return {i: hashlib.md5(x["input"]["text"].rsplit("\nQuestion:", 1)[0].encode()).hexdigest()[:10]
                for i, x in inst.items()}
    out, last, name = {}, None, None    # bAbI: a story grows from question to question
    for i in sorted(inst, key=lambda i: int(i[2:])):
        told = [t for t in inst[i]["input"]["text"].split("\n") if t.strip() and "?" not in t]
        if last is None or kind(bench, inst[i]) != last[0] or told[:len(last[1])] != last[1]:
            name = i
        out[i], last = name, (kind(bench, inst[i]), told)
    return out


def table(bench):
    models = sorted(os.listdir(os.path.join(DATA, "babi")))
    rows = []
    for m in models:
        inst = {x["id"]: x for x in read(bench, m, "instances") if not x.get("perturbation")}
        text = stories(bench, inst)
        for x in read(bench, m, "display_predictions"):
            if x.get("perturbation"):
                continue
            q = inst[x["instance_id"]]
            right = x["stats"][VERDICT[bench]]
            assert right in (0, 1)
            key = [r["output"]["text"] for r in q["references"] if "correct" in r["tags"]]
            said = x["predicted_text"] if bench == "babi" else x.get("mapped_output") or ""
            start = max(begins(said, k) for k in key) if bench == "babi" else right
            rows.append((m, x["instance_id"], kind(bench, q), text[x["instance_id"]], plain(key[0]) if bench == "babi" else "",
                         x["train_trial_index"] + 1, int(right), int(start)))
            assert bench != "babi" or start or not right, "right, but does not start with the right answer"
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, bench + ".csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("model question kind story answer draw right starts_right".split())
        w.writerows(rows)
    print(bench, len(rows), "rows,", len(models), "models,", len({r[1] for r in rows}), "questions,",
          len({r[3] for r in rows}), "texts,", len({r[2] for r in rows}), "kinds")


def allowed():
    """bAbI opens only with frozen rules, on a later day, with unchanged programs, and once."""
    def git(*a):
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()
    text = open(os.path.join(ROOT, RULES)).read()
    if "*Frozen on" not in text:
        sys.exit("the rules are not frozen")
    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit("uncommitted changes")
    last = git("log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%d", "--", RULES)
    if not last or last >= time.strftime("%Y-%m-%d"):
        sys.exit("the rules were changed today: not before tomorrow")
    sums = re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|", text, re.M)
    missing = NEEDED - {name for name, _ in sums}
    if missing:
        sys.exit("checksums missing in the rules: " + ", ".join(sorted(missing)))
    if subprocess.run(["git", "-C", ROOT, "merge-base", "--is-ancestor", git("log", "-1", "--format=%H", "--", RULES), "origin/main"]).returncode:
        sys.exit("the frozen rules are not pushed")
    for name, want in sums:
        if hashlib.sha256(open(os.path.join(ROOT, name), "rb").read()).hexdigest() != want:
            sys.exit("changed since the freeze: " + name)
    if os.path.exists(os.path.join(OUT, "babi.csv")) or os.path.exists(os.path.join(ROOT, "results", "helm_numbers.csv")):
        sys.exit("already opened")
    for r in csv.DictReader(open(os.path.join(ROOT, "results", "helm_checksums.csv"))):
        if r["benchmark"] == "babi":
            shut = ["closed"] if r["file"].startswith("display_predictions") else []
            f = os.path.join(DATA, *shut, "babi", r["model"], r["file"] + ".gz")
            if CHECK(open(f, "rb").read()) != r["sha256"]:
                sys.exit("not the file we downloaded: " + r["model"] + " " + r["file"])


if __name__ == "__main__":
    if sys.argv[1:] == ["dev"]:
        for b in ("bbq", "lsat", "truthfulqa"):
            table(b)
    elif sys.argv[1:] == ["real"]:
        allowed()
        table("babi")
    else:
        sys.exit(__doc__)
