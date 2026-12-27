"""Turn the downloaded files of the three building sets into plain tables: IDs, answers right or wrong, nothing else.

Run from the repository root, isolated from the folder of the downloads:
    .venv/bin/python -I python/prep_building.py data/ext data/derived/building
CIFAR-10 / CIFAR-10.1 (Recht et al.), LiveCodeBench release v6, SWE-bench full test part with its Verified and Lite subsets.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)


def save(d, name):
    d.to_csv(f"{out}/{name}.csv.gz", index=False)
    print(name, d.shape)


# --- CIFAR: one row per picture, one column per classifier -------------------------------------------------
labels = {"original": pq.read_table(f"{src}/cifar101/cifar10_test.parquet", columns=["label"]).to_pandas().label.to_numpy()}
for v in ("v4", "v6"):
    labels[v] = np.load(f"{src}/cifar101/datasets/cifar10.1_{v}_labels.npy", allow_pickle=False)
for v, y in labels.items():
    cols = {"label": y}
    for f in sorted(glob.glob(f"{src}/cifar101/model_predictions/{v}_predictions/*.json")):
        p = np.array(json.load(open(f)), dtype=float).ravel()
        assert len(p) == len(y) and np.all(p == p.astype(int)) and p.min() >= 0 and p.max() <= 9, f
        cols[os.path.basename(f).replace("_predictions.json", "").replace(".json", "")] = (p == y).astype(int)
    assert len(cols) == 31
    save(pd.DataFrame(cols), f"cifar_{v}")

# --- LiveCodeBench: share of ten generated programs that pass ----------------------------------------------
b = f"{src}/livecodebench"
new, old = (pd.DataFrame(json.load(open(f"{b}/{n}.json"))["performances"]) for n in ("performances_generation", "v5"))
new["kept"] = new.question_id.isin(old.question_id)
new["share"] = new["pass@1"] / 100
new["month"] = pd.to_datetime(new.date, unit="ms").dt.strftime("%Y-%m")
assert not new.duplicated(["model", "question_id"]).any() and new.groupby("model").size().eq(1055).all()
save(new[["model", "question_id", "share", "kept", "month", "difficulty", "platform"]], "livecodebench_v6")
old = old.drop_duplicates(["model", "question_id"])
save(old.assign(share=old["pass@1"] / 100)[["model", "question_id", "share"]], "livecodebench_v5")

# --- SWE-bench: solved or not, per system ------------------------------------------------------------------
ids = {n: pq.read_table(f"{src}/swebench/{n}.parquet", columns=["instance_id", "repo"]).to_pandas() for n in ("full_test", "verified", "lite")}
q = ids["full_test"].assign(verified=lambda d: d.instance_id.isin(ids["verified"].instance_id), lite=lambda d: d.instance_id.isin(ids["lite"].instance_id))
assert q.verified.sum() == 500 and q.lite.sum() == 300 and len(q) == 2294
for f in sorted(glob.glob(f"{src}/swebench/evaluation/test/*/results/results.json")):
    solved = json.load(open(f))["resolved"]
    name = f.split("/")[-3]
    outside = len(set(solved) - set(q.instance_id))
    if outside:
        print("solved tasks that are not in the test part, ignored:", name, outside)
    q[name] = q.instance_id.isin(solved).astype(int)
save(q, "swebench_full")
