"""Data-quality checks on the 40 pilot models. Quality only: changed and unchanged
questions are never compared here, because the criteria are not frozen yet.
Output: results/pilot_quality.csv, one row per model.
"""
import csv, glob, gzip, json
from collections import Counter

import numpy as np
import pyarrow.parquet as pq

runs1 = {r["model"]: r for r in csv.DictReader(open("results/shared_models_mmlu_runs.csv"))}
runs2 = {r["model"]: r for r in csv.DictReader(open("results/shared_models_runs.csv"))}
prec1 = {r["model"]: r["v1_precision"] for r in csv.DictReader(open("results/shared_models_weights.csv"))}
pilot = list(csv.DictReader(open("results/pilot_models.csv")))
read = lambda f: list(csv.DictReader(gzip.open(f, "rt")))
X1, X2, out = [], [], []
for p in pilot:
    m, n = p["model"], p["model"].replace("/", "__")
    a = read(f"data/runs/mmlu/{n}__{runs1[m]['run']}.csv.gz")
    b = read(f"data/runs/mmlu_pro/{n}__{runs2[m]['run']}.csv.gz")
    assert len(a) == 14042 and len(b) == 12032
    assert [int(r["row_idx"]) for r in a] == list(range(14042))
    x, y = np.array([int(r["correct"]) for r in a]), np.array([int(r["correct"]) for r in b])
    subj = {}
    for r, v in zip(a, x):
        subj.setdefault(r["subject"], []).append(v)
    s1 = 100 * np.mean([np.mean(v) for v in subj.values()])
    lp = np.array([[float(r["lp_" + l]) for l in "ABCD"] for r in a])
    lp2 = [[float(r["lp_" + l]) for l in "ABCDEFGHIJ"[:int(r["n_options"])]] for r in b]
    assert np.isfinite(lp).all() and all(np.isfinite(v).all() for v in lp2)
    guess = np.array([1 / int(r["n_options"]) for r in b])
    z = (y.sum() - guess.sum()) / np.sqrt((guess * (1 - guess)).sum())
    s2 = 100 * y.mean()
    X1.append(x), X2.append(y)
    out.append(dict(model=m, band=p["band"], mmlu=round(s1, 3), mmlu_gap=round(s1 - float(p["mmlu"]), 3),
                    pro=round(s2, 3), pro_gap=round(s2 - float(p["mmlu_pro"]), 3),
                    ties_mmlu=round(100 * np.mean([len(set(v)) and (v == v.max()).sum() > 1 for v in lp]), 1),
                    ties_pro=round(100 * np.mean([r["tied"] == "1" for r in b]), 1),
                    a_share_mmlu=round(100 * np.mean([r["pred"] == "A" for r in a]), 1),
                    a_share_pro=round(100 * np.mean([r["pred"] == "A" for r in b]), 1),
                    cut_mmlu=round(100 * np.mean([int(r["truncated"]) > 0 for r in a]), 1),
                    z_above_guessing_pro=round(z, 1), precision_mmlu=prec1[m],
                    precision_pro=runs2[m]["dtype"], release=runs2[m]["release"], harness=runs2[m]["harness"]))
with open("results/pilot_quality.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys())
    w.writeheader()
    w.writerows(out)
X1, X2 = np.array(X1), np.array(X2)
col = lambda k: np.array([r[k] for r in out], float)
print("largest gap from published:", abs(col("mmlu_gap")).max(), abs(col("pro_gap")).max())
print(f"guessing score on Pro: {100 * guess.mean():.2f}")
print("not clearly above guessing on Pro (z<3):", [(r["model"], r["pro"]) for r in out if r["z_above_guessing_pro"] < 3])
for k in ("ties_mmlu", "ties_pro", "a_share_mmlu", "a_share_pro", "cut_mmlu"):
    print(k, "median", np.median(col(k)), "max", col(k).max(), out[int(col(k).argmax())]["model"])
print("over 10% ties on Pro:", [(r["model"], r["ties_pro"]) for r in out if r["ties_pro"] > 10])
print("any MMLU prompt cut:", [(r["model"], r["cut_mmlu"]) for r in out if r["cut_mmlu"] > 0])
print("precision differs:", [(r["model"], r["precision_mmlu"], r["precision_pro"]) for r in out if r["precision_mmlu"] != r["precision_pro"]])
for name, X in (("MMLU", X1), ("Pro", X2)):
    k = X.shape[1]
    p = X.mean(0)
    print(name, "KR-20", round(k / (k - 1) * (1 - (p * (1 - p)).sum() / X.sum(1).var()), 4),
          "| nobody right", int((p == 0).sum()), "| all right", int((p == 1).sum()))
    C = np.corrcoef(X)
    i, j = np.triu_indices(len(X), 1)
    top = np.argsort(-C[i, j])[:4]
    print("  most alike:", [(pilot[i[t]]["model"], pilot[j[t]]["model"], round(C[i[t], j[t]], 2),
                             f"{100 * (X[i[t]] == X[j[t]]).mean():.0f}% same") for t in top])
print("rank agreement of MMLU and Pro totals:", round(np.corrcoef(col("mmlu").argsort().argsort(), col("pro").argsort().argsort())[0, 1], 3))
d = glob.glob("data/items/mmlu_pro_versions/241199e1/data/*.parquet")
t, v = [pq.read_table(next(f for f in d if k in f)).to_pylist() for k in ("test", "valid")]
size = lambda r: len(r["question"]) + sum(len(o) + 4 for o in r["options"]) + 9
shots = sum(size(r) + 2 for r in v[:5])
L = np.array([shots + size(r) for r in t])
print("Pro prompt characters: examples", shots, "median", int(np.median(L)), "max", L.max())
for c in (1024, 2048, 4096):
    print(f"  share over {c} tokens at 3.0 / 3.5 / 4.0 characters each:", [round(100 * (L / q > c).mean(), 1) for q in (3, 3.5, 4)])
