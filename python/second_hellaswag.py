"""Second program for the test on HellaSwag by source, written from sections 2, 4, 5 and 7 of
notes/rules_hellaswag.md and section 4 of notes/rules_mmbench.md, without sight of the first program.

    .venv/bin/python -I python/second_hellaswag.py [TABLE.csv.gz]

Without an argument: the real verdicts, and results/hellaswag_second.csv is written. With one: prints only.
K^2 = M - N: M is the mean square miss (points) of a line fitted on the models of all other makers, N the
part of it that comes from the choice of questions. miss and noise in the table are their square roots.
"""
import os
import sys
import time
from multiprocessing import get_context

os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
import numpy as np
import pandas as pd

BLOCKS, DEALS, DRAWS, LIMIT, CORES = 20, 100, 200, 1.5, 12
LINES = {1: "straight", 2: "parabola"}
np.seterr(divide="ignore", over="ignore", invalid="ignore")   # false alarms of matrix products on some machines


def t_point(p, df):
    x = np.linspace(0, 60, 600001)
    f = (1 + x * x / df) ** (-(df + 1) / 2)
    area = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2)])
    return float(np.interp((2 * p - 1) * area[-1], area, x))


def root(v):
    return float(np.sign(v) * np.sqrt(abs(v)))


def setup(right, maker, stratum, unit):
    global R, H, SHARE, G, STRATUM, UNIT, AWAY
    R, H, STRATUM, UNIT, G = right.astype(float), maker, stratum, unit, maker.max() + 1
    member = (H == np.arange(G)[:, None]).astype(float)
    SHARE = member / member.sum(1, keepdims=True)                 # every maker weighs the same
    AWAY = np.eye(G, dtype=bool)[None] | np.vstack([np.eye(G, dtype=bool), np.zeros(G, bool)])[:, None]


def foretold(X, Y, power, twice=False):
    """Logits foretold from the lines of all other makers (models x columns); with twice, for one column,
    also without one more maker each time (makers + 1 x models, the last row leaves out no other)."""
    V = X[..., None] ** np.arange(2 * power + 1)
    left = np.tensordot(SHARE, V, 1)
    side = np.tensordot(SHARE, V[..., :power + 1] * Y[..., None], 1)
    left, side = left.sum(0) - left, side.sum(0) - side             # (maker of the model, column, term)
    if twice:
        own = [np.tensordot(SHARE, a, 1)[:, 0] for a in (V, V[..., :power + 1] * Y[..., None])]
        other = (~np.eye(G, dtype=bool))[..., None]
        left, side = (np.concatenate([a[None, :, 0] - o[:, None] * other, a[None, :, 0]])
                      for a, o in zip((left, side), own))
    terms = np.arange(power + 1)
    b = np.linalg.solve(left[..., terms[:, None] + terms], side[..., None])[..., 0]
    return (b[:, H] * V[None, :, 0, :power + 1]).sum(-1) if twice else (b[H] * V[..., :power + 1]).sum(-1)


def measure(ix, iy, rng, deals):
    """For both lines M and N: one value without each maker, the last with all; and the models scored."""
    A, B = R[:, ix], R[:, iy]
    kx, ky, nx, ny = A.sum(1, keepdims=True), B.sum(1, keepdims=True), len(ix), len(iy)
    logit = lambda k, n: np.log((k + .5) / (n - k + .5))
    centre = logit(kx, nx).mean()                                   # only for the arithmetic of the parabola
    miss = lambda z, k, n: 100 * (1 / (1 + np.exp(-z)) - k / n)

    # inside the range of all other makers' models on the known questions
    low, high = (np.array([f(kx[H == h]) for h in range(G)]) for f in (np.min, np.max))
    low, high = np.where(AWAY, np.inf, low).min(-1), np.where(AWAY, -np.inf, high).max(-1)
    use = (kx[:, 0] >= low[:, H]) & (kx[:, 0] <= high[:, H]) & np.vstack([H != np.arange(G)[:, None], H >= 0])
    member = (SHARE > 0).astype(float)
    count = use @ member.T
    average = lambda v: np.nanmean(np.where(count > 0, (use * v) @ member.T / np.maximum(count, 1), np.nan), 1)

    # blocks: questions of one unit together, dealt in turn over source, part and side
    every = np.concatenate([ix, iy])
    _, first, code = np.unique(UNIT[every], return_index=True, return_inverse=True)
    noise = {p: np.zeros(len(H)) for p in LINES}
    for _ in range(deals):
        order = np.lexsort((rng.random(len(first)), first >= nx, STRATUM[every[first]]))
        block = np.empty(len(first), int)
        block[order] = (np.arange(len(first)) + rng.integers(BLOCKS)) % BLOCKS
        inx, iny = np.eye(BLOCKS)[block[code[:nx]]], np.eye(BLOCKS)[block[code[nx:]]]
        lx, ly, mx, my = kx - A @ inx, ky - B @ iny, nx - inx.sum(0), ny - iny.sum(0)
        X, Y = logit(lx, mx) - centre, logit(ly, my)
        for p in LINES:
            noise[p] += (BLOCKS - 1) * miss(foretold(X, Y, p), ly, my).var(1) / deals
    out = []
    for p in LINES:
        e = miss(foretold(logit(kx, nx) - centre, logit(ky, ny), p, twice=True), ky[:, 0], ny)
        out.append((average(e ** 2), average(noise[p])))
    out = np.array(out)
    if not np.isfinite(out).all():
        raise SystemExit("a number is not finite")
    return out, int(use[-1].sum())


def limits(M, N):
    d = M - N
    s = np.sqrt((G - 1) / G * ((d[:G] - d[:G].mean()) ** 2).sum())
    low = M[G] * np.exp(-t_point(.95, G - 1) * s / M[G]) - N[G]
    high = M[G] * np.exp(t_point(.975, G - 1) * s / M[G]) - N[G]
    return dict(M=M[G], N=N[G], miss=np.sqrt(M[G]), noise=np.sqrt(N[G]), K=root(d[G]), low=root(low), high=root(high))


def verdict(both):
    return "above" if min(r["low"] for r in both) > LIMIT else \
        "below" if max(r["high"] for r in both) < LIMIT else "undecided"


def one_half(job):                                                  # stop rule
    size, seed = job
    rng = np.random.default_rng(seed)
    mixed = rng.permutation(R.shape[1])
    return measure(mixed[:size], mixed[size:2 * size], rng, DEALS)[0]


def one_deal(job):                                                  # arm S
    topic, cap, seed = job
    rng = np.random.default_rng(seed)
    names = rng.permutation(np.unique(topic[topic >= 0]))
    sides = []
    for half in (names[:len(names) // 2], names[len(names) // 2:]):
        sides.append(np.concatenate([rng.permutation(np.flatnonzero(topic == t))[:cap] for t in half]))
    return measure(sides[0], sides[1], rng, DEALS)


def main(path):
    begin = time.time()
    for p, df, value in [(.95, 10, 1.8125), (.975, 10, 2.2281), (.95, 40, 1.6839), (.975, 40, 2.0211)]:
        assert abs(t_point(p, df) - value) < 2e-4
    q = pd.read_csv("results/hellaswag_questions.csv").sort_values("id").reset_index(drop=True)
    maker = pd.read_csv("results/hellaswag_models.csv").set_index("model").maker
    wide = pd.read_csv(path or "data/derived/hellaswag/real.csv.gz", usecols=["model", "id", "right"]) \
        .pivot(index="model", columns="id", values="right").reindex(columns=q.id)
    assert wide.isin([0, 1]).all().all() and not wide.index.difference(maker.index).size
    same = wide.duplicated()
    wide = wide[~same]
    old = (q.source == "activitynet").to_numpy()
    level = wide.loc[:, old].mean(axis=1)
    print("%d models of %d makers; equal to another: %d; under 35%% on ActivityNet: %d %s"
          % (len(wide), maker[wide.index].nunique(), same.sum(), (level < .35).sum(), list(level.index[level < .35])))
    wide = wide[level >= .35]
    names, code = np.unique(maker[wide.index], return_inverse=True)
    print("left: %d models of %d makers%s" % (len(wide), len(names), "" if len(names) >= 25 else ": TEST NOT HELD"))
    data = (wide.to_numpy(), code, pd.factorize(q.source + q.part, sort=True)[0], q.unit.to_numpy())
    setup(*data)

    seeds = np.random.SeedSequence(712).spawn(3 * DRAWS + 1)
    rows = []

    def add(arm, result, scored, word=""):
        both = [limits(*x) for x in result]
        word = word or verdict(both)
        for p, r in zip(LINES.values(), both):
            rows.append(dict(arm=arm, line=p, scored=scored, makers=len(names), **r, verdict=word))
        return word

    x, y = np.flatnonzero(old), np.flatnonzero(~old)
    result, scored = measure(x, y, np.random.default_rng(seeds[0]), DEALS)
    word = add("O", result, scored)

    topic = np.where(old, q.topic, -1)
    size = min(len(x), len(y))
    with get_context("spawn").Pool(CORES, setup, data) as pool:
        for name, cap, some in (("S", None, seeds[1:DRAWS + 1]),
                                ("S, at most 50 of an activity", 50, seeds[DRAWS + 1:2 * DRAWS + 1])):
            got = pool.map(one_deal, [(topic, cap, s) for s in some], chunksize=5)
            add(name, np.mean([g[0] for g in got], 0), round(np.mean([g[1] for g in got]), 1), "none by the rules")
        halves = pool.map(one_half, [(size, s) for s in seeds[2 * DRAWS + 1:]], chunksize=5)
    squares = np.array([[h[k][0][-1] - h[k][1][-1] for k in range(2)] for h in halves])
    words = [verdict([limits(*x) for x in h]) for h in halves]
    above = words.count("above")
    failed = above > 10 or np.abs(squares.mean(0)).max() > 1
    for k, p in enumerate(LINES.values()):
        rows.append(dict(arm="stop rule, mean of %d halves" % DRAWS, line=p, makers=len(names),
                         M=np.mean([h[k][0][-1] for h in halves]), N=np.mean([h[k][1][-1] for h in halves]),
                         mean_K2=squares[:, k].mean(), above=above, verdict="FAILED" if failed else "passed"))
    table = pd.DataFrame(rows).round(3)
    pd.set_option("display.width", 250, "display.max_columns", 20)
    print(table.to_string(index=False, na_rep=""))
    print("ARM O: %s%s; stop rule: above in %d of %d, mean K squared %s, standard errors %s"
          % (word, " (NOT USED, the stop rule failed)" if failed else "", above, DRAWS, squares.mean(0).round(3),
             (squares.std(0, ddof=1) / np.sqrt(DRAWS)).round(3)))
    if not path:
        table.to_csv("results/hellaswag_second.csv", index=False)
    print("%.0f seconds" % (time.time() - begin))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
