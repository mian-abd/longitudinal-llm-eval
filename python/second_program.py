"""Second program for design v6, written from notes/design_v6.md alone (sections 4, 5, 6c, 7).

    .venv/bin/python python/second_program.py SET [SET ...]      tests T1, T2, T3 for each set
    .venv/bin/python python/second_program.py minus SETA SETB    exposed minus control
    .venv/bin/python python/second_program.py selftest           made-up examples with known answers

Reads data/derived/second/SET/, writes data/derived/second/second_SET.csv (one row per number and seed).
Options after the names, as name=value: see OPT. All numbers are in points of share right.
L4a reads the whole new score, L4b only new questions without an identical old one.
"""
import os
for v in ("VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(v, "1")
import math, sys, time
from multiprocessing import Pool
from pathlib import Path
import numpy as np
import pandas as pd

# Some numpy builds on Mac raise false warnings in matrix products; run() stops if an eligible number is not finite.
np.seterr(divide="ignore", over="ignore", invalid="ignore")
DATA = Path(__file__).resolve().parent.parent / "data" / "derived" / "second"
OPT = dict(
    seeds="101,202,303",
    divisions="200", draws="20", old="10", groups="20",
    deals="20",          # deals of the blocks into groups, for numbers that can get a verdict
    deals_beside="5",    # the same for numbers without a verdict
    cores="6", out="yes")


def opt(name):
    return int(OPT[name])


# ---------- reading ----------
def load(name):
    d = DATA / name
    about = pd.read_csv(d / "about.csv").iloc[0]
    qo, qn, m = (pd.read_csv(d / f, dtype=str, keep_default_na=False)
                 for f in ("questions_old.csv", "questions_new.csv", "models.csv"))
    old, new = (pd.read_csv(d / f).set_index("model").loc[m.model] for f in ("old.csv.gz", "new.csv.gz"))
    old, new = old[qo.question].to_numpy(float), new[qn.question].to_numpy(float)
    if np.isnan(old).any() or np.isnan(new).any():
        sys.exit(name + ": missing answers; the text does not say how to treat them")
    return prepare(name, about.setup, about.answers, float(about.chance_old), old, new, qo, qn, m.model, m.family)


def prepare(name, setup, answers, chance, old, new, qo, qn, model, family):
    """Averages several new copies of one old question and applies the rule for who enters."""
    qn = qn.assign(identical=qn.label == "identical")
    key = np.where(qn.same_as_old != "", qn.same_as_old + "|" + qn.identical.astype(str), "new|" + qn.question)
    first, code = np.unique(key, return_index=True, return_inverse=True)[1:]
    if len(first) < len(key):
        H = np.zeros((len(key), len(first)))
        H[np.arange(len(key)), code] = 1
        new, qn = new @ H / H.sum(0), qn.iloc[first].reset_index(drop=True)
    calls = (qo.wants_call == "TRUE").to_numpy()
    fc = bool(calls.any())                                   # function calling: right on 2% of the calls instead
    enter = (old[:, calls].mean(1) >= 0.02 - 1e-12) if fc else (old.mean(1) >= chance + 0.02 - 1e-12)
    qo = qo.assign(identical=qo.question.isin(set(qn.same_as_old[qn.identical])))
    fam = np.asarray(family)[enter]
    return dict(name=name, setup=setup, answers=answers, fc=fc, old=old[enter], new=new[enter], qo=qo, qn=qn,
                fam=fam, model=np.asarray(model)[enter], left_out=int((~enter).sum()), eff=effective(fam))


def effective(labels):
    """(sum n)^2 / sum n^2 over the groups named by the labels."""
    n = np.unique(np.asarray(labels, str), return_counts=True)[1]
    return n.sum() ** 2 / (n ** 2).sum() if len(n) else 0.0


# ---------- small tools ----------
def t95(df):
    """95% point of Student's t for any df > 0: with t = sqrt(df) tan(a) the density is cos(a)^(df - 1)."""
    if df <= 0:
        return math.inf
    c = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi)
    if df < 1:                                               # far tail, where sin(u) = u to 3 digits
        u = (0.05 * df / c) ** (1 / df)
        return math.sqrt(df) / math.tan(u) if u > 0 else math.inf
    a = np.linspace(0, math.pi / 2, 400001)[:-1]
    f = np.cos(a) ** (df - 1)
    area = np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2) * (a[1] - a[0])])
    return math.sqrt(df) * math.tan(np.interp(0.45, c * area, a))


def logit(right, n):
    return np.log((right + 0.5) / (n - right + 0.5))


def deal(blocks, seed, i):
    """Deal number i of the blocks into 20 groups of about equal numbers of blocks: {block: group}."""
    b = np.unique(blocks)
    return dict(zip(np.random.default_rng([seed, 2, i]).permutation(b), np.arange(len(b)) % opt("groups")))


def counts(X, use, group, G):
    """Right answers per model and number of questions: column 0 all used ones, column k + 1 without group k."""
    H = np.repeat(use[:, None], G + 1, 1) & (group[:, None] != np.arange(-1, G))
    return X @ H.astype(float), H.sum(0).astype(float)


def summary(families, questions, df):
    """families: the estimate, then one value per family left out; questions: deals x groups left out."""
    def var(x):
        return (x.shape[-1] - 1) / x.shape[-1] * ((x - x.mean(-1, keepdims=True)) ** 2).sum(-1)
    a, b = var(families[1:]), var(questions).mean()
    s, t = math.sqrt(a + b), t95(df)
    half = 0.0 if s == 0 else t * s                          # nan if a step could not be computed
    return dict(estimate=families[0], se_families=math.sqrt(a), se_questions=math.sqrt(b), se=s, df=df,
                low=families[0] - half, high=families[0] + half)


# ---------- divisions and draws ----------
def divisions(fam, rng):
    """Rows of True (old side) per model: all balanced divisions, or 200 different ones at random."""
    names, code, size = np.unique(fam, return_inverse=True, return_counts=True)
    F, want = len(names), opt("divisions")
    if F <= 20:
        S = (np.arange(2 ** F)[:, None] >> np.arange(F)) & 1
    else:
        S = np.unique(rng.integers(0, 2, (200 * want, F)), axis=0)
    p = S @ size / size.sum()
    S = S[(p >= 0.4 - 1e-9) & (p <= 0.6 + 1e-9)]
    found = len(S)
    if found > want:
        S = S[rng.choice(found, want, replace=False)]
    return S[:, code].astype(bool), found


def draw_order(fam, rows, rng):
    """Order in which L4 takes models: first one of each family, then a second one of each, and so on."""
    turn, u = np.empty((rows, len(fam))), rng.random((rows, len(fam)))
    for f in np.unique(fam):
        i = np.flatnonzero(fam == f)
        turn[:, i] = u[:, i].argsort(1).argsort(1)
    return turn + rng.random((rows, len(fam)))               # the order inside a round is drawn apart


def remaining(side, fam):
    """For each family: which divisions still have 5 old and 3 new models without it."""
    return {f: ((side & (fam != f)).sum(1) >= 5) & ((~side & (fam != f)).sum(1) >= 3) for f in np.unique(fam)}


# ---------- links ----------
def link(xo, xn, y, truth, old, new):
    """Line of y on xo over the old side of each row; root mean square, over rows, of the mean error in points."""
    mx, my = xo.mean(), y.mean()
    x, z, k = xo - mx, y - my, old.sum(1)
    sx, sz, sxx, sxz = old @ x, old @ z, old @ (x * x), old @ (x * z)
    v = sxx - sx * sx / k
    b = np.where(v > 1e-12, (sxz - sx * sz / k) / np.where(v > 1e-12, v, 1), 0)
    a = my + (sz - b * sx) / k
    e = 1 / (1 + np.exp(-(a[:, None] + b[:, None] * (xn - mx)))) - truth
    return math.sqrt(((100 * (e * new).sum(1) / new.sum(1)) ** 2).mean())


def links(d, part, kinds, seed, deals):
    """error(L3), error(L4a), error(L4b) for one target: [3, 1 + families] and [deals, 3, groups]."""
    qo, qn, fam = d["qo"], d["qn"], d["fam"]
    ido, idn = qo.identical.to_numpy(), qn.identical.to_numpy()
    target = np.ones(len(qo), bool) if part == "whole" else ~ido
    keep_o, keep_n, kept = np.ones(len(qo), bool), np.ones(len(qn), bool), "all"
    if kinds and d["fc"]:                                    # kinds that make up at least 5% of the target
        p = qo.wants_call[target].value_counts(normalize=True)
        kept = sorted(p.index[p >= 0.05])
        keep_o, keep_n = qo.wants_call.isin(kept).to_numpy(), qn.wants_call.isin(kept).to_numpy()
        kept = "+".join({"TRUE": "call", "FALSE": "no call"}[k] for k in kept)
    rng = np.random.default_rng([seed, 1])                   # the same divisions and draws for all targets
    side, found = divisions(fam, rng)
    K, order = opt("draws"), draw_order(fam, len(side) * opt("draws"), rng)
    left = remaining(side, fam)

    def sides(gone=None):
        """Old and new side for L3, ten old models and new side for L4, as numbers, without one family."""
        stay, ok = fam != gone, np.ones(len(side), bool) if gone is None else left[gone]
        old, new = side & stay, ~side & stay
        turn = np.where(np.repeat(old, K, 0), order, np.inf)[np.repeat(ok, K)]
        m = min(opt("old"), len(fam))
        ten = (turn <= np.partition(turn, m - 1, 1)[:, m - 1:m]) & np.isfinite(turn)
        return [x.astype(float) for x in (old[ok], new[ok], ten, np.repeat(new[ok], K, 0))]

    def tables(where, G):
        go, gn = (q.block_unit.map(where).fillna(-9).to_numpy(int) for q in (qo, qn))
        return [counts(X, use, g, G) for X, use, g in (
            (d["old"], keep_o & target, go), (d["old"], keep_o & ido, go), (d["new"], keep_n & idn, gn),
            (d["new"], keep_n, gn), (d["new"], keep_n & ~idn, gn))]

    def errors(tabs, k, sides):
        (T, nT), (Io, nIo), (In, nIn), W, N = tabs
        old, new, ten, new4 = sides
        if not len(old) or nT[k] == 0:
            return np.full(3, np.nan)
        y, truth = logit(T[:, k], nT[k]), T[:, k] / nT[k]
        e = [link(logit(Io[:, k], nIo[k]), logit(In[:, k], nIn[k]), y, truth, old, new), 0, np.inf]
        for j, (R, n) in enumerate((W, N), 1):
            if j == 1 or (n[0] >= 100 and n[k] >= 90):
                x = logit(R[:, k], n[k])
                e[j] = link(x, x, y, truth, ten, new4)
        return e

    blocks = np.concatenate([qo.block_unit[keep_o], qn.block_unit[keep_n]])
    G, everyone = min(opt("groups"), len(np.unique(blocks))), sides()
    tabs = [tables(deal(blocks, seed, i), G) for i in range(deals)]
    by_family = np.array([errors(tabs[0], 0, s) for s in [everyone] + [sides(f) for f in np.unique(fam)]]).T
    by_group = np.array([np.transpose([errors(t, k, everyone) for k in range(1, G + 1)]) for t in tabs])
    rest = keep_o & ~ido
    info = dict(kinds=kept, identical=int(tabs[0][1][1][0]), target=int(tabs[0][0][1][0]), new_only=int(tabs[0][4][1][0]),
                divisions=len(side), balanced=found, groups=G, effective_groups=effective(qo.block_unit[rest]),
                share_left=min(x.mean() for x in left.values()), smallest_target=int(min(t[0][1].min() for t in tabs)),
                deals=deals)
    return by_family, by_group, info


def change(d, use_old, seed, deals, blocks=None):
    """Change of identical questions, old minus new, per model: [models] in full and [deals, models, groups]."""
    qo, qn, out = d["qo"], d["qn"], []
    use_o = qo.identical.to_numpy() & use_old
    use_n = (qn.identical & qn.same_as_old.isin(set(qo.question[use_o]))).to_numpy()
    blocks = np.concatenate([qo.block_unit, qn.block_unit]) if blocks is None else blocks
    G = min(opt("groups"), len(np.unique(blocks)))
    for i in range(deals):
        where = deal(blocks, seed, i)
        go, gn = (q.block_unit.map(where).fillna(-9).to_numpy(int) for q in (qo, qn))
        (O, no), (N, nn) = counts(d["old"], use_o, go, G), counts(d["new"], use_n, gn, G)
        out.append(100 * (O / no - N / nn))
    return out[0][:, 0], np.array(out)[:, :, 1:]


def without(c, fam, families):
    """Mean over models, then the same without each family."""
    return np.array([c.mean()] + [c[fam != f].mean() for f in families])


# ---------- verdicts ----------
def verdict(test, r):
    e, lo, hi = r["estimate"], r["low"], r["high"]
    holds, fails = {"T1": (hi < 2, lo > 2),
                    "T2": (abs(e) >= 2 and (lo > 0 or hi < 0), lo > -2 and hi < 2),
                    "T3": (e >= 1 and lo > 0, hi < 1)}[test]
    return "holds" if holds else "fails" if fails else "undecided"


def barred(test, d, info):
    """Why a test gives no verdict for this set; empty if it does."""
    n, rules = len(d["fam"]), [
        ((d["setup"] == "same") != (test == "T1"), "set-up " + d["setup"]),
        (d["answers"] != "rerun", "answers " + d["answers"])]
    rules += [(n < 30, "%d models" % n), (info["identical"] < 100, "%d identical" % info["identical"])]
    if test == "T1":
        rules += [(info["target"] < 100, "%d in the rest" % info["target"]),
                  (info["smallest_target"] < 90, "%d in the rest without one block" % info["smallest_target"]),
                  (info["effective_groups"] < 5, "%.1f effective groups" % info["effective_groups"])]
    if test != "T2":
        rules += [(info["share_left"] < 0.5, "%.0f%% of the divisions left" % (100 * info["share_left"]))]
    return ", ".join(why for bad, why in rules if bad)


def run(d, seed):
    families, rows = np.unique(d["fam"]), []

    def add(quantity, by_family, by_group, df, test="", info=None, decides=True):
        r = dict(set=d["name"], seed=seed, quantity=quantity, **summary(by_family, by_group, df), verdict="", applies="")
        if test and decides:
            r["applies"] = barred(test, d, info)
            r["verdict"] = "not eligible" if r["applies"] else verdict(test, r)
            if not r["applies"] and not math.isfinite(r["se"] + r["estimate"]):
                sys.exit(d["name"] + ": %s cannot be computed" % quantity)
        elif test:
            r["applies"] = "shown beside, no verdict"
        r.update({k: (info or {}).get(k, "") for k in (
            "kinds", "identical", "target", "new_only", "divisions", "balanced", "groups",
            "effective_groups", "share_left", "smallest_target", "deals")})
        rows.append(r)

    for kinds in ([True, False] if d["fc"] else [True]):
        many = kinds and d["setup"] == "same"
        f, q, info = links(d, "rest", kinds, seed, opt("deals" if many else "deals_beside"))
        df = min(d["eff"], info["effective_groups"]) - 1
        tag = "" if not d["fc"] else " [%s]" % info["kinds"] if kinds else " [all entries]"
        add("T1 rest: L3 - min(L4)" + tag, f[0] - f[1:].min(0), q[:, 0] - q[:, 1:].min(1), df, "T1", info, kinds)
        for j, name in enumerate(("error L3", "error L4a, whole new score", "error L4b, new questions only")):
            if j < 2 or np.isfinite(f[2]).all():
                add("   rest: " + name + tag, f[j], q[:, j], df, info=info)
    many = opt("deals" if d["setup"] == "changed" else "deals_beside")
    f, q, info = links(d, "whole", True, seed, many)
    df = d["eff"] - 1
    add("T3 whole: L3 - L4", f[0] - f[1], q[:, 0] - q[:, 1], df, "T3", info)
    add("   whole: error L3", f[0], q[:, 0], df, info=info)
    add("   whole: error L4", f[1], q[:, 1], df, info=info)
    c, g = change(d, np.ones(len(d["qo"]), bool), seed, many)
    add("T2 change of identical, old - new", without(c, d["fam"], families), g.mean(1), df, "T2", dict(info, deals=many))
    if d["fc"]:
        for k, label in (("TRUE", "a call"), ("FALSE", "no call")):
            c, g = change(d, (d["qo"].wants_call == k).to_numpy(), seed, opt("deals_beside"))
            add("   change of identical, wants " + label, without(c, d["fam"], families), g.mean(1), df)
    return rows


def minus(a, b, seed):
    """Exposed minus control on the questions identical in both sets; families and deals shared."""
    A, B = load(a), load(b)
    use = [d["qo"].question.isin(set(x["qo"].question[x["qo"].identical])).to_numpy() for d, x in ((A, B), (B, A))]
    blocks = np.concatenate([q.block_unit for d in (A, B) for q in (d["qo"], d["qn"])])
    families = np.union1d(A["fam"], B["fam"])
    (ca, ga), (cb, gb) = (change(d, u, seed, opt("deals"), blocks) for d, u in zip((A, B), use))
    r = summary(without(ca, A["fam"], families) - without(cb, B["fam"], families), ga.mean(1) - gb.mean(1),
                min(A["eff"], B["eff"]) - 1)
    r["verdict"] = "excludes 0" if r["low"] > 0 or r["high"] < 0 else "includes 0"
    return [dict(set=a + "_minus_" + b, seed=seed, quantity="exposed minus control", **r,
                 identical=int((use[0] & A["qo"].identical).sum()), families=len(families))]


# ---------- running and printing ----------
def job(task):
    names, options = task
    OPT.update(options)
    start, seeds = time.time(), [int(s) for s in OPT["seeds"].split(",")]
    if len(names) == 2:
        rows, head = sum((minus(*names, s) for s in seeds), []), names[0] + " minus " + names[1]
    else:
        d = load(names[0])
        rows = sum((run(d, s) for s in seeds), [])
        r, qo = rows[0], d["qo"]
        head = ("%s: set-up %s, answers %s\n%d models enter, %d left out; %d families, %.2f effective; %d identical "
                "questions = %.1f%% of the old version, %d in the rest\n%d divisions used of %d balanced ones"
                % (d["name"], d["setup"], d["answers"], len(d["fam"]), d["left_out"], len(np.unique(d["fam"])), d["eff"],
                   qo.identical.sum(), 100 * qo.identical.mean(), (~qo.identical).sum(), r["divisions"], r["balanced"]))
        moved = [x["estimate"] for x in rows if x["quantity"].startswith("T2")][0]
        if d["setup"] == "same" and abs(moved) >= 2:
            head += "\nNOTE identical questions moved by 2 points or more: the label 'same set-up' is in doubt"
    t = pd.DataFrame(rows)
    if OPT["out"] == "yes":
        t.round(6).to_csv(DATA / ("second_%s.csv" % t.set[0]), index=False)
    lines = [head + "\n%.0f seconds for %d seeds; numbers of seed %d, then the range over seeds of low and high"
             % (time.time() - start, len(seeds), seeds[0]),
             "%-52s%8s%7s%7s%7s%6s%8s%8s%9s%6s  verdict" % ("", "estimate", "se fam", "se que", "se", "df", "low", "high",
                                                            "eff gr", "left")]
    for q in t.quantity.drop_duplicates():
        x = t[t.quantity == q]
        r = x.iloc[0]
        test = q[0] == "T"
        lines.append("%-52s%8.2f%7.2f%7.2f%7.2f%6.2f%8.2f%8.2f%9s%6s  %s" % (
            q, r.estimate, r.se_families, r.se_questions, r.se, r.df, r.low, r.high,
            "%.1f" % r.effective_groups if test else "", "%.2f" % r.share_left if test else "",
            ", ".join("%s %d/%d" % (k, v, len(x)) for k, v in x.verdict[x.verdict != ""].value_counts().items())
            + (" (%s)" % r.get("applies") if r.get("applies") else "")
            + "  [%.2f..%.2f, %.2f..%.2f]" % (x.low.min(), x.low.max(), x.high.min(), x.high.max())))
    return "\n".join(lines) + "\n"


# ---------- made-up examples ----------
def example(kind, F=12, per=3, Q=400, seed=5):
    """Noise-free models (each has one share right for all questions), so that the answers are known."""
    rng = np.random.default_rng(seed)
    y = rng.normal(0.3, 0.7, F * per)[:, None] * np.ones(Q)
    down, half = (lambda z: 1 / (1 + np.exp(-z))), np.arange(Q) < Q // 2
    old, new = down(y), down(y - dict(nothing=0, all=0.5, identical=0.5 * half)[kind])
    qo = pd.DataFrame(dict(question=["o%d" % i for i in range(Q)], block_unit=[str(i) for i in range(Q)], wants_call=""))
    qn = pd.DataFrame(dict(question=["n%d" % i for i in range(Q)], same_as_old=qo.question,
                           label=np.where(half, "identical", "prompt"), block_unit=qo.block_unit, wants_call=""))
    fam = np.repeat(["f%02d" % i for i in range(F)], per)
    return prepare(kind, "same", "rerun", 0.0, old, new, qo, qn, fam, fam), 100 * (old - new)[:, 0].mean()


def selftest():
    def near(what, got, want, tol):
        print("%-74s%9.4f%9.4f  %s" % (what, got, want, "ok" if abs(got - want) <= tol else "WRONG"))
        return abs(got - want) <= tol
    print("%-74s%9s%9s" % ("", "got", "expected"))
    ok = [near("t(0.95) with %g degrees of freedom" % f, t95(f), w, 1e-3 * w)
          for f, w in ((0.8, 9.7866), (1, 6.3138), (4, 2.1318), (4.5, 2.0656), (10, 1.8125))]
    x = np.random.default_rng(1).normal(size=15)
    drop = np.concatenate([[x.mean()], (x.sum() - x) / 14])
    s = summary(drop, np.array([drop[1:], 3 * drop[1:]]), 14)
    ok += [near("jackknife of a mean = sd / sqrt(n)", s["se_families"], x.std(ddof=1) / 15 ** 0.5, 1e-9),
           near("two deals, one with 3 times the error: variance (1 + 9) / 2", s["se_questions"] ** 2,
                5 * s["se_families"] ** 2, 1e-9),
           near("effective groups of 10, 1, 1, 1 questions = 169 / 103", effective(list("a" * 10 + "bcd")), 169 / 103, 1e-9)]
    fam = np.array(list("aaaabbccde"))                       # old side a, d (5) leaves 1 old model without a
    left = remaining(np.array([[c in "ad" for c in fam], [c in "bcd" for c in fam]]), fam)
    ok += [near("divisions left without family " + f, left[f].mean(), w, 0) for f, w in (("a", 0), ("d", 0), ("e", 1))]
    for kind in ("nothing", "all", "identical"):
        d, shift = example(kind)
        rows = run(d, 1)
        r = {q["quantity"].strip(): q["estimate"] for q in rows}
        g = r.get
        about = shift if kind != "nothing" else 0
        ok += [near(kind + ": T2 = the shift put in", g("T2 change of identical, old - new"), about, 1e-6),
               near(kind + ": L3 on the rest is off by about the shift", g("rest: error L3"), about, 0.6),
               near(kind + ": L4 from new questions only is right", g("rest: error L4b, new questions only"), 0, 0.1),
               near(kind + ": T1 = the shift", g("T1 rest: L3 - min(L4)"), about, 0.6)]
        if kind != "identical":
            ok.append(near(kind + ": T3 = the shift", g("T3 whole: L3 - L4"), about, 0.6))
    d["qo"].loc[200:, "block_unit"] = d["qn"].loc[200:, "block_unit"] = [str(i % 4) for i in range(200)]
    r = run(d, 1)[0]
    ok += [near("rest from 4 equal edits: df = 4 - 1", r["df"], 3, 1e-9),
           near("rest from 4 equal edits: not eligible for T1", r["verdict"] == "not eligible", 1, 0)]
    fam = np.repeat(list("abcdefgh"), [6, 5, 4, 3, 1, 1, 1, 1])
    o = draw_order(fam, 500, np.random.default_rng(2)).argsort(1)[:, :10]
    n = np.array([[(fam[i] == f).sum() for f in "abcdefgh"] for i in o])
    ok.append(near("ten models from 8 families: every family once, none three times", n.min() + n.max(), 3, 0))
    print("all as expected" if all(ok) else "SOMETHING IS WRONG")


if __name__ == "__main__":
    options = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a)
    if set(options) - set(OPT):
        sys.exit("unknown option: " + ", ".join(set(options) - set(OPT)))
    names = [a for a in sys.argv[1:] if "=" not in a]
    if names == ["selftest"]:
        selftest()
    elif names:
        tasks = [(names[1:3], options)] if names[0] == "minus" else [([s], options) for s in names]
        with Pool(min(int(options.get("cores", OPT["cores"])), len(tasks))) as pool:
            for text in pool.imap(job, tasks, chunksize=1):
                print(text, flush=True)
    else:
        print(__doc__)
