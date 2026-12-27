# When only the set-up changes, how much of the movement is shared by all models? 12 open models x 3,679 questions x 26 set-ups, public grid of arXiv 2608.21382 (MIT licence). Exploratory.
#   .venv/bin/python -I python/explore_harness_grid.py data/ext/fragility/repo/results/fragility/records results/rev_harness_grid.csv
import sys, os, json, glob, itertools
import numpy as np, pandas as pd
src, out = sys.argv[1:3]; R = []
for f in sorted(glob.glob(src + "/*.jsonl")):
    for l in open(f, encoding="utf-8"): x = json.loads(l); R.append((x["benchmark"], x["item_id"], x["model"], x["bits"]))
keys = sorted(R[0][3]); models = sorted({r[2] for r in R}); items = sorted({(r[0], r[1]) for r in R}); X = np.full((len(models), len(items), len(keys)), np.nan); mi = {m: i for i, m in enumerate(models)}; qi = {q: i for i, q in enumerate(items)}
for b, i, m, v in R: X[mi[m], qi[(b, i)], :] = [v[k] for k in keys]
print(len(models), "models", len(items), "questions", len(keys), "set-ups; missing", int(np.isnan(X).sum())); rng = np.random.default_rng(1); J = len(items); H = [rng.permutation(J) < J // 2 for _ in range(50)]
half = [100 * np.stack([X[:, h, :].mean(1), X[:, ~h, :].mean(1)]) for h in H]; full = 100 * X.mean(1); kind = lambda a, b: "how the answer is read" if a.split("|")[0] != b.split("|")[0] else "wording" if a.split("|")[1] != b.split("|")[1] and a.split("|")[2:] == b.split("|")[2:] else "order of options" if a.split("|")[1] == b.split("|")[1] else "wording and order"
O = []
for i, j in itertools.combinations(range(len(keys)), 2):
    d = full[:, i] - full[:, j]; v = np.mean([np.cov(h[0][:, i] - h[0][:, j], h[1][:, i] - h[1][:, j])[0, 1] for h in half]); s = np.sign(v) * abs(v) ** .5   # spread between models, question noise removed
    O.append((keys[i], keys[j], kind(keys[i], keys[j]), abs(d.mean()), s, np.mean(np.sign(d) == np.sign(d.mean()))))
O = pd.DataFrame(O, columns=["a", "b", "what_changed", "shared_move", "spread", "same_way"]); O.round(2).to_csv(out, index=False)
g = O.groupby("what_changed"); print(pd.DataFrame({"pairs": g.size(), "shared move, median": g.shared_move.median(), "90% quantile": g.shared_move.quantile(.9), "at least 2 points": g.shared_move.apply(lambda x: (x >= 2).mean()), "spread between models, median": g.spread.median(), "spread above shared move": g.apply(lambda x: (x.spread > x.shared_move).mean()), "models moving the same way": g.same_way.median()}).round(2).to_string())
