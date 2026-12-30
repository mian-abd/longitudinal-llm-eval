"""MMBench: is the key the same in every answer file? Looked at after the opening (notes/results_mmbench.md); it should have been done before.

    .venv/bin/python -I python/mmbench_keys.py        2 minutes
Writes results/mmbench_keys.csv: files whose key is empty or differs from the key most files have. Counts only, no key is printed.
"""
import importlib.util
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = importlib.util.spec_from_file_location("mmbench_store", os.path.join(ROOT, "python", "mmbench_store.py"))
store = importlib.util.module_from_spec(s)
s.loader.exec_module(store)


def key(job):
    model, lang, version = job
    try:
        d = store.sheet(model, lang, version, ["index", "answer", "split"])
    except FileNotFoundError:
        return job, None, None
    k = d.answer.fillna("").astype(str).str.strip().str.upper()
    return job, dict(zip(d["index"], k)), dict(zip(d["index"], d.split))


if __name__ == "__main__":
    models = pd.read_csv(os.path.join(ROOT, "results", "mmbench_models.csv"), keep_default_na=False).model
    jobs = [(m, l, v) for m in models for l in ("EN", "CN") for v in ("old", "new")]
    with ProcessPoolExecutor(12) as pool:
        got = [g for g in pool.map(key, jobs, chunksize=4) if g[1]]
    out = []
    for lang in ("EN", "CN"):
        for version in ("old", "new"):
            files = [(j[0], k, sp) for j, k, sp in got if j[1:] == (lang, version)]
            votes = {}
            for _, k, _ in files:
                for i, a in k.items():
                    if a:
                        votes.setdefault(i, Counter())[a] += 1
            best = {i: c.most_common(1)[0][0] for i, c in votes.items()}
            for m, k, sp in files:
                empty = [i for i, a in k.items() if not a]
                other = [i for i, a in k.items() if a and a != best[i]]
                if empty or other:
                    out.append(dict(model=m, language=lang, version=version, rows=len(k), empty=len(empty), empty_in_test=sum(sp[i] == "test" for i in empty), other_key=len(other), questions_other=len({i % store.ROTATED for i in other})))
            print(lang, version, "files", len(files), "with an empty or other key", sum(o["language"] == lang and o["version"] == version for o in out))
    d = pd.DataFrame(out)
    d.to_csv(os.path.join(ROOT, "results", "mmbench_keys.csv"), index=False)
    print(d.sort_values("empty", ascending=False).head(8).to_string(index=False))
    print(d.groupby(["language", "version", "other_key", "questions_other"]).size())
