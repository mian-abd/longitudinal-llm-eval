"""Second program for the test on MMBench 1.0 to 1.1, written from sections 1 to 8 of
notes/rules_mmbench.md alone, without sight of the first program or its results.

    python python/second_mmbench.py dry     made-up verdicts, prints only
    python python/second_mmbench.py real    opened verdicts, writes results/second_mmbench.csv

K is the typical miss, in points, when a model's share right on the added questions is foretold from its
share right on the common ones by a line fitted on the models of all other makers. M is the mean square of
the misses, N the part of it that comes from the choice of questions (jackknife over 20 blocks, mean of 100
deals), K^2 = M - N; a negative K stands for M < N. Limits: jackknife over makers, on the scale of log M.
In the last rows of the table K is the signed root of the mean K^2 of the random control, or a count.
"""
import sys
import time

import numpy as np
import pandas as pd

np.seterr(divide="ignore", over="ignore", invalid="ignore")   # false alarms of matrix products on some
                                                              # machines; miss_test checks its numbers
BLOCKS, DEALS, DRAWS, LIMIT, SEED = 20, 100, 200, 2.0, 1130


def t_point(p, df):
    """Point of Student's t below which a share p lies (p > 0.5), by summing the density."""
    x = np.linspace(0, 60, 600001)
    f = (1 + x * x / df) ** (-(df + 1) / 2)
    area = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2)])
    return float(np.interp((2 * p - 1) * area[-1], area, x))


def signed_root(v):
    return float(np.sign(v) * np.sqrt(abs(v)))


def misses(kx, nx, ky, ny, maker, D):
    """Misses in points: [maker left out besides the model's own (last: none), model, column].

    kx, ky: right answers (models x columns), nx, ny: questions (columns). D: makers x models, each row
    the mean over the models of one maker, so that every maker weighs the same in the line."""
    X = np.log((kx + .5) / (nx - kx + .5))
    Y = np.log((ky + .5) / (ny - ky + .5))
    sums = np.stack([D @ np.ones_like(X), D @ X, D @ Y, D @ (X * X), D @ (X * Y)])
    also = np.concatenate([sums, np.zeros_like(sums[:, :1])], axis=1)
    n, x, y, xx, xy = sums.sum(1)[:, None, None, :] - sums[:, None, :, :] - also[:, :, None, :]
    slope = (n * xy - x * y) / (n * xx - x * x)
    start = (y - slope * x) / n
    foretold = 1 / (1 + np.exp(-(start[:, maker] + slope[:, maker] * X)))
    return 100 * (foretold - ky / ny)


def miss_test(name, RX, ix, RY, iy, q, makers, rng, weight=None, deals=DEALS):
    """RX, RY: verdicts (models x all questions) for the questions ix (known) and iy (foretold)."""
    names, maker = np.unique(makers, return_inverse=True)
    G = len(names)
    D = (maker == np.arange(G)[:, None]).astype(float)
    D /= D.sum(1, keepdims=True)
    others = np.vstack([1 - np.eye(G), np.ones(G)])          # makers that count when one is left out
    others /= others.sum(1, keepdims=True)
    A, B = RX[:, ix].astype(float), RY[:, iy].astype(float)
    w = np.ones(len(ix)) if weight is None else weight * len(ix) / weight.sum()
    A = A * w
    kx, ky = A.sum(1, keepdims=True), B.sum(1, keepdims=True)
    e = misses(kx, w.sum(keepdims=True), ky, np.array([float(len(iy))]), maker, D)[:, :, 0]
    by_maker = e ** 2 @ D.T
    M = (others * by_maker).sum(1)

    # units: questions kept together; dealt in turn, ordered by category, part and chance
    every = np.unique(np.concatenate([ix, iy]))
    _, first, unit = np.unique(q.unit.to_numpy()[every], return_index=True, return_inverse=True)
    category = pd.factorize(q.category, sort=True)[0][every[first]]
    side = np.isin(every[first], iy)
    px, py = unit[np.searchsorted(every, ix)], unit[np.searchsorted(every, iy)]
    noise = np.zeros_like(by_maker)
    for _ in range(deals):
        order = np.lexsort((rng.random(len(first)), side, category))
        block = np.empty(len(first), int)
        block[order] = (np.arange(len(first)) + rng.integers(BLOCKS)) % BLOCKS
        inx, iny = np.eye(BLOCKS)[block[px]], np.eye(BLOCKS)[block[py]]
        left = misses(kx - A @ inx, w.sum() - w @ inx, ky - B @ iny, len(iy) - iny.sum(0), maker, D)
        noise += (BLOCKS - 1) * left.var(axis=2) @ D.T / deals
    N = (others * noise).sum(1)

    if not (np.isfinite(e).all() and np.isfinite(M).all() and np.isfinite(N).all()):
        raise SystemExit("a number is not finite: " + name)

    d = M - N
    s = np.sqrt((G - 1) / G * ((d[:G] - d[:G].mean()) ** 2).sum())
    plain = np.std(by_maker[G] - noise[G], ddof=1) / np.sqrt(G)            # other reading: lines not refitted
    low = M[G] * np.exp(-t_point(.95, G - 1) * s / M[G]) - N[G]
    high = M[G] * np.exp(t_point(.975, G - 1) * s / M[G]) - N[G]
    out = dict(row=name, models=len(maker), makers=G, M=M[G], N=N[G], K=signed_root(d[G]),
               low=signed_root(low), high=signed_root(high))
    more = dict(square=d[G], s=s, plain=plain, worst=names[np.argmax(by_maker[G])], signed=e[G],
                by_maker=pd.Series(by_maker[G], names).sort_values(ascending=False))
    return out, more


def verdict(r):
    return "below" if r["high"] < LIMIT else "above" if r["low"] > LIMIT else "undecided"


def main(mode):
    begin = time.time()
    for p, df, value in [(.95, 10, 1.8125), (.975, 10, 2.2281), (.95, 40, 1.6839), (.975, 40, 2.0211)]:
        assert abs(t_point(p, df) - value) < 2e-4
    q = pd.read_csv("results/mmbench_questions.csv").sort_values("id").reset_index(drop=True)
    info = pd.read_csv("results/mmbench_models.csv", keep_default_na=False).set_index("model")
    told = pd.read_csv("results/mmbench_replies.csv").query("language == 'EN'").set_index("model")
    d = pd.read_csv("data/derived/mmbench/%s_EN.csv.gz" % mode, usecols=["model", "id", "version", "right"])
    common, added, removed = (np.flatnonzero(q.part == p) for p in ("identical", "added", "removed"))

    # section 3
    wide = {v: g.pivot(index="model", columns="id", values="right").reindex(columns=q.id)
            for v, g in d.groupby("version")}
    full = [m for m in info.index if m in wide["new"].index and m in wide["old"].index
            and wide["new"].loc[m].iloc[np.r_[common, added]].notna().all()
            and wide["old"].loc[m].iloc[np.r_[common, removed]].notna().all()]
    lost = told[["lost_identical", "lost_added", "lost_removed"]].max(axis=1)
    keep = [m for m in full if told.equal[m] >= .9 and lost[m] <= .02]
    keep = [m for m in keep if info.same_as[m] not in keep]
    print("%s: complete %d, after rules 1 to 5 %d models of %d makers"
          % (mode, len(full), len(keep), info.maker[keep].nunique()))
    level = wide["new"].loc[keep].iloc[:, common].mean(axis=1)
    print("left out by rule 6 (under 20%% right on the common questions): %d %s"
          % ((level < .2).sum(), list(level.index[level < .2])))
    keep = [m for m in keep if level[m] >= .2]
    new, old = (wide[v].loc[keep].fillna(0).to_numpy() for v in ("new", "old"))
    makers = info.maker[keep].to_numpy()

    rows, notes = [], []

    def run(name, *a, **k):
        r, more = miss_test(name, *a, **k)
        rows.append(r)
        notes.append(more)
        print("%-62s %3d %2d  M %7.3f N %6.3f K %6.3f (%.3f to %.3f) %-9s s %.3f, lines not refitted %.3f"
              % (name, r["models"], r["makers"], r["M"], r["N"], r["K"], r["low"], r["high"], verdict(r),
                 more["s"], more["plain"]), flush=True)
        return r, more

    seeds = iter(np.random.SeedSequence(SEED).spawn(20))
    rng = lambda: np.random.default_rng(next(seeds))
    main_row, more = run("added from common", new, common, new, added, q, makers, rng())
    print("VERDICT: %s\n  makers that miss most (mean square): %s"
          % (verdict(main_row), more["by_maker"].head(4).round(1).to_dict()))

    # section 5, eight guards, on the same models
    rest = makers != more["worst"]
    run("without the maker that misses most (%s)" % more["worst"],
        new[rest], common, new[rest], added, q, makers[rest], rng())
    want = q.category[added].value_counts(normalize=True)
    have = q.category[common].value_counts(normalize=True)
    assert set(want.index) <= set(have.index)
    weight = q.category[common].map(want / have).fillna(0).to_numpy()
    run("common questions weighted to the categories of the added ones",
        new, common, new, added, q, makers, rng(), weight=weight)
    for g in q.group.unique():
        out = (q.group == g).to_numpy()
        run("without %s" % g, new, common[~out[common]], new, added[~out[added]], q, makers, rng())
    fell = [r["row"] for r in rows[1:9] if r["low"] <= LIMIT]
    print("guards with a lower limit of 2 points or less: %d of 8 %s" % (len(fell), fell))

    # section 6, points 2 and 3
    run("whole new score from whole old score", old, np.r_[common, removed], new, np.r_[common, added],
        q, makers, rng())
    chose = info.chose[keep].to_numpy().astype(int) == 1
    run("removed from common, old version, without %d models that chose" % chose.sum(),
        old[~chose], common, old[~chose], removed, q, makers[~chose], rng())

    # section 6, point 1, random control
    control = []
    r = rng()
    for _ in range(DRAWS):
        mixed = r.permutation(common)
        row, m = miss_test("", new, np.sort(mixed[len(added):]), new, np.sort(mixed[:len(added)]), q, makers, r)
        control.append((row["M"], row["N"], m["square"], verdict(row)))
    c = pd.DataFrame(control, columns=["M", "N", "square", "verdict"])
    above = int((c.verdict == "above").sum())
    failed = above > 10 or abs(c.square.mean()) > 1
    print("random control, %d draws: mean of K squared %.3f (standard error %.3f; range %.2f to %.2f); %s; %s"
          % (DRAWS, c.square.mean(), c.square.std() / np.sqrt(DRAWS), c.square.min(), c.square.max(),
             c.verdict.value_counts().to_dict(), "FAILED" if failed else "passed"))
    base = dict(models=len(keep), makers=len(set(makers)))
    rows.append(dict(base, row="random control, mean of %d draws" % DRAWS, M=c.M.mean(), N=c.N.mean(),
                     K=signed_root(c.square.mean())))
    rows.append(dict(base, row="random control, number of draws with above", K=above))

    table = pd.DataFrame(rows, columns=["row", "models", "makers", "M", "N", "K", "low", "high"])
    if mode == "real":
        table.to_csv("results/second_mmbench.csv", index=False, float_format="%.4f")
    print("%.0f seconds" % (time.time() - begin))


if __name__ == "__main__":
    if sys.argv[1:] not in (["dry"], ["real"]):
        raise SystemExit(__doc__)
    main(sys.argv[1])
