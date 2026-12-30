"""Second program for the test on two places, from the text of its rules alone.

    .venv/bin/python python/second_places.py ANSWERS MODELS QUESTIONS OUT.csv

K^2 = M - N. M: mean square miss, in points, of a line on logits fitted on the models of all other makers;
N: the part of it that comes from the choice of questions. raw_miss and noise are the roots of M and N.
Every maker counts the same. The rows "M less R" are in squared points (K2, K2_low).
"""
import os
import sys
import time
from multiprocessing import get_context

os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")
import numpy as np
import pandas as pd

BLOCKS, DEALS, DRAWS, LIMIT, CORES, SEED = 20, 100, 200, 1.5, 12, 1530
LINES = {1: "straight", 2: "parabola"}
SETS = {"M": "mmlu", "R": "mmlu", "G": "gsm8k", "C": "mmlu"}
BROKEN = {"mmlu": (.30, .40), "gsm8k": (.10, .20)}       # under the first at one place, at least the second
FLOOR = {"mmlu": .35, "gsm8k": .10}
FEWEST = {"M": 9, "G": 9, "R": 8, "C": 0}                # makers
COMMON = 7                                               # makers that M and R share
np.seterr(divide="ignore", over="ignore", invalid="ignore")   # false alarms of matrix products on some machines


def t_point(p, df):
    x = np.linspace(0, 200, 1000001)
    f = (1 + x * x / df) ** (-(df + 1) / 2)
    area = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2)])
    return float(np.interp((2 * p - 1) * area[-1], area, x))


def root(v):
    return float(np.sign(v) * np.sqrt(abs(v)))


def logit(k, n):
    return np.log((k + .5) / (n - k + .5))


def foretold(X, Y, H, share, power, twice=False):
    """Logits foretold from the lines of all other makers (models x columns). With twice, for one column:
    (makers + 1) x models, in row g also without maker g, in the last row without no other maker."""
    V = X[..., None] ** np.arange(2 * power + 1)
    W = V[..., :power + 1] * Y[..., None]
    own, own_side = np.tensordot(share, V, 1), np.tensordot(share, W, 1)
    left, side = own.sum(0) - own, own_side.sum(0) - own_side        # maker of the model, column, term
    if twice:
        other = (~np.eye(len(share), dtype=bool))[..., None]
        left, side = (np.concatenate([a[None, :, 0] - o[:, None, 0] * other, a[None, :, 0]])
                      for a, o in ((left, own), (side, own_side)))
    terms = np.arange(power + 1)
    b = np.linalg.solve(left[..., terms[:, None] + terms], side[..., None])[..., 0]
    return (b[:, H] * V[None, :, 0, :power + 1]).sum(-1) if twice else (b[H] * V[..., :power + 1]).sum(-1)


def measure(A, B, H, subject, rng):
    """A, B: verdicts at the first and at the second place (models x questions), H: maker of each model.
    Returns which models are scored (makers + 1 x models), and for each line the square misses (same shape)
    and the noise of each model."""
    m, n = A.shape
    G = H.max() + 1
    share = (H == np.arange(G)[:, None]).astype(float)
    share /= share.sum(1, keepdims=True)
    kx, ky = A.sum(1, keepdims=True), B.sum(1, keepdims=True)
    centre = logit(kx, n).mean()                                     # only for the arithmetic of the parabola
    miss = lambda z, k, size: 100 * (1 / (1 + np.exp(-z)) - k / size)

    # scored: inside the range of all other makers' models at the first place
    away = np.eye(G, dtype=bool)[None] | np.vstack([np.eye(G, dtype=bool), np.zeros(G, bool)])[:, None]
    low = np.where(away, np.inf, np.array([kx[H == g].min() for g in range(G)])).min(-1)
    high = np.where(away, -np.inf, np.array([kx[H == g].max() for g in range(G)])).max(-1)
    use = (kx[:, 0] >= low[:, H]) & (kx[:, 0] <= high[:, H]) & np.vstack([H != np.arange(G)[:, None], H >= 0])

    both, noise = np.vstack([A, B]), {p: np.zeros(m) for p in LINES}
    for _ in range(DEALS):                                           # dealt in turn, ordered by subject
        block = np.empty(n, int)
        block[np.lexsort((rng.random(n), subject))] = (np.arange(n) + rng.integers(BLOCKS)) % BLOCKS
        inside = both @ np.eye(BLOCKS)[block]
        size = n - np.bincount(block, minlength=BLOCKS)
        lx, ly = kx - inside[:m], ky - inside[m:]
        X, Y = logit(lx, size) - centre, logit(ly, size)
        for p in LINES:
            noise[p] += (BLOCKS - 1) * miss(foretold(X, Y, H, share, p), ly, size).var(1) / DEALS
    square = {p: miss(foretold(logit(kx, n) - centre, logit(ky, n), H, share, p, True), ky[:, 0], n) ** 2
              for p in LINES}
    if not all(np.isfinite(square[p][use]).all() and np.isfinite(noise[p]).all() for p in LINES):
        raise SystemExit("a number is not finite")
    return use, square, noise


def average(v, use, H, chosen):
    """Mean within makers, then over the chosen makers that have a scored model; one value per row of use."""
    member = np.array([H == g for g in chosen], float).T
    count = use @ member
    return np.nanmean(np.where(count > 0, (use * v) @ member / np.maximum(count, 1), np.nan), 1)


def limits(got, H):
    """For each line M, N, K^2 and the limits of K."""
    use, square, noise = got
    G, out = H.max() + 1, {}
    for p in LINES:
        M, N = (average(v, use, H, range(G)) for v in (square[p], noise[p]))
        d = M - N
        s = np.sqrt((G - 1) / G * ((d[:G] - d[:G].mean()) ** 2).sum())
        out[p] = dict(M=M[G], N=N[G], K2=d[G], low=root(M[G] * np.exp(-T[.95, G] * s / M[G]) - N[G]),
                      high=root(M[G] * np.exp(T[.975, G] * s / M[G]) - N[G]))
    return out


def verdict(out):
    return "above" if min(r["low"] for r in out.values()) > LIMIT else \
        "below" if max(r["high"] for r in out.values()) < LIMIT else "undecided"


def setup(data, table):
    global ARMS, T
    ARMS, T = data, table


def one(job):
    """One comparison; with swap, at each question the places change sides with chance one half."""
    arm, seed, swap = job
    A, B, H, subject = ARMS[arm]
    rng = np.random.default_rng(seed)
    if swap:
        turn = rng.random(A.shape[1]) < .5
        A, B = np.where(turn, B, A), np.where(turn, A, B)
    got = measure(A, B, H, subject, rng)
    if not swap:
        return got
    out = limits(got, H)
    return [out[p]["K2"] for p in LINES] + [verdict(out) == "above"]


def read(answers, models, questions):
    q = pd.read_csv(questions).sort_values(["set", "position"])
    info = pd.read_csv(models)
    mixed = int(((info.arm == "M") & info.why.fillna("").str.contains("check 4")).sum())
    info = info[info.used == "yes"]
    d = pd.read_csv(answers, dtype=str)
    if d.duplicated(["arm", "side", "model"]).any() or info.duplicated(["arm", "model"]).any():
        raise SystemExit("a run is there twice")
    text = d.set_index(["arm", "side", "model"]).answers
    raw = {}
    for arm, which in SETS.items():
        rows, subject = info[info.arm == arm].sort_values("model"), q[q.set == which].subject
        if set(rows.model) != set(d.model[d.arm == arm]):
            raise SystemExit("models of %s differ between the two files" % arm)
        sides = []
        for side in ("from", "to"):
            a = [text[arm, side, m] for m in rows.model]
            if any(len(s) != len(subject) or set(s) - {"0", "1"} for s in a):
                raise SystemExit("a row of %s is not made of 0 and 1 for every question" % arm)
            sides.append(np.array([np.frombuffer(s.encode(), np.uint8) - 48 for s in a], float))
        raw[arm] = (rows, sides[0], sides[1], pd.factorize(subject, sort=True)[0])
    return raw, mixed


def weighted(x, y, w):
    """Mean of y - x, and correlation."""
    w = w / w.sum()
    dx, dy = x - w @ x, y - w @ y
    return w @ (y - x), (w @ (dx * dy)) / np.sqrt((w @ dx ** 2) * (w @ dy ** 2))


def sentences(word, more, broken):
    a = "On MMLU the forecast for one model typically misses by more than 1.5 points "
    b = "On MMLU the typical miss for one model of these makers is under 1.5 points "
    out = {
        "M": {"above": a + ("when another organisation asks, runs and grades the same questions. Condition 2 was "
                            "needed here for single models." if more else
                            "between the two places, but this is not shown to be more than a repeat gives. "
                            "Condition 2 is not called needed."),
              "below": b + "between the two places. " + (
                  "For the broken runs the change of set-up mattered." if broken["M"] else
                  "Condition 2 was not needed here for single models.")
              }.get(word["M"], "Condition 2 is not settled for single models."),
        "R": {"below": b + "when the same organisation repeats its run with the same program.",
              "above": "On MMLU the typical miss for one model is over 1.5 points even when the same organisation "
                       "repeats its run with the same program, often in another number format or after a new commit."
              }.get(word["R"], "Whether a repeat by the same organisation is safe is not settled."),
        "G": {"above": "On GSM8K the forecast for one model typically misses by more than 1.5 points between the two "
                       "places; both readers are strict, and one can cut replies. This was expected because of a "
                       "known fault and is weak evidence.",
              "below": "On GSM8K the typical miss for one model of these makers is under 1.5 points between the two "
                       "places."}.get(word["G"], "GSM8K: not settled.")}
    for arm, names in broken.items():
        if arm in out and names:
            s = out[arm] if out[arm].startswith("GSM8K") else out[arm][0].lower() + out[arm][1:]
            out[arm] = "Apart from %d broken run%s (%s), %s" % (len(names), "s" * (len(names) > 1),
                                                                ", ".join(names), s)
    return out


def main(answers, models, questions, target):
    begin = time.time()
    for p, df, value in [(.95, 6, 1.9432), (.975, 6, 2.4469), (.95, 9, 1.8331), (.975, 9, 2.2622)]:
        assert abs(t_point(p, df) - value) < 2e-4
    raw, mixed = read(answers, models, questions)
    arms, about, broken, makers = {}, {}, {}, {}
    for arm, (rows, A, B, subject) in raw.items():
        x, y = A.mean(1), B.mean(1)
        few, enough = BROKEN[SETS[arm]]
        out = ((x < few) & (y >= enough)) | ((y < few) & (x >= enough))
        low = ~out & (x < FLOOR[SETS[arm]])
        keep = ~out & ~low
        broken[arm] = list(rows.model[out])
        makers[arm], H = np.unique(rows.maker[keep], return_inverse=True)
        arms[arm] = (A[keep], B[keep], H, subject)
        w = 1 / np.bincount(H)[H]
        change, r = weighted(100 * x[keep], 100 * y[keep], w)
        plain, plain_r = weighted(100 * x[keep], 100 * y[keep], np.ones(keep.sum()))
        about[arm] = dict(questions=A.shape[1], models=int(keep.sum()), makers=len(makers[arm]), broken=int(out.sum()),
                          broken_names="; ".join(broken[arm]), under_floor=int(low.sum()),
                          under_floor_names="; ".join(rows.model[low]), common_change=change, correlation=r,
                          common_change_models_alike=plain, correlation_models_alike=plain_r)
    points = {(p, g): t_point(p, g - 1) for p in (.95, .975) for g in range(3, 40)}
    setup(arms, points)

    seeds = np.random.SeedSequence(SEED).spawn(len(SETS) * (DRAWS + 1))
    jobs = [(arm, seeds.pop(), swap) for arm in SETS for swap in [False] + [True] * DRAWS]
    with get_context("spawn").Pool(CORES, setup, (arms, points)) as pool:
        done = pool.map(one, jobs, chunksize=4)

    rows, word, got, stopped, held = [], {}, {}, {}, {}
    for i, arm in enumerate(SETS):
        part = done[i * (DRAWS + 1):(i + 1) * (DRAWS + 1)]
        got[arm], swaps = part[0], np.array(part[1:], float)
        H, use = arms[arm][2], part[0][0][-1]
        above, mean = int(swaps[:, 2].sum()), swaps[:, :2].mean(0)
        stopped[arm] = above > 10 or np.abs(mean).max() > .5
        held[arm] = len(makers[arm]) >= FEWEST[arm] and not (arm == "M" and mixed > 4)
        out = limits(got[arm], H)
        word[arm] = "not held" if not held[arm] else "stopped" if stopped[arm] else verdict(out)
        for k, p in enumerate(LINES):
            r = out[p]
            rows.append(dict(arm=arm, line=LINES[p], **about[arm], outside_range=int((~use).sum()),
                             models_scored=int(use.sum()), makers_scored=len(set(H[use])), raw_miss=np.sqrt(r["M"]),
                             noise=np.sqrt(r["N"]), K=root(r["K2"]), low=r["low"], high=r["high"], K2=r["K2"],
                             swaps_above=above, swaps_mean_K2=mean[k],
                             verdict="none by the rules" if arm == "C" else word[arm]))

    # more than a repeat: K^2 of M less K^2 of R on the makers both have, each left out of both at once
    common = [g for g in makers["M"] if g in set(makers["R"])]
    c, over = len(common), []
    if c >= 3:
        for p in LINES:
            d = []
            for arm in "MR":
                H, (use, square, noise) = arms[arm][2], got[arm]
                where = [int(np.flatnonzero(makers[arm] == g)[0]) for g in common]
                each = average(square[p], use, H, where) - average(noise[p], use, H, where)
                d.append(each[where + [-1]])
            d = d[0] - d[1]
            s = np.sqrt((c - 1) / c * ((d[:c] - d[:c].mean()) ** 2).sum())
            over.append(d[c] - points[.95, c] * s)
            rows.append(dict(arm="M less R", line=LINES[p], makers=c, K2=d[c], K2_low=over[-1]))
    usable = c >= COMMON and all(held[a] and not stopped[a] for a in "MR")
    larger = usable and min(over) > 0
    more = word["M"] == "above" and (word["R"] == "below" or larger)
    for r in rows[-len(over):] if over else []:
        r["verdict"] = "not used" if not usable else "over 0 with both lines" if larger else "not over 0 with both lines"
    say = sentences(word, more, broken)
    rows += [dict(arm=arm, line="sentence", verdict=word[arm], text=s) for arm, s in say.items()]
    if more:
        after = "Condition 2 for single models: needed here."
    elif word["M"] == "below":
        after = "Condition 2 rests on no frozen test" + ("." if broken["M"] else "; for single models not needed here.")
    else:
        after = "Condition 2 rests on no frozen test; for single models exploratory."
    clear = ("above", "below", "undecided")
    if word["M"] in clear and word["G"] in clear and word["M"] != word["G"]:
        after += " The verdicts of M and G differ."
    rows.append(dict(arm="all", line="after the test", text=after))

    table = pd.DataFrame(rows)
    first = ["arm", "line", "questions", "models", "makers", "broken", "under_floor", "outside_range",
             "models_scored", "makers_scored", "raw_miss", "noise", "K", "low", "high", "common_change",
             "correlation", "K2", "K2_low", "swaps_above", "swaps_mean_K2", "verdict"]
    table = table[first + [k for k in table.columns if k not in first]]
    whole = first[2:10] + ["swaps_above"]
    table[whole] = table[whole].astype("Int64")
    table.to_csv(target, index=False, float_format="%.4f")
    pd.set_option("display.width", 300, "display.max_columns", 40)
    shown = table[table.line.isin(LINES.values())][first].astype({k: object for k in whole})
    print(shown.iloc[:, :15].to_string(index=False, na_rep="", float_format=lambda v: "%.3f" % v))
    print(shown.iloc[:, [0, 1] + list(range(15, 22))].to_string(index=False, na_rep="",
                                                                float_format=lambda v: "%.3f" % v))
    for arm in SETS:
        a = about[arm]
        print("%s: broken: %s | under the floor: %s | change and correlation with models alike: %.3f, %.4f"
              % (arm, a["broken_names"] or "none", a["under_floor_names"] or "none",
                 a["common_change_models_alike"], a["correlation_models_alike"]))
    print("left out of M by check 4: %d; makers M and R share: %d; more than a repeat: %s"
          % (mixed, c, "yes" if more else "no"))
    for arm, s in say.items():
        print("%s (%s): %s" % (arm, word[arm], s))
    print(after)
    print("%.0f seconds" % (time.time() - begin))


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
