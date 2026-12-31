"""Does a model's answer pattern on one set of questions foretell which way it misses on another? Plan: notes/profile_check_plan.md (exploratory).
Run from the repository root after Rscript R/export_profile.R:  .venv/bin/python python/profile_check.py        Writes results/profile_check.csv
All methods work on the table of similarities between models (answers times answers), so each fit is a small system of equations."""
import numpy as np, pandas as pd, time, warnings
from concurrent.futures import ProcessPoolExecutor
warnings.filterwarnings("ignore", message=".*encountered in matmul")          # false alarms of this library on a Mac; every result is checked for finiteness instead
SETS = ["pro_open134", "pro_chat142c", "sci_open134", "sci_chat142c", "hella_aw", "hella_wa", "half_open134", "half_chat142c"]
GRID = 10.0 ** np.arange(-2.5, 3.1, .5); BLOCKS = 20
def load(name):
    base = "hella_aw" if name == "hella_wa" else name; g = lambda z: pd.read_csv(f"data/derived/profile/{base}_{z}.csv.gz", header=None).to_numpy(np.float64)
    X, Y = g("x"), g("y"); m = pd.read_csv(f"data/derived/profile/{base}_models.csv"); q = pd.read_csv(f"data/derived/profile/{base}_items.csv"); cx, cy = (q[q.set == z].category.astype(str).to_numpy() for z in "xy")
    assert set(np.unique(X)) == {0, 1} == set(np.unique(Y)); return (Y, X, cy, cx, m.maker.to_numpy()) if name == "hella_wa" else (X, Y, cx, cy, m.maker.to_numpy())
lo = lambda p, n: np.log((p * n + .5) / ((1 - p) * n + .5)); ex = lambda z: 1 / (1 + np.exp(-z))
def weights(f): _, i, c = np.unique(f, return_inverse=True, return_counts=True); return 1 / c[i]
def hat(A, w, tr): B = A[tr] * w[tr][:, None]; H = np.zeros((len(A), len(A))); H[:, tr] = A @ np.linalg.solve(A[tr].T @ B, B.T); return H          # values = H y, fitted on the training models
def ridge(K, r, w, tr, l): d = 1 / w[tr]; return K[:, tr] @ np.linalg.solve(K[np.ix_(tr, tr)] + l * np.diag(d / d.mean()), r[tr])
def folds_of(f): u = np.unique(f); return [np.isin(f, g) for g in np.array_split(np.random.default_rng(1).permutation(u), min(len(u), 10))]
def similar(G, lx, w, tr):                          # similarity of answers after taking off what the score (a parabola per question) explains
    R = np.eye(len(lx)) - hat(np.c_[np.ones_like(lx), lx, lx ** 2], w, tr); K = R @ G @ R.T; return K / np.average(np.diag(K)[tr], weights=w[tr])
def choose(K, r, w, f, tr):                         # strength of the penalty by leaving out developers inside the training models; None: the line alone was best
    e = np.zeros(len(GRID) + 1); ids = np.where(tr)[0]
    for h in folds_of(f[ids]):
        t = np.zeros(len(f), bool); t[ids[~h]] = True; o = ids[h]; e[-1] += (w[o] * r[o] ** 2).sum()
        for i, l in enumerate(GRID): e[i] += (w[o] * (r[o] - ridge(K, r, w, t, l)[o]) ** 2).sum()
    i = int(np.argmin(e)); return None if i == len(GRID) else GRID[i]
def predict(G, x, y, nx, ny, f, method, kin=False, lam="choose"):
    """x, y: shares right. G: similarity table of the method. Each model is foretold without its developer (kin: only without itself)."""
    w = weights(f); lx, ly = lo(x, nx), lo(y, ny); A = np.c_[np.ones_like(lx), lx]; out = np.full(len(f), np.nan); used = []
    for g in (range(len(f)) if kin else np.unique(f)):
        te = (np.arange(len(f)) == g) if kin else (f == g); tr = ~te; p = hat(A, w, tr) @ ly; r = ly - p
        if method.startswith("components"):
            K = similar(G, lx, w, tr); k = int(method.split()[1]); s = np.sqrt(w[tr]); v, U = np.linalg.eigh(K[np.ix_(tr, tr)] * s[:, None] * s); S = K[:, tr] @ (U[:, -k:] * s[:, None]) / np.sqrt(v[-k:]); p = p + hat(np.c_[np.ones(len(f)), S], w, tr) @ r
        elif method != "line":
            K = similar(G, lx, w, tr); l = choose(K, r, w, f, tr) if isinstance(lam, str) else lam; used.append(l); p = p + (ridge(K, r, w, tr, l) if l else 0)
        out[te] = ex(p)[te]
    assert np.isfinite(out).all(); return out, used
mean_dev = lambda z, f: np.mean([z[f == u].mean() for u in np.unique(f)])
root = lambda z: np.sign(z) * np.sqrt(abs(z))
def table(X, cx, method):
    if method != "categories": return X @ X.T
    F = np.column_stack([X[:, cx == c].mean(1) for c in np.unique(cx) if (cx == c).sum() >= 20]); F = F - F.mean(0); return F @ F.T
def one(job):
    name, method, kin = job; X, Y, cx, cy, f = load(name); nx, ny = X.shape[1], Y.shape[1]; y = Y.mean(1); t0 = time.time(); w = weights(f)
    if method == "categories" and len(np.unique(cx)) < 2: return None
    p, used = predict(table(X, cx, method), X.mean(1), y, nx, ny, f, method, kin); e = 100 * (p - y); M = mean_dev(e ** 2, f); l = [z for z in used if z]; lam = float(np.exp(np.mean(np.log(l)))) if l else (None if used else "choose")
    rng = np.random.default_rng(7); bx, by = rng.permutation(nx) % BLOCKS, rng.permutation(ny) % BLOCKS; J = []
    for b in range(BLOCKS):                          # noise of the questions: leave out a block of both sets; the penalty is held fixed
        a, c = bx != b, by != b; J.append(100 * (predict(table(X[:, a], cx[a], method), X[:, a].mean(1), Y[:, c].mean(1), a.sum(), c.sum(), f, method, kin, lam)[0] - Y[:, c].mean(1)))
    J = np.array(J); N = mean_dev((BLOCKS - 1) / BLOCKS * ((J - J.mean(0)) ** 2).sum(0), f)
    return dict(set=name, method=method + (", own developer allowed" if kin else ""), models=len(f), developers=len(np.unique(f)), error=np.sqrt(M), noise=np.sqrt(N), K=root(M - N), line_kept=sum(z is None for z in used), folds=len(used), seconds=round(time.time() - t0))
if __name__ == "__main__":
    ms = ["line", "categories", "components 2", "components 5", "components 10", "all answers"]; jobs = [(s, m, False) for s in SETS for m in ms] + [(s, m, True) for s in SETS[:4] for m in ("line", "all answers")]
    with ProcessPoolExecutor(12) as pool: R = pd.DataFrame([r for r in pool.map(one, jobs) if r])
    b = R[R.method == "line"].set_index("set").K; R["cut"] = [np.nan if s.startswith("half") else 100 * (1 - k / b[s]) for s, k in zip(R.set, R.K)]
    R.round(3).to_csv("results/profile_check.csv", index=False); pd.set_option("display.width", 200); print(R.round(2).to_string())
