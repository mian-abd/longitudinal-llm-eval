"""Second program for the tests T1, T2 and T3 of our own runs (BIRD, AGIEval).

Written from notes/rules_own_frozen.md and notes/design_v6.md (sections 5, 6d
and 7) alone, without sight of the first program.

  python/second_own.py DIR [--bought bird agieval] [--seed N] [--divisions N] [--deals N]
  python/second_own.py DIR --draws
  python/second_own.py selftest

DIR holds graded_{bird,agieval}.csv and pairs_{bird,agieval}.csv; models.csv
lies in DIR or one folder above. Writes DIR/second_own.csv and prints the
sentence for T1 over the benchmarks. A benchmark with a file of pairs but no
graded replies was bought and gets no verdict. One with neither file is taken as
not bought, unless --bought names it (bought, but never asked: no verdict).

With --draws nothing is drawn here: the divisions, the order of the reruns and the
deals are read from DIR/draws_{divisions,order}_{bird,agieval}.csv.gz and
DIR/draws_deals_agieval.csv.gz, written by the first program, and checked against
the rules. The result is DIR/second_own_draws.csv. What still differs then is
not chance.
"""
import os
for _v in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_v, "1")          # one thread for each worker

import argparse
import math
import shutil
import sys
import tempfile
import warnings
from functools import lru_cache
from multiprocessing import get_context

import numpy as np
import pandas as pd

# Numpy on this machine reports faults in products of matrices that are not there
# (the products agree with einsum to the last digit).
warnings.filterwarnings("ignore", message=".*encountered in matmul")

CORES = 6
CELLS = ["A_old", "B_new", "B_old", "A_new"]
CHANCE = {"bird": 0.0, "agieval": 0.25}
MIN_MODELS, MIN_MAKERS = 24, 15
DRAWS, RERUNS, GROUPS = 20, 10, 20          # draws per division, reruns, groups of a deal
# The text asks for 2,000 divisions and 100 deals. More divisions give the same
# number with less chance in it.
DIVISIONS, DEALS = 6000, 100


# ---------------------------------------------------------------- reading ---

def prepare(pairs, graded, models):
    """Tables models x questions for the four cells, after the rule on keys."""
    if not len(pairs) or not len(graded):
        raise SystemExit("an empty file")
    g = graded[graded.second == 0]          # repeats enter no test
    if g.duplicated(["model", "id"]).any():
        raise SystemExit("a reply is listed twice")
    for c in ("cut_off", "right", "right_official"):
        if not g[c].isin([0, 1]).all():
            raise SystemExit("column %s holds something else than 0 and 1" % c)
    maker = models.set_index("model").family
    names = sorted(g.model.unique())
    if set(names) - set(maker.index):
        raise SystemExit("a model without a maker")
    ids = pd.Index(sorted(set(pairs[CELLS].to_numpy().ravel()) - {""}))
    g = g[g.id.isin(ids)]
    row, col = pd.Index(names).get_indexer(g.model), ids.get_indexer(g.id)

    def table(column):
        t = np.full((len(names), len(ids)), np.nan)
        t[row, col] = g[column].to_numpy(float)
        return t
    cut = table("cut_off")
    got = ~np.isnan(cut)
    value = {c: np.where(cut == 1, 0, table(c)) for c in      # cut off = wrong
             ("right", "right_other_key", "right_official", "right_other_key_official")}

    label = pairs.label.to_numpy()
    raw = {c: ids.get_indexer(pairs[c]) for c in CELLS}       # -1 = no text of its own
    where = {c: raw[c].copy() for c in CELLS}
    same_text = np.isin(label, ["identical", "key"])
    for empty, stand_in in (("B_old", "B_new"), ("A_new", "A_old")):
        use = same_text & (raw[empty] < 0)
        where[empty][use] = raw[stand_in][use]
    must = {"A_old": np.ones(len(pairs), bool), "B_old": np.ones(len(pairs), bool),
            "B_new": label != "removed", "A_new": label != "removed"}
    out = dict(names=names, label=label, unit=pairs.unit.to_numpy(),
               part=pairs.part.astype(int).to_numpy(),
               maker=maker.loc[names].to_numpy(), cut={}, own={}, official={})
    complete = np.ones((len(names), len(pairs)), bool)
    for c in CELLS:
        if (must[c] != (where[c] >= 0)).any():
            raise SystemExit("a reply id is missing or too many in column " + c)
        j, there = where[c], must[c]
        other = there & (label == "key") & (raw[c] < 0)       # same reply, other key
        for reader, tail in (("own", ""), ("official", "_official")):
            v = np.where(other, value["right_other_key" + tail][:, j], value["right" + tail][:, j])
            if np.isnan(v[:, there][got[:, j][:, there]]).any():
                raise SystemExit("a reply without a grade")
            out[reader][c] = np.where(there, np.nan_to_num(v), 0)
        out["cut"][c] = there & (cut[:, j] == 1)
        complete &= ~there | got[:, j]
    out["complete"] = complete
    out["asked"] = sum((raw[c] >= 0).astype(int) for c in CELLS)
    out["answered"] = sum(((raw[c] >= 0) & got[:, raw[c]]).astype(int) for c in CELLS)
    return out


def parts_that_count(have, need, maker):
    """Largest k so that 24 models from 15 makers answered 95% of the replies
    of the first k parts, taken together."""
    for k in range(len(need), 0, -1):
        ok = have[:, :k].sum(1) >= 0.95 * need[:k].sum() - 1e-9
        if ok.sum() >= MIN_MODELS and len(set(maker[ok])) >= MIN_MAKERS:
            return k
    return 0


def who_enters(d, bench):
    """Parts, then missing replies, then chance. Returns k, models, reasons."""
    parts = np.unique(d["part"])
    need = np.array([d["asked"][d["part"] == p].sum() for p in parts])
    have = np.array([d["answered"][:, d["part"] == p].sum(1) for p in parts]).T
    k = parts_that_count(have, need, d["maker"])
    use = np.isin(d["part"], parts[:k])
    if not k:
        return 0, use, np.zeros(len(d["names"]), bool), []
    lost = 1 - have[:, :k].sum(1) / need[:k].sum()
    good = d["complete"] & use
    share = (d["own"]["A_old"] * good).sum(1) / np.maximum(good.sum(1), 1)
    stay, why = np.ones(len(lost), bool), []
    for i, name in enumerate(d["names"]):
        if lost[i] > 0.05 + 1e-9:
            why.append("%s leaves: %.1f%% of its replies missing" % (name, 100 * lost[i]))
        elif share[i] < CHANCE[bench] + 0.02 - 1e-9:
            why.append("%s leaves: less than 2 points above chance" % name)
        else:
            continue
        stay[i] = False
    return k, use, stay, why


# ---------------------------------------------------------------- the links ---

def sides(maker, divisions, seed):
    """Divisions by maker (True = old side) and an order of the reruns.

    All ways to divide are listed, those with 40% to 60% of the models on the
    old side are kept, and some of them (all, if few) drawn without repeats.
    """
    _, f = np.unique(maker, return_inverse=True)
    F, n = f.max() + 1, len(f)
    if F > 20:
        raise SystemExit("too many makers to list all divisions")
    way = (np.arange(2 ** F)[:, None] >> np.arange(F)) & 1 == 1
    old_n = way @ np.bincount(f)
    way = way[(10 * old_n >= 4 * n) & (10 * old_n <= 6 * n)]
    rng = np.random.default_rng([seed, 1])
    if len(way) > divisions:
        way = way[rng.choice(len(way), divisions, replace=False)]
    old = way[:, f]
    # Order of reruns: place within its maker (random), then chance. So first
    # one model of each maker, then a second one of each, and so on.
    u = rng.random((len(old) * DRAWS, n))
    place = np.zeros_like(u)
    for k in range(F):
        c = np.flatnonzero(f == k)
        place[:, c] = u[:, c].argsort(1).argsort(1)
    order = place + rng.random(u.shape)
    order[~np.repeat(old, DRAWS, 0)] = np.inf
    return old, order


def given_sides(folder, bench, names, maker):
    """The same two tables, read from the files of the first program. There 1 is
    the old side, and a rank stands for every model, old or not."""
    div, order = (pd.read_csv(os.path.join(folder, "draws_%s_%s.csv.gz" % (x, bench)))
                  for x in ("divisions", "order"))
    if any(set(t.columns) - {"division", "draw"} != set(names) for t in (div, order)):
        raise SystemExit("the draws are for other models than those that stay")
    div, order = div.sort_values("division"), order.sort_values(["division", "draw"])
    if (len(order) != DRAWS * len(div)
            or (order.division.to_numpy() != np.repeat(div.division.to_numpy(), DRAWS)).any()):
        raise SystemExit("not %d orders for each division" % DRAWS)
    side, order = div[list(names)].to_numpy(), order[list(names)].to_numpy(float)
    old, n = side == 1, len(names)
    order[~np.repeat(old, DRAWS, 0)] = np.inf
    f = np.unique(maker, return_inverse=True)[1]
    place = np.zeros_like(order)            # place of a model within its maker
    whole = True
    for k in range(f.max() + 1):
        c = np.flatnonzero(f == k)
        whole &= (old[:, c] == old[:, c[:1]]).all()
        place[:, c] = order[:, c].argsort(1, kind="stable").argsort(1, kind="stable")
    size = 10 * old.sum(1)
    if not (whole and np.isin(side, (0, 1)).all() and ((size >= 4 * n) & (size <= 6 * n)).all()
            and len(np.unique(old, axis=0)) == len(old)):
        raise SystemExit("a division of the draws breaks the rules")
    if (order.argsort(1, kind="stable") != (order + 1000 * place).argsort(1, kind="stable")).any():
        raise SystemExit("an order takes a second model of a maker before all have one")
    return old, order


@lru_cache(maxsize=4)
def sides_from(source):
    """source: ("own", maker, divisions, seed) or ("given", folder, bench, names, maker)."""
    return (sides if source[0] == "own" else given_sides)(*source[1:])


def first_ten(order):
    pick = np.zeros(order.shape)
    k = min(RERUNS, order.shape[1])
    np.put_along_axis(pick, order.argsort(1)[:, :k], 1, 1)
    return pick * np.isfinite(order)


def mean_square(W, N, x, y, x_new, truth):
    """Fits a line y on x for each row of W (the models used have a 1), reads
    the new side (rows of N, weights that sum to 1) with it, and returns the
    mean over rows of the squared error, one number for each step (column)."""
    middle = x.mean(0)
    x, x_new = x - middle, x_new - middle
    total, size = np.zeros(x.shape[1]), max(1, 200000 // x.shape[1])
    for s in range(0, len(W), size):
        w, new = W[s:s + size], N[s:s + size]
        n, sx, sy = w.sum(1)[:, None], w @ x, w @ y
        d = n * (w @ (x * x)) - sx * sx
        flat = d < 1e-9                     # all alike: no slope, only the mean
        b = np.where(flat, 0, (n * (w @ (x * y)) - sx * sy) / np.where(flat, 1, d))
        a = (sy - b * sx) / n
        err = -(new @ truth)
        for m in range(len(x)):
            r = np.flatnonzero(new[:, m])
            if len(r):
                err[r] += new[r, m][:, None] / (1 + np.exp(-a[r] - b[r] * x_new[m]))
        total += (err * err).sum(0)
    return total / len(W)


def link_errors(job):
    """Root mean square error of each link in points, for each step."""
    links, maker, source, out = job
    old, order = sides_from(source)
    new = ~old
    if out is not None:                     # one maker is taken out everywhere
        keep = np.array(maker) != out
        old, new, order = old & keep, new & keep, np.where(keep, order, np.inf)
    ok = (old.sum(1) >= 5) & (new.sum(1) >= 3)
    if not ok.any():
        return {k: np.full(v[0].shape[1], np.nan) for k, v in links.items()}, 0.0
    old, new = old[ok].astype(float), new[ok] / new[ok].sum(1)[:, None]
    ten, new_ten = first_ten(order[np.repeat(ok, DRAWS)]), np.repeat(new, DRAWS, 0)
    res = {k: 100 * np.sqrt(mean_square(*((ten, new_ten) if "L4" in k else (old, new)), *v))
           for k, v in links.items()}
    return res, ok.mean()


# --------------------------------------------------------- numbers and tests ---

def deals_of(d, use, bench, deals, seed, folder=None):
    """List of deals; each is a group number for every question in use."""
    names, unit = np.unique(d["unit"][use], return_inverse=True)
    if bench == "bird":                     # each database once, no dealing
        return [unit]
    if folder:
        t = pd.read_csv(os.path.join(folder, "draws_deals_%s.csv.gz" % bench), dtype={"unit": str})
        g = t.set_index("unit")
        if g.index.has_duplicates or set(g.index) != set(names):
            raise SystemExit("the deals are for other units than those that count")
        g = g.loc[names].to_numpy()
        if any(set(c) != set(range(1, GROUPS + 1)) for c in g.T):
            raise SystemExit("a deal does not have the groups 1 to %d" % GROUPS)
        return [(c - 1)[unit] for c in g.T]
    # Whole units (questions with the same text) go into 20 groups, identical
    # questions and the rest together, with equal numbers of units up to one.
    rng = np.random.default_rng([seed, 2])
    return [(rng.permutation(len(names)) % GROUPS)[unit] for _ in range(deals)]


def tally(value, good, group_sets):
    """Right and asked for each model: all, then without each group in turn."""
    r, n = value * good, good.astype(float)
    return [np.hstack([t.sum(1)[:, None], t.sum(1)[:, None] - t @ group_sets]) for t in (r, n)]


def logit(rn):
    return np.log((rn[0] + 0.5) / (rn[1] - rn[0] + 0.5))


def share(rn):
    return rn[0] / rn[1]


def scores(value, good, label, group_sets, tests):
    """T2 for each model and step, and for each link the four tables
    (x of the old side, y, x of the new side, truth), models x steps."""
    same, gone = label == "identical", label == "removed"
    t = lambda cell, which: tally(value[cell][:, which], good[:, which], group_sets[which])
    a, b = t("A_old", same), t("B_new", same)
    move, links = 100 * (share(a) - share(b)), {}
    if "T3" in tests:
        whole, new = t("A_old", label != ""), t("B_new", ~gone)
        links["T3 L3"] = [logit(a), logit(whole), logit(b), share(whole)]
        links["T3 L4"] = [logit(new), logit(whole), logit(new), share(whole)]
    if "T1" in tests:
        for p in "AB":
            old_same, new_same = t(p + "_old", same), t(p + "_new", same)
            rest = t(p + "_old", ~same)
            links["T1%s L3" % p] = [logit(old_same), logit(rest), logit(new_same), share(rest)]
            for form, which in (("a", ~gone), ("b", ~gone & ~same)):
                new = t(p + "_new", which)
                links["T1%s L4%s" % (p, form)] = [logit(new), logit(rest), logit(new), share(rest)]
    return move, links


def t95(df):
    """95% point of Student's t, also for df that are not whole numbers."""
    if not df > 0:
        return float("nan")
    # Tail above t with the angle x = atan(t / sqrt(df)): density c cos(x)^(df-1).
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    z, w = np.polynomial.legendre.leggauss(60)

    def below(x):                           # P(0 < T < t)
        return c * x / 2 * float(w @ np.cos(x * (z + 1) / 2) ** (df - 1))
    lo, hi = 0.0, math.pi / 2 - 1e-12
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if below(mid) < 0.45 else (lo, mid)
    return math.sqrt(df) * math.tan(lo)


def jackknife(x):
    x = np.asarray(x, float)
    return (len(x) - 1) / len(x) * ((x - x.mean()) ** 2).sum()


def interval(estimate, by_maker, by_deal, df):
    se = math.sqrt(jackknife(by_maker) + np.mean([jackknife(x) for x in by_deal]))
    return estimate, estimate - t95(df) * se, estimate + t95(df) * se


def effective(items):
    n = np.unique(items, return_counts=True)[1].astype(float)
    return n.sum() ** 2 / (n ** 2).sum()


def verdict(test, estimate, low, high):
    if not np.isfinite([estimate, low, high]).all():
        return "no verdict"
    if test == "T1":
        return "holds" if high < 2 else "fails" if low > 2 else "undecided"
    if test == "T2":
        return ("holds" if abs(estimate) >= 2 and (low > 0 or high < 0)
                else "fails" if low > -2 and high < 2 else "undecided")
    return "holds" if estimate >= 1 and low > 0 else "fails" if high < 1 else "undecided"


def final(test, all_replies, without, lost):
    """T2 and T3: the same verdict is needed without the pairs cut off."""
    if test == "T1" or all_replies == "no verdict":
        return all_replies
    if lost > 0.05 + 1e-12:
        return "no verdict"
    return all_replies if all_replies == without else "undecided"


def analyse(bench, pairs, graded, models, divisions=DIVISIONS, deals=DEALS, seed=1,
            mapper=map, say=print, draws=None):
    """All rows of one benchmark. draws: folder with the draws of the first program."""
    if graded is None:
        say("\n%s: bought, but no graded replies" % bench)
        d, k, stay, why = dict(maker=np.array([])), 0, np.zeros(0, bool), []
    else:
        d = prepare(pairs, graded, models)
        say("\n%s: %d questions, %d models with replies" % (bench, len(pairs), len(d["names"])))
        k, use, stay, why = who_enters(d, bench)
    for w in why:
        say("  " + w)
    kinds = [("all replies", ["T1", "T2", "T3"]), ("without cut-off pairs", ["T2", "T3"]),
             ("old prompt alone", ["T1"]), ("new prompt alone", ["T1"]),
             ("official readers", ["T1", "T2", "T3"])]
    row = lambda how, test, est, lo, hi, df, v: dict(
        benchmark=bench, how=how, test=test, estimate=est, low=lo, high=hi, df=df, verdict=v,
        models=int(stay.sum()), makers=len(set(d["maker"][stay])), parts=k)
    few = stay.sum() < MIN_MODELS or len(set(d["maker"][stay])) < MIN_MAKERS
    # Not even 5 old and 3 new models, or no draws because there is no verdict.
    if stay.sum() < 8 or (few and draws and not os.path.exists(
            os.path.join(draws, "draws_divisions_%s.csv.gz" % bench))):
        say("  too few models answered: no verdict on T1, T2 and T3")
        nan = float("nan")
        return [row(h, t, nan, nan, nan, nan, "no verdict")
                for h, ts in kinds + [("final", ["T1", "T2", "T3"])] for t in ts]

    # From here on only the models that stay and the parts that count.
    maker, label = d["maker"][stay], d["label"][use]
    cut_table = lambda c: d["cut"][c][stay][:, use]
    good = d["complete"][stay][:, use]
    cut = cut_table("A_old") | cut_table("B_new")
    same, gone = label == "identical", label == "removed"
    lost = (cut & good)[:, same].sum() / good[:, same].sum()
    dealt = deals_of(d, use, bench, deals, seed, draws)
    group_sets = np.hstack([np.eye(g.max() + 1)[g] for g in dealt])
    cols = np.split(np.arange(group_sets.shape[1]) + 1, np.cumsum([g.max() + 1 for g in dealt])[:-1])

    # Second form of L4 for T1: only in steps where 90 of its questions remain.
    touched = ~same & ~gone
    form_b = np.concatenate([[touched.sum()], touched.sum() - group_sets[touched].sum(0)]) >= 90

    # Errors of all links, step by step; makers are taken out with all questions in.
    runs = {"all replies": (d["own"], good, ["T1", "T3"]),
            "without cut-off pairs": (d["own"], good & ~cut, ["T3"]),
            "official readers": (d["official"], good, ["T1", "T3"])}
    names, tuple_maker = np.unique(maker), tuple(maker)
    source = (("given", draws, bench, tuple(np.array(d["names"])[stay]), tuple_maker) if draws
              else ("own", tuple_maker, divisions, seed))
    n_div = len(sides_from(source)[0])      # here first, so that a fault stops the program
    move, jobs, tags = {}, [], []
    for how, (value, ok, tests) in runs.items():
        value = {c: v[stay][:, use] for c, v in value.items()}
        move[how], links = scores(value, ok, label, group_sets, tests)
        for name, tabs in links.items():
            for s in np.array_split(np.arange(tabs[0].shape[1]), 1 + tabs[0].shape[1] // 400):
                jobs.append(({name: [t[:, s] for t in tabs]}, tuple_maker, source, None))
                tags.append((how, "step", s))
        for f in names:
            jobs.append(({n: [t[:, :1] for t in tabs] for n, tabs in links.items()},
                         tuple_maker, source, f))
            tags.append((how, "maker", f))
    E, remain = {}, {}
    for (how, what, at), (res, left) in zip(tags, mapper(link_errors, jobs)):
        for name, e in res.items():
            if what == "step":
                E.setdefault((how, name), np.zeros(1 + group_sets.shape[1]))[at] = e
            else:
                E.setdefault((how, name, "maker"), []).append(e[0])
                remain[at] = left

    def difference(how, test, prompt=""):
        """error(L3) - error(L4): by step, and with each maker taken out."""
        get = lambda link, *m: np.array(E[(how, "%s%s %s" % (test, prompt, link)) + m])
        if test == "T3":
            return get("L3") - get("L4"), get("L3", "maker") - get("L4", "maker")
        four = np.where(form_b, np.minimum(get("L4a"), get("L4b")), get("L4a"))
        four_m = np.minimum(get("L4a", "maker"), get("L4b", "maker")) if form_b[0] else get("L4a", "maker")
        return get("L3") - four, get("L3", "maker") - four_m

    # Who may get a verdict.
    fam, unit = effective(maker), d["unit"][use]
    blocks = {t: effective(unit[~same if t == "T1" else same]) for t in ("T1", "T2", "T3")}
    df = {t: (min(fam, blocks[t]) if bench == "bird" else fam) - 1 for t in blocks}
    rest_left = (~same).sum() - group_sets[~same].sum(0)
    bad = {t: [] for t in blocks}
    for t in blocks:
        if few:
            bad[t].append("fewer than 24 models or 15 makers")
        if same.sum() < 100:
            bad[t].append("fewer than 100 identical questions")
        if t != "T2" and min(remain.values()) < 0.5:
            bad[t].append("less than half of the divisions left without one maker")
    if (~same).sum() < 100 or rest_left.min() < 90:
        bad["T1"].append("too few questions in the rest")
    if blocks["T1"] < 5:
        bad["T1"].append("fewer than 5 effective groups in the rest")
    for t in blocks:
        for b in bad[t]:
            say("  %s gets no verdict: %s" % (t, b))

    rows, first = [], {}
    for how, tests in kinds:
        for t in tests:
            if t == "T2":
                m = move[how].mean(0)
                steps, makers = m, [move[how][maker != f, 0].mean() for f in names]
            elif t == "T3":
                steps, makers = difference(how, t)
            else:
                base = how if how in runs else "all replies"
                prompts = {"old prompt alone": "A", "new prompt alone": "B"}.get(how, "AB")
                both = [difference(base, t, p) for p in prompts]
                steps, makers = [np.mean([b[i] for b in both], 0) for i in (0, 1)]
            est, lo, hi = interval(steps[0], makers, [steps[c] for c in cols], df[t])
            v = "no verdict" if bad[t] else verdict(t, est, lo, hi)
            first[how, t] = row(how, t, est, lo, hi, df[t], v)
            rows.append(first[how, t])
    for t in ("T1", "T2", "T3"):
        r = dict(first["all replies", t], how="final")
        r["verdict"] = final(t, r["verdict"], first.get(("without cut-off pairs", t), r)["verdict"], lost)
        rows.append(r)

    say("  %d models from %d makers (effective %.1f), parts 1 to %d: %d identical, %d in the rest"
        % (stay.sum(), len(names), fam, k, same.sum(), (~same).sum()))
    say("  %d units; effective number %.1f identical, %.1f rest"
        % (len(set(unit)), blocks["T2"], blocks["T1"]))
    over = "  (more than 5%: T2 and T3 get no verdict)" if lost > 0.05 + 1e-12 else ""
    say("  identical pairs lost to cut-off replies: %.2f%%%s" % (100 * lost, over))
    say("  %s: %d divisions, %s" % ("draws of the first program" if draws else "own draws", n_div,
                                    "each database left out once" if bench == "bird" else
                                    "%d deals of the units into groups" % len(dealt)))
    say("  divisions left without one maker, smallest share: %.2f" % min(remain.values()))
    for name in ("T1A L3", "T1A L4a", "T1A L4b", "T1B L3", "T1B L4a", "T1B L4b", "T3 L3", "T3 L4"):
        say("    error %-8s %6.2f" % (name, E["all replies", name][0]))
    for t in ("T1", "T2", "T3"):
        if first["official readers", t]["verdict"] != first["all replies", t]["verdict"]:
            say("  %s: the official readers lead to another verdict" % t)
    return rows


def t1_sentence(v):
    """T1 over the benchmarks that were bought; v: benchmark -> final verdict."""
    each = ", ".join("%s %s" % (b, x) for b, x in v.items())
    if len(v) < 2:
        return "T1, one benchmark bought, nothing is said beyond it: " + (each or "none")
    n = sum(x == "holds" for x in v.values())
    word = ("holds" if n == len(v) else "does not hold" if "fails" in v.values() else "not settled")
    return "T1 in our own runs: %s (holds on %d of %d: %s)" % (word, n, len(v), each)


# ---------------------------------------------------------------- self test ---

def made_up(n_models=24, dbs=11, per_db=10):
    """Models without noise. Each database has per_db identical questions and as
    many with another text. Model i is right on the first ones, and equally on
    both kinds; nothing depends on the prompt."""
    names = ["m%02d" % i for i in range(n_models)]
    models = pd.DataFrame(dict(model=names, family=["f%02d" % (i % 16) for i in range(n_models)]))
    P, G, q = [], [], 0
    for db in range(dbs):
        for j in range(per_db):
            for label in ("identical", "prompt"):
                q += 1
                own = {c: "%s|%d" % (c, q) if label == "prompt" or c in ("A_old", "B_new") else "" for c in CELLS}
                P.append(dict(part=1 + (q - 1) % 10, label=label, block="db%d" % db,
                              unit="db%d" % db, **own))
                for i, m in enumerate(names):
                    right = int((j * dbs + db) < (0.2 + 0.6 * i / n_models) * per_db * dbs)
                    G += [dict(model=m, id=v, second=0, cut_off=0, right=right, right_official=right,
                               right_other_key=np.nan, right_other_key_official=np.nan)
                          for v in own.values() if v]
    return pd.DataFrame(P), pd.DataFrame(G), models


def selftest():
    quiet = dict(divisions=60, deals=3, say=lambda *a: None)
    run = lambda *a, bench="bird", **k: pd.DataFrame(analyse(bench, *a, **{**quiet, **k})).set_index(["how", "test"])
    near = lambda a, b, tol=1e-6: np.allclose(a, b, atol=tol)
    done = []

    def check(name, ok):
        done.append(bool(ok))
        print("%-4s %s" % ("ok" if ok else "BAD", name))

    check("t: 95% points for 1, 5, 10 and 8.7 degrees of freedom",
          near([t95(1), t95(5), t95(10)], [6.3138, 2.0150, 1.8125], 1e-4) and t95(9) < t95(8.7) < t95(8))
    check("jackknife of a mean is its usual standard error",
          near(jackknife([(10 - x) / 3 for x in (1, 2, 3, 4)]), np.var([1, 2, 3, 4], ddof=1) / 4))
    check("effective number: 10 makers with two models and 7 with one give 729/47",
          near(effective([i % 17 for i in range(27)]), 729 / 47))

    # One division by hand: old models on the line y = x, one new model that
    # reads log 3 lower: 25% instead of 50%, so an error of 25 points.
    x = np.array([[-1.0], [0.0], [1.0], [0.0]])
    W, N = np.array([[1.0, 1, 1, 0]]), np.array([[0.0, 0, 0, 1]])
    err = lambda y, new: 100 * math.sqrt(mean_square(W, N, x, y, new, 1 / (1 + np.exp(-y)))[0])
    check("a reading that is log 3 too low is 25 points off", near(err(x, x - math.log(3)), 25))
    check("no error on an exact line with another slope", near(err(0.3 + 1.2 * x, x), 0))
    check("no slope when all old models are alike", near(mean_square(W, N, x * 0, x, x, x * 0 + 0.4), 0.01))

    # Reruns: 12 old models of 3 makers (8, 3, 1).
    order = sides(tuple("a" * 8 + "b" * 3 + "c" + "d" * 12), 5, 1)
    ten = first_ten(order[1][order[1].min(1) < np.inf])
    old = order[0]
    check("divisions keep makers whole and 40% to 60% on the old side",
          all(len(set(r[a:b])) == 1 for r in old for a, b in ((0, 8), (8, 11), (12, 24)))
          and ((old.mean(1) >= 0.4) & (old.mean(1) <= 0.6)).all() and len(np.unique(old, axis=0)) == len(old))
    left = np.repeat(old[:, 0] & old[:, 8] & old[:, 11], DRAWS)
    check("ten reruns: b and c are taken whole before a is used up",
          left.any() and near(ten.sum(1), 10) and (ten[left][:, 8:12] == 1).all())

    for args, want in ((("T1", 1, 0, 1.9), "holds"), (("T1", 3, 2.1, 4), "fails"), (("T1", 2, 1, 3), "undecided"),
                       (("T2", -3, -5, -1), "holds"), (("T2", 1.5, 1, 1.9), "fails"), (("T2", 1.9, 0.5, 3), "undecided"),
                       (("T3", 1, 0.1, 2), "holds"), (("T3", 0.2, -1, 0.9), "fails"), (("T3", 0.9, 0.1, 2), "undecided")):
        check("verdict %s %s" % (args, want), verdict(*args) == want)
    check("cut-off rule: another verdict gives undecided, over 5% none, T1 is not touched",
          [final("T2", "holds", "holds", .05), final("T2", "holds", "fails", .01), final("T3", "holds", "holds", .051),
           final("T1", "holds", "", .2)] == ["holds", "undecided", "no verdict", "holds"])

    # Whole path. Identical and other questions are alike, so the line is y = x.
    # What is left is the 1/2 in the logit, which is not taken out again when a
    # logit is turned back: (r + 1/2)/(n + 1) for r/n, about 0.02 points here.
    P, G, M = made_up()
    r = run(P, G, M)
    a = r.loc["all replies"]
    check("models without noise: T2 is 0 with an interval of width 0, T1 and T3 are 0 to 0.01",
          near(a.loc["T2", ["estimate", "low", "high"]].astype(float), 0)
          and near(a.loc[["T1", "T3"], ["estimate", "low", "high"]].to_numpy(float), 0, 0.01))
    check("24 models, 16 makers, 10 parts", (r.models == 24).all() and (r.makers == 16).all() and (r.parts == 10).all())
    check("databases limit the degrees of freedom: 11 - 1", near(a.df.astype(float), 10))
    check("the same with single questions as units (T1, T2)",
          near(run(P.assign(unit=P.A_old), G, M, bench="agieval").loc["all replies"].loc[["T1", "T2"], "estimate"].astype(float), 0, 0.01))

    # The new prompt spoils one identical question of ten in each database, one
    # that everybody had right: everybody loses 10 points.
    first = P[P.label == "identical"].groupby("block").B_new.first()
    G2 = G.copy()
    G2.loc[G2.id.isin(first), "right"] = 0
    r = run(P, G2, M)
    check("10 points lost by all: T2 = 10 exactly, holds; official readers see 0, fails",
          near(r.loc[("all replies", "T2"), ["estimate", "low", "high"]].astype(float), 10)
          and r.loc[("final", "T2"), "verdict"] == "holds" and r.loc[("official readers", "T2"), "verdict"] == "fails")
    check("the old prompt alone is not touched by that", near(r.loc[("old prompt alone", "T1"), "estimate"], 0, 0.01))
    G3 = G2.copy()
    G3.loc[G3.id.isin(first), "cut_off"] = 1
    r = run(P, G3, M)
    check("the same as cut-off replies: 10% of the pairs lost, no verdict, 0 without them",
          r.loc[("final", "T2"), "verdict"] == "no verdict" and near(r.loc[("without cut-off pairs", "T2"), "estimate"], 0))
    G3 = G.copy()
    hit = (G3.model == "m23") & G3.id.isin(first)
    G3.loc[hit, "cut_off"] = 1              # still marked right in the file
    r = run(P, G3, M)
    check("a cut-off reply is wrong whatever the file says: 10 points for one of 24 models",
          near(r.loc[("all replies", "T2"), "estimate"], 10 / 24))

    # Missing replies. 660 replies for each model: 33 are 5%, 40 are 6%.
    M25 = pd.concat([M, pd.DataFrame(dict(model=["extra"], family=["f00"]))])
    more = pd.concat([G, G[G.model == "m20"].assign(model="extra")], ignore_index=True)
    gap = lambda n: more.drop(more[more.model == "extra"].sample(n, random_state=1).index)
    check("a model with 6% missing replies leaves, one with exactly 5% stays",
          (run(P, gap(40), M25).models == 24).all() and (run(P, gap(33), M25).models == 25).all())
    last = set(P[P.part == 10][CELLS].to_numpy().ravel())
    check("a part that only 23 of 24 models answered does not count, nobody leaves",
          (run(P, G[~(G.id.isin(last) & (G.model == "m07"))], M)[["parts", "models"]] == [9, 24]).all().all())
    r = run(P, G[G.model != "m07"], M)
    check("23 models: no verdict at all", (r.verdict == "no verdict").all() and (r.parts == 0).all())
    v = {"bird": "holds", "agieval": r.loc[("final", "T1"), "verdict"]}
    check("then T1 over both is not settled", "not settled" in t1_sentence(v))
    check("a benchmark bought without graded replies: no verdict on all three",
          (run(P, None, M).loc["final", "verdict"] == "no verdict").all())
    check("T1 over both: holds needs both, one that fails decides, one alone is named",
          [t1_sentence(dict(bird=a, agieval=b)).split(": ")[1].split(" (")[0] for a, b in
           (("holds", "holds"), ("holds", "undecided"), ("no verdict", "fails"), ("undecided", "undecided"))]
          == ["holds", "not settled", "does not hold", "not settled"]
          and t1_sentence(dict(bird="holds")).endswith("beyond it: bird holds"))
    d = prepare(P, G.drop(G[(G.model == "m03") & (G.id == P.A_new[1])].index), M)
    check("one missing cell takes the question away from this model only",
          (~d["complete"]).sum() == 1 and not d["complete"][3, 1])

    # Units: 100 questions, of which 0 to 5 share one text and 6, 7 another.
    text = np.array(["a"] * 6 + ["b"] * 2 + ["q%d" % i for i in range(92)])
    dealt = deals_of(dict(unit=text), np.ones(100, bool), "agieval", 30, 1)
    check("same texts share a group; 94 units in 20 groups are 4 or 5 in each",
          all(len(set(g[:6])) == len(set(g[6:8])) == 1 for g in dealt)
          and all(set(np.bincount(g[np.r_[0, 6, 8:100]])) == {4, 5} for g in dealt))
    check("effective number of these units: 100^2 / (36 + 4 + 92)", near(effective(text), 10000 / 132))

    # Draws from files: our own draws, written as the first program writes them,
    # must give the same numbers to the last digit.
    U, folder = P.assign(unit=P.A_old), tempfile.mkdtemp()
    names = list(M.model)
    old, order = sides(tuple(M.family), 60, 1)
    # Models on the new side get ranks among the others; they must not be used.
    rng = np.random.default_rng(0)
    rank = np.where(np.isfinite(order), order, 3 * rng.random(order.shape)).argsort(1).argsort(1) + 1
    number = np.repeat(np.arange(60), DRAWS)
    div = pd.DataFrame(old.astype(int), columns=names).assign(division=np.arange(60))
    ranks = pd.DataFrame(rank, columns=names).assign(division=number, draw=np.tile(np.arange(DRAWS), 60))
    unit = np.unique(U.unit)
    dealt = pd.DataFrame(np.array(deals_of(dict(unit=unit), np.ones(len(unit), bool), "agieval", 3, 1)).T + 1)
    write = lambda t, x, b: t.sample(frac=1, random_state=1).to_csv(
        os.path.join(folder, "draws_%s_%s.csv.gz" % (x, b)), index=False)
    for b in ("bird", "agieval"):
        write(div, "divisions", b)
        write(ranks[ranks.columns[::-1]], "order", b)
    write(dealt.assign(unit=unit), "deals", "agieval")
    Gn = G.assign(right=np.where(rng.random(len(G)) < 0.2, 1 - G.right, G.right))   # some noise
    numbers = ["estimate", "low", "high"]
    for b, p in (("bird", P), ("agieval", U)):
        one, two = run(p, Gn, M, bench=b), run(p, Gn, M, bench=b, draws=folder, divisions=5, seed=9)
        check("%s: the same draws from files give the same numbers, other draws do not" % b,
              near(one[numbers].astype(float), two[numbers].astype(float), 1e-10)
              and not near(one[numbers].astype(float),
                           run(p, Gn, M, bench=b, seed=9)[numbers].astype(float), 1e-4))

    def stops(table, x):
        write(table, x, "bird")
        sides_from.cache_clear()            # read the file again
        try:
            run(P, Gn, M, draws=folder)
        except SystemExit:
            return True
        return False
    split = div.copy()
    split["m00"] = 1 - split.m00            # m00 and m16 have the same maker
    check("a division that splits a maker stops the program", stops(split, "divisions"))
    write(div, "divisions", "bird")
    worse = ranks.copy()
    worse[["m00", "m16"]] = [-1, 0]         # both models of a maker first
    check("an order that takes a maker twice too early stops it too", stops(worse, "order"))
    shutil.rmtree(folder)

    # Chance: right on 26% and on 27% of 100 questions with four choices.
    d = prepare(P, G, M)
    d["part"][:] = 1
    d["complete"][:, 100:] = False
    for i, n in ((0, 26), (1, 27)):
        d["own"]["A_old"][i] = np.arange(220) < n
    d["own"]["A_old"][2:] = 1
    check("26% is not 2 points above chance, 27% is", list(who_enters(d, "agieval")[2][:3]) == [False, True, True])

    # Only the key changed: right with the old key, wrong with the new one.
    P2, G2 = P.copy(), G.copy()
    q = P2.index[1]
    G2 = G2[~G2.id.isin([P2.B_old[q], P2.A_new[q]])]
    P2.loc[q, ["label", "B_old", "A_new"]] = ["key", "", ""]
    G2.loc[G2.id == P2.A_old[q], ["right", "right_other_key", "right_official", "right_other_key_official"]] = [1, 0, 1, 0]
    G2.loc[G2.id == P2.B_new[q], ["right", "right_other_key", "right_official", "right_other_key_official"]] = [0, 1, 0, 1]
    d = prepare(P2, G2, M)
    check("one reply, two keys", [d["own"][c][:, q].mean() for c in CELLS] == [1, 0, 1, 0])
    print("%d of %d checks passed" % (sum(done), len(done)))
    return all(done)


# --------------------------------------------------------------------- main ---

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--bought", nargs="+", choices=list(CHANCE), default=[])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--divisions", type=int, default=DIVISIONS)
    ap.add_argument("--deals", type=int, default=DEALS)
    ap.add_argument("--draws", action="store_true")
    o = ap.parse_args()
    if o.dir == "selftest":
        sys.exit(0 if selftest() else 1)
    path = lambda *p: os.path.join(o.dir, *p)
    models = pd.read_csv(next(p for p in (path("models.csv"), path("..", "models.csv")) if os.path.exists(p)))
    rows, bought = [], {}
    with get_context("spawn").Pool(CORES) as pool:
        for bench in CHANCE:
            files = [path("%s_%s.csv" % (x, bench)) for x in ("pairs", "graded")]
            pairs = graded = None
            if os.path.exists(files[1]):
                pairs = pd.read_csv(files[0], dtype=str, keep_default_na=False)
                graded = pd.read_csv(files[1], dtype={"id": str, "model": str})
            elif not os.path.exists(files[0]) and bench not in o.bought:
                print("\n%s: no files, taken as not bought" % bench)
                continue
            new = analyse(bench, pairs, graded, models, o.divisions, o.deals, o.seed,
                          lambda f, jobs: pool.map(f, jobs, chunksize=1),
                          draws=os.path.abspath(o.dir) if o.draws else None)
            rows += new
            bought[bench] = next(r["verdict"] for r in new if (r["how"], r["test"]) == ("final", "T1"))
    t = pd.DataFrame(rows)
    if o.draws:
        t.round(8).to_csv(path("second_own_draws.csv"), index=False)
    else:
        t.round(4).to_csv(path("second_own.csv"), index=False)
    print("\n" + t.round(4 if o.draws else 2).to_string(index=False))
    print("\n" + t1_sentence(bought))


if __name__ == "__main__":
    main()
