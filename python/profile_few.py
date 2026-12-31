"""Second part of notes/profile_check_plan.md: what are a few answered questions of the second set worth beside, or instead of, thousands of answers on the first? Exploratory.
  .venv/bin/python python/profile_few.py      Writes results/profile_few.csv (error by number of questions) and results/profile_gain.csv (gain of profiles with limits over developers)"""
from profile_check import *
NS = [0, 25, 50, 100, 200, 400]; DRAWS = 8
def part(job):                                     # one set, one number of questions
    name, n = job; X, Y, cx, cy, f = load(name); nx, ny = X.shape[1], Y.shape[1]; x, y = X.mean(1), Y.mean(1); lx, ly = lo(x, nx), lo(y, ny); w = weights(f); G = X @ X.T; one = np.ones(len(f)); E = {}
    for d in range(DRAWS if n else 1):
        rng = np.random.default_rng(1000 * d + n); s = Y[:, rng.choice(ny, n, replace=False)].mean(1) if n else None; ls = lo(s, n) if n else None; base = {"new answers alone, plain share": None}
        if n: base["new answers alone"] = [one, ls]; base["old answers, line, and new answers"] = [one, lx, ls]; base["old answers, profile, and new answers"] = [one, lx, ls]
        else: base = {"old answers, line, and new answers": [one, lx], "old answers, profile, and new answers": [one, lx]}
        for k, cols in base.items():
            if cols is None: p = s
            else:
                A = np.column_stack(cols); p = np.zeros(len(f))
                for g in np.unique(f):
                    tr = f != g; q = hat(A, w, tr) @ ly
                    if "profile" in k: r = ly - q; K = similar(G, lx, w, tr); l = choose(K, r, w, f, tr); q = q + (ridge(K, r, w, tr, l) if l else 0)
                    p[~tr] = ex(q)[~tr]
            E.setdefault(k, []).append(mean_dev((100 * (p - y)) ** 2, f))
    return [dict(set=name, new_questions=n, way=k, error=np.sqrt(np.mean(v))) for k, v in E.items()]
def gain(name):                                    # raw error with and without the profile, and the limits of the ratio when one developer at a time is left out
    X, Y, cx, cy, f = load(name); nx, ny = X.shape[1], Y.shape[1]; x, y = X.mean(1), Y.mean(1); out = []; u = np.unique(f); G_ = len(u)
    e = {m: (100 * (predict(table(X, cx, m), x, y, nx, ny, f, m)[0] - y)) ** 2 for m in ["line", "categories", "all answers"] if m != "categories" or len(np.unique(cx)) > 1}
    for m in list(e)[1:]:
        a, b = (np.array([e[k][f == z].mean() for z in u]) for k in (m, "line")); g = .5 * np.log(a.mean() / b.mean()); j = np.array([.5 * np.log(np.delete(a, i).mean() / np.delete(b, i).mean()) for i in range(G_)]); s = np.sqrt((G_ - 1) / G_ * ((j - j.mean()) ** 2).sum()); from_t = 2.02 if G_ > 30 else 2.18
        out.append(dict(set=name, method=m, error_line=np.sqrt(b.mean()), error=np.sqrt(a.mean()), cut=100 * (1 - np.exp(g)), low=100 * (1 - np.exp(g + from_t * s)), high=100 * (1 - np.exp(g - from_t * s)), developers_better=int((a < b).sum()), developers=G_))
    # how many plain new questions give the same error as the line, and as the profile
    v = mean_dev(1e4 * y * (1 - y), f)
    for o in out: o["worth_line"] = v / o["error_line"] ** 2; o["worth"] = v / o["error"] ** 2
    return out
if __name__ == "__main__":
    S = SETS[:6]
    with ProcessPoolExecutor(12) as pool: g = [r for z in pool.map(gain, S) for r in z]; R = pd.DataFrame([r for z in pool.map(part, [(s, n) for n in NS[::-1] for s in S[::-1]]) for r in z])
    g = pd.DataFrame(g); g.round(2).to_csv("results/profile_gain.csv", index=False); R.round(3).to_csv("results/profile_few.csv", index=False); pd.set_option("display.width", 220); print(g.round(1).to_string()); print(R.pivot_table(index=["set", "way"], columns="new_questions", values="error").round(2).to_string())
