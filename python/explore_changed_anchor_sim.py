"""EXPLORATORY. How wrong is a link built on anchors that were changed?

Design-stage simulation, not a result: it sizes the pilot and states what a
simple guessing mechanism predicts. Confirmatory psychometrics stay in R.

World:  P(correct) = c + (1-c) * logistic(theta - b); c = 1/4 on the old form,
        1/10 on the changed form. Nothing else differs between forms.
Groups: "older" models take the old form, "newer" models the new form; the
        newer group is 0.5 logits stronger on average.
Key:    newer models also take the old form, which gives the answer key.
Error:  linked group gap minus answer-key gap, in Rasch logits.
Run:    python explore_changed_anchor_sim.py   (needs numpy)
"""
import csv
import numpy as np

# numpy on macOS raises spurious matmul warnings; results are checked for finiteness
np.seterr(all="ignore")

NODES = np.linspace(-6, 6, 61)
REPS, GAP = 60, 0.5
sig = lambda x: 1 / (1 + np.exp(-x))


def rasch(X, iters=2000):
    """Marginal ML Rasch: unit slope, ability ~ N(0, s^2) with s free."""
    n, s = X.shape[0], 1.0
    r = X.sum(0)
    b = -np.log((r + .5) / (n - r + .5))
    for _ in range(iters):
        P = np.clip(sig(NODES[:, None] - b), 1e-9, 1 - 1e-9)
        L = X @ np.log(P).T + (1 - X) @ np.log(1 - P).T - NODES ** 2 / (2 * s * s)
        W = np.exp(L - L.max(1, keepdims=True)); W /= W.sum(1, keepdims=True)
        nq = W.sum(0)
        E = nq @ P
        b_new = b + np.clip((E - r) / (nq @ (P * (1 - P))), -1, 1)
        s = np.sqrt((nq @ NODES ** 2) / n)
        done = np.max(np.abs(b_new - b)) < 1e-5
        b = b_new
        if done:
            return b
    raise RuntimeError("Rasch fit did not converge")


def theta_ml(X, b):
    t = np.zeros(len(X))
    for _ in range(30):
        P = sig(t[:, None] - b)
        t += np.clip((X.sum(1) - P.sum(1)) / (P * (1 - P)).sum(1), -1, 1)
    return t


def one(rng, n, n_items, c_new):
    b = rng.normal(0, 1, n_items)
    old, new = rng.normal(0, 1, n), rng.normal(GAP, 1, n)
    draw = lambda th, c: (rng.random((len(th), n_items))
                          < c + (1 - c) * sig(th[:, None] - b)).astype(float)
    Xo, Xn, Xkey, Xre = draw(old, .25), draw(new, c_new), draw(new, .25), draw(old, c_new)
    ok = np.ones(n_items, bool)
    for X in (Xo, Xn, Xkey):
        ok &= (X.sum(0) > 0) & (X.sum(0) < n)
    Xo, Xn, Xkey, Xre = (X[:, ok] for X in (Xo, Xn, Xkey, Xre))
    bo, bn, bk = rasch(Xo), rasch(Xn), rasch(Xkey)
    key = np.mean(bo - bk)
    d = bo - bn
    out = {"all_anchors": d.mean() - key}
    keep = np.ones(len(d), bool)               # robust-z purification
    for _ in range(10):
        med = np.median(d[keep]); mad = 1.4826 * np.median(np.abs(d[keep] - med))
        k2 = np.abs(d - med) < 1.645 * mad
        if (k2 == keep).all():
            break
        keep = k2
    out["screened_anchors"] = d[keep].mean() - key
    tk = theta_ml(Xo, bo); tn = theta_ml(Xre, bn)
    for k in (3, 5, 10):
        i = rng.choice(n, k, replace=False)
        out[f"rerun_{k}_models"] = np.mean(tk[i] - tn[i]) - key
    return out


rows = []
for n in (20, 190):
    for n_items in (400,):
        for label, c_new in (("unchanged", .25), ("4_to_10_options", .10)):
            rng = np.random.default_rng(20261224)
            res = [one(rng, n, n_items, c_new) for _ in range(REPS)]
            for m in res[0]:
                e = np.array([r[m] for r in res])
                assert np.isfinite(e).all()
                rows.append(dict(models_per_group=n, items=n_items, anchors=label, method=m,
                                 bias=round(e.mean(), 3), mc_se=round(e.std(ddof=1) / REPS ** .5, 3),
                                 rmse=round(float(np.sqrt((e ** 2).mean())), 3), reps=REPS))
                print(rows[-1])
with open("results/explore_changed_anchor_sim.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
print("PASS: simulation finished")
