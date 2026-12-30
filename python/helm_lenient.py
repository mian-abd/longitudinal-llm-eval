"""bAbI after the opening, exploratory: a lenient verdict of our own beside the official one.

    .venv/bin/python -I python/helm_lenient.py
Right if the reply names the right answer and no other answer that occurs in this kind of question.
Writes data/derived/helm/babi_lenient.csv (as babi.csv, with the lenient verdict in `right`) and prints counts only.
"""
import collections
import csv
import importlib.util
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = importlib.util.spec_from_file_location("helm_store", os.path.join(ROOT, "python", "helm_store.py"))
store = importlib.util.module_from_spec(s)
s.loader.exec_module(store)
OUT = os.path.join(ROOT, "data", "derived", "helm")
PERSON = {"1", "11", "12", "13"}

if __name__ == "__main__":
    rows = list(csv.DictReader(open(os.path.join(OUT, "babi.csv"))))
    words = collections.defaultdict(set)
    for r in rows:
        words[r["kind"]] |= set(r["answer"].split())
    places = {w for k in PERSON for w in words[k]}
    said = {}
    for m in sorted({r["model"] for r in rows}):
        for x in store.read("babi", m, "display_predictions"):
            if not x.get("perturbation"):
                said[m, x["instance_id"], str(x["train_trial_index"] + 1)] = store.plain(x["predicted_text"])
    added, bare, of = 0, collections.Counter(), collections.Counter()
    with open(os.path.join(OUT, "babi_lenient.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        for r in rows:
            t, key = said[r["model"], r["question"], r["draw"]], set(r["answer"].split())
            named = set(re.findall(r"[a-z0-9]+", t)) & (words[r["kind"]] | (places if key & places else set()))
            right = int(r["right"] == "1" or named == key)
            added += right != int(r["right"])
            if r["kind"] in PERSON:
                of[r["draw"]] += 1
                bare[r["draw"]] += t in places
            w.writerow(dict(r, right=right))
    print("replies counted right in addition:", added, "of", len(rows))
    print("kinds that ask where a person is: replies that are one bare place, by draw:", {d: round(bare[d] / of[d], 3) for d in sorted(of)})
