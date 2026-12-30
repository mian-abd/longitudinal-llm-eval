"""MMBench 1.0 to 1.1, everything that is settled before a score is read. The key ("answer") is never loaded.

    .venv/bin/python -I python/mmbench_blind.py        about a minute
Writes results/mmbench_questions.csv (id, part, category, group of categories, copies, split, unit, wording: numbers only)
       results/mmbench_replies.csv   (per model and language: equal replies, questions lost to reading, bare letters)
       results/mmbench_checksums.csv (the answer files as downloaded)
Prints counts only.
"""
import csv
import glob
import hashlib
import importlib.util
import os
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = importlib.util.spec_from_file_location("mmbench_store", os.path.join(ROOT, "python", "mmbench_store.py"))
store = importlib.util.module_from_spec(s)
s.loader.exec_module(store)

GROUPS = {  # the six middle groups of the benchmark's own paper
    "coarse perception": "image_style image_scene image_emotion image_quality image_topic",
    "fine perception, one object": "object_localization attribute_recognition celebrity_recognition ocr",
    "fine perception, several objects": "spatial_relationship attribute_comparison action_recognition",
    "attribute reasoning": "physical_property_reasoning function_reasoning identity_reasoning",
    "relation reasoning": "social_relation nature_relation physical_relation",
    "logic reasoning": "future_prediction structuralized_imagetext_understanding"}
GROUP = {c: g for g, cs in GROUPS.items() for c in cs.split()}


def questions():
    """One row per question. Unit: questions with the same picture address or the same hint are never separated."""
    a = store.sheet("AKI", "EN", "old", ["index", "question", "hint", "category", "source", "split"])
    b = store.sheet("AKI", "EN", "new", ["index", "question", "hint", "category", "split"])
    out = []
    for d, other, name in ((a, b, "removed"), (b, a, "added")):
        n = d.groupby(d["index"] % store.ROTATED).size()
        d = d[d["index"] < store.ROTATED].copy()
        d["copies"] = n[d["index"]].values
        d["part"] = ["identical" if i in set(other["index"]) else name for i in d["index"]]
        out.append(d)
    q = pd.concat([out[0], out[1][out[1].part == "added"]], ignore_index=True)
    q["source"] = q.source.fillna("").astype(str).str.strip()
    address = q.source.where(q.source.str.startswith(("http", "data:image")), "")
    hint = q.hint.astype(str).str.strip().replace("nan", "")
    parent = list(range(len(q)))

    def top(i):
        while parent[i] != i:
            i = parent[i]
        return i
    for col in (address, hint):
        for _, g in q[col != ""].groupby(col[col != ""]):
            for i in g.index[1:]:
                parent[top(i)] = top(g.index[0])
    q["unit"] = [int(q["index"][top(i)]) for i in range(len(q))]
    q["wording"] = q.groupby([q.question.astype(str).str.strip().str.lower(), "category"])["index"].transform("min")
    q["group"] = q.category.map(GROUP)
    q["school"] = q.source.isin(["scienceqa", "reasoning"]).astype(int)
    assert q.group.notna().all() and not q["index"].duplicated().any()
    return q[["index", "part", "category", "group", "copies", "split", "school", "unit", "wording"]].rename(columns={"index": "id"})


def replies(job):
    model, lang = job
    q = QUESTIONS.set_index("id").part
    got = {}
    for v in ("old", "new"):
        d = store.sheet(model, lang, v, ["index", *"ABCD", "prediction"])
        d["letter"] = [store.letter(p, o) for p, o in zip(d.prediction, store.options(d))]
        d["bare"] = d.prediction.astype(str).str.strip().str.fullmatch(r"\(?[A-D][.):]?\)?")
        d["part"] = q[d["index"] % store.ROTATED].values
        got[v] = d
    k = [got[v][got[v].part == "identical"].set_index("index").prediction.astype(str).str.strip() for v in got]
    r = dict(model=model, language=lang, equal=(k[0] == k[1][k[0].index]).mean())
    for part, v in (("identical", "new"), ("added", "new"), ("removed", "old")):
        d = got[v][got[v].part == part]
        r["lost_" + part] = d.letter.isna().groupby(d["index"] % store.ROTATED).any().mean()
        r["bare_" + part] = d.bare.mean()
    return {k: round(x, 4) if isinstance(x, float) else x for k, x in r.items()}


def mark(path):
    return os.path.basename(path), hashlib.sha256(open(path, "rb").read()).hexdigest()


QUESTIONS = questions()

if __name__ == "__main__":
    QUESTIONS.to_csv(os.path.join(ROOT, "results", "mmbench_questions.csv"), index=False)
    print(pd.crosstab(QUESTIONS.group, QUESTIONS.part).to_string())
    n = QUESTIONS.unit.value_counts()
    for p in ("identical", "removed", "added"):
        u = QUESTIONS[QUESTIONS.part == p].unit.value_counts()
        print(p, u.sum(), "questions,", len(u), "units, effective", round(u.sum() ** 2 / (u ** 2).sum()), "| largest", u.max())
    print("units over two parts:", int((QUESTIONS.groupby("unit").part.nunique() > 1).sum()))
    jobs = [(m, lang) for lang in ("EN", "CN") for m in store.models(lang)]
    with ProcessPoolExecutor(12) as ex:
        r = pd.DataFrame(ex.map(replies, jobs, chunksize=4))
        marks = sorted(ex.map(mark, glob.glob(os.path.join(store.RAW, "*.xlsx")), chunksize=8))
    r.to_csv(os.path.join(ROOT, "results", "mmbench_replies.csv"), index=False)
    with open(os.path.join(ROOT, "results", "mmbench_checksums.csv"), "w", newline="") as f:
        csv.writer(f).writerows([("file", "sha256"), *marks])
    e = r[r.language == "EN"]
    lost = e[["lost_identical", "lost_added", "lost_removed"]].max(axis=1)
    print(len(jobs), "pairs of files,", len(marks), "checksums; English: at least 90% equal", int((e.equal >= .9).sum()),
          "| at most 2% lost in every part", int((lost <= .02).sum()), "| both", int(((e.equal >= .9) & (lost <= .02)).sum()))
