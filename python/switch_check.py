"""Exploratory. A model is replaced after a paired test on n questions said "not worse by more than MARGIN points" (one-sided 5%). How often is that wrong
if the real use looks like ANOTHER pool of questions? Counted among pairs where the new model really is worse by MARGIN or more on the target.
Control: the same test on questions drawn from the target itself, where at most about 5% may be wrong.
  .venv/bin/python python/switch_check.py      Writes results/switch_check.csv"""
from profile_check import *
DRAWS = 200
def go(job):
    name, margin, who = job; X, Y, _, _, f = load(name); y = 100 * Y.mean(1); m = len(f); drop = y[:, None] - y[None, :]          # old (row) minus new (column) on the target
    pair = ~np.eye(m, dtype=bool); same = f[:, None] == f[None, :]; pair &= same if who == "same developer" else ~same
    bad = pair & (drop >= margin); near = bad & (drop < margin + 2); w = 1 / np.maximum(1, np.array([[(f == a).sum() * (f == b).sum() for b in f] for a in f])); rows = []; rng = np.random.default_rng(5)
    for n in (100, 300, 1000, 3000):
        for src, Z in (("other pool", X), ("same pool", Y)):
            if n > Z.shape[1]: continue
            tot = np.zeros((m, m))
            for _ in range(DRAWS):
                S = Z[:, rng.choice(Z.shape[1], n, replace=True)]; p = S.mean(1); G = S @ S.T / n; d = p[:, None] - p[None, :]; v = (p[:, None] + p[None, :] - 2 * G - d ** 2) / n; tot += 100 * (-d - 1.645 * np.sqrt(np.maximum(v, 0))) > -margin
            r = tot / DRAWS; rows.append(dict(set=name, margin=margin, pairs=who, n=n, tested_on=src, wrong_all=100 * r[bad].mean(), wrong_near=100 * r[near].mean(), wrong_near_developers=100 * np.average(r[near], weights=w[near]), pairs_near=int(near.sum()), said_safe=100 * r[pair].mean()))
    return rows
if __name__ == "__main__":
    jobs = [(s, d, w) for s in SETS for d in (2,) for w in ("same developer", "other developer")]
    with ProcessPoolExecutor(12) as pool: R = pd.DataFrame([r for z in pool.map(go, jobs) for r in z])
    R.round(2).to_csv("results/switch_check.csv", index=False); pd.set_option("display.width", 220); print(R[R.n.isin([300, 3000])].round(1).to_string())
