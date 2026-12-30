"""MMBench: is an identical question asked with the same picture? Blind: compares each model's two replies, never with the key.

    .venv/bin/python -I python/mmbench_pictures.py
For models whose replies are mostly equal, the share that changed its reply, question by question. A changed picture would change the reply of most of them.
"""
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

RAW = "data/ext/mmbench/raw"


def changed(m):
    a, b = (pd.read_excel(f"{RAW}/{m}__{v}.xlsx", engine="openpyxl", usecols=["index", "prediction"], keep_default_na=False)
            .set_index("index").prediction.astype(str).str.strip() for v in ("MMBench", "MMBench_V11"))
    k = a.index.intersection(b.index)
    return m, (a[k] != b[k])


if __name__ == "__main__":
    r = pd.read_csv("results/mmbench_models.csv")
    use = r[(r.readable >= .95) & (r.same_reply >= .9) & (r.same_reply < 1)].model.tolist()
    with ProcessPoolExecutor(12) as ex:
        d = pd.DataFrame(dict(ex.map(changed, use)))
    d["question"] = d.index.astype(int) % 1000000
    q = d.groupby("question").max().mean(axis=1)
    print(len(use), "models with some, but few, changed replies;", len(q), "identical questions")
    print("share of these models that changed a reply, by question:", q.quantile([.5, .9, .99, .999, 1]).round(3).to_dict())
    print("questions on which more than half changed:", int((q > .5).sum()), "| more than a quarter:", int((q > .25).sum()))
