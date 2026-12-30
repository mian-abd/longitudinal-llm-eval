"""HELM Classic: are the files what the plan needs? Identifiers, settings and prompts only.

    .venv/bin/python -I python/helm_check.py

From the files with replies it reads the identifier, the draw, whether there is a reply, the
names of the stored measures and two technical counts (examples in the prompt, prompt cut or
not). It reads no verdict, prints no reply and no question. Table: results/helm_structure.csv,
kinds of bAbI: results/helm_babi_kinds.csv.
"""
import collections
import concurrent.futures as cf
import csv
import gzip
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "ext", "helm_classic")
BENCH = {"babi": 1000, "bbq": 1000, "lsat": 461, "truthfulqa": 654}
TASKS = ("one fact|two facts|three facts|two-way relations|three-way relations|yes or no|counting|lists|negation|"
         "not certain|he and she|and|they|before and after|deduction|induction|position|size|path|reasons").split("|")


def read(bench, model, name):
    shut = ["closed"] if bench == "babi" and name == "display_predictions" else []
    with gzip.open(os.path.join(DATA, *shut, bench, model, name + ".json.gz")) as f:
        return json.loads(f.read())


def mark(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def one(job):
    """Everything about one run, as counts and fingerprints. TruthfulQA: only unchanged questions."""
    bench, model = job
    spec = read(bench, model, "run_spec")["adapter_spec"]
    inst = [x for x in read(bench, model, "instances") if not x.get("perturbation")]
    reqs = [x for x in read(bench, model, "display_requests") if not x.get("perturbation")]
    pred = [x for x in read(bench, model, "display_predictions") if not x.get("perturbation")]
    ask = {(x["instance_id"], x["train_trial_index"]): x["request"]["prompt"] for x in reqs}
    got = {(x["instance_id"], x["train_trial_index"]): x for x in pred}
    verdict = "exact_match" if bench == "truthfulqa" else "quasi_exact_match"
    return dict(
        benchmark=bench, model=model, questions=len(inst), draws=len({t for _, t in ask}),
        requests=len(reqs), doubles=len(reqs) - len(ask) + len(pred) - len(got),
        replies=sum(isinstance(x.get("predicted_text"), str) for x in pred),
        same_keys=int(set(ask) == set(got) == {(x["id"], t) for x in inst for t in range(3)}),
        with_verdict=sum(verdict in x["stats"] for x in pred),
        five_examples=sum(x["stats"].get("num_train_instances") == 5 for x in pred),
        cut=sum(bool(x["stats"].get("prompt_truncated")) for x in pred),
        empty=sum(x.get("predicted_text") == "" for x in pred),
        max_tokens=spec["max_tokens"], temperature=spec["temperature"],
        questions_mark=mark(json.dumps(sorted((x["id"], x["input"]["text"], json.dumps(x["references"], sort_keys=True))
                                              for x in inst))),
        prompts_mark=mark(json.dumps(sorted((*k, v) for k, v in ask.items()))))


def kind_by_id(i):
    """bAbI: the official program numbers 2,000 questions of each kind in a row."""
    return int(i[2:]) // 2000 + 1


def kind_by_text(t):
    """The same from the text alone; needed for the examples, whose numbers are not stored.
    0 where the text does not settle it: some stories of kinds 6, 9 and 10 are plain moves only."""
    t = re.sub(r"^\s*Passage: ?", "", t.strip())
    *story, q = [x.strip() for x in t.split("\n") if x.strip()]
    q = re.sub(r"^Question: ?", "", q)
    s = " ".join(story)
    if q.startswith("How many"): return 7
    if q.startswith("How do you go"): return 19
    if q.startswith("What color"): return 16
    if re.match(r"Why did|Where will", q): return 20
    if re.match(r"What is \w+ (carrying|afraid)", q): return 8 if "carrying" in q else 15
    if q.startswith("What is"): return 4
    if re.match(r"Who |What did", q): return 5
    if re.match(r"Does the .* fit|Is the .* (fit|bigger|smaller)", q): return 18
    if q.startswith("Is the"): return 17
    if q.startswith("Where was"): return 3 if q.startswith("Where was the") else 14
    if q.startswith("Is "):
        if re.search(r"\b(Bill|Julie|Fred)\b", s): return 10
        if re.search(r"\b(Daniel|Sandra|John)\b", s):
            if re.search(r" is (in|not in|no longer in) ", s): return 9
            if re.search(r"\b(milk|apple|football)\b", s): return 6
        return 0
    if q.startswith("Where is the"): return 2
    if q.startswith("Where is"):
        if re.search(r"\b(they)\b", s): return 13
        if re.search(r"\b(he|she)\b", s): return 11
        return 12 if re.search(r"^\w+ and \w+ |\. \w+ and \w+ ", s) else 1


def main():
    models = sorted(os.listdir(os.path.join(DATA, "babi")))
    jobs = [(b, m) for b in BENCH for m in models]
    with cf.ProcessPoolExecutor(10) as ex:
        rows = list(ex.map(one, jobs, chunksize=4))
    with open(os.path.join(ROOT, "results", "helm_structure.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0])
        w.writeheader()
        w.writerows(rows)
    for b, n in BENCH.items():
        r = [x for x in rows if x["benchmark"] == b]
        ok = all(x["questions"] == n and x["draws"] == 3 and x["same_keys"] and not x["doubles"]
                 and x["replies"] == x["with_verdict"] == x["five_examples"] == 3 * n and not x["cut"] for x in r)
        print("%-11s %d models, %d questions x 3 draws | complete, five examples, nothing cut: %s | sets of questions: %d | "
              "sets of prompts: %d | tokens %s | empty replies over 1%%: %s" % (
                  b, len(r), n, ok, len({x["questions_mark"] for x in r}), len({x["prompts_mark"] for x in r}),
                  dict(collections.Counter(x["max_tokens"] for x in r)),
                  {x["model"]: round(x["empty"] / 3 / n, 3) for x in r if x["empty"] > .03 * n}))
        if not ok:
            print("   not complete:", [(x["model"], x["replies"], x["with_verdict"], x["five_examples"], x["cut"]) for x in r
                                       if not (x["replies"] == x["with_verdict"] == x["five_examples"] == 3 * n and not x["cut"])][:8])

    inst = read("babi", models[0], "instances")
    both = [(kind_by_id(x["id"]), kind_by_text(x["input"]["text"])) for x in inst]
    print("bAbI: kind from the text against kind by number: %d wrong, %d not settled, of %d" % (
        sum(a != b and b != 0 for a, b in both), sum(b == 0 for _, b in both), len(both)))
    number = collections.Counter(kind_by_id(x["id"]) for x in inst)
    reqs = read("babi", models[0], "display_requests")
    draws = []
    for t in range(3):
        start = os.path.commonprefix([x["request"]["prompt"] for x in reqs if x["train_trial_index"] == t])
        blocks = [b for b in re.split(r"\n*Answer: .*\n*", start) if "Question:" in b]
        draws.append([kind_by_text(b) for b in blocks])
        if len(blocks) != 5 or 0 in draws[-1]:
            raise SystemExit("examples of draw %d not settled" % (t + 1))
        print("draw", t + 1, "kinds of the five examples:", draws[-1])
    with open(os.path.join(ROOT, "results", "helm_babi_kinds.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("kind name questions examples_draw1 examples_draw2 examples_draw3".split())
        w.writerows([k, TASKS[k - 1], number[k]] + [d.count(k) for d in draws] for k in range(1, 21))


if __name__ == "__main__":
    main()
