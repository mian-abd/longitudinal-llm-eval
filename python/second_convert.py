"""Second program for notes/rules_convert.md: a converted score with an interval, or a refusal, checked backward in time.

Written from the rules page alone. Reads data/derived/second/convert/{x,y,info}_LINK.csv(.gz).
Writes second_links.csv and second_models.csv in the same folder and prints the random deals and the row of section 5.
Run from the repository root:  .venv/bin/python python/second_convert.py
"""
import math
import os

import numpy as np
import pandas as pd

DIR = "data/derived/second/convert"
LINKS = ["mmbench", "hellaswag", "open134", "chat142"]
DECIDING = ["mmbench", "hellaswag"]
NEAR_GUESS = {"mmbench": 25.0, "hellaswag": 30.0, "open134": 30.0, "chat142": 30.0}  # percent, from the rules
SEED = 20261230
EPS = 1e-9


def expit(z):
    return 1.0 / (1.0 + np.exp(-z))


def t_quantile(p, df):
    """Quantile of Student's t (p > 0.5), by Simpson integration and bisection."""
    const = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)

    def cdf(t):
        u = np.linspace(0.0, t, 2001)
        f = const * (1 + u * u / df) ** (-(df + 1) / 2)
        return 0.5 + (u[1] / 3) * (f[0] + f[-1] + 4 * f[1:-1:2].sum() + 2 * f[2:-1:2].sum())

    lo, hi = 0.0, 100.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if cdf(mid) < p else (lo, mid)
    return (lo + hi) / 2


T95 = {}


def t95(df):
    if df not in T95:
        T95[df] = t_quantile(0.95, df)
    return T95[df]


class Link:
    """Scores, developers, dates and the old-answer correlations of one link."""

    def __init__(self, name):
        self.name = name
        info = pd.read_csv("%s/info_%s.csv" % (DIR, name)).sort_values("model").reset_index(drop=True)
        self.models = info.model.tolist()
        self.developer = info.developer.astype(str).to_numpy()
        self.dates = {k: info[k + "_date"].fillna("").astype(str).str[:7].to_numpy() for k in ("base", "page")}
        self.broken = info.broken.astype(str).str.upper().eq("TRUE").to_numpy()
        side = {}
        for s in "xy":
            t = pd.read_csv("%s/%s_%s.csv.gz" % (DIR, s, name))
            m = t.pivot(index="model", columns="question", values="correct").loc[self.models]
            assert not m.isna().any().any()
            side[s] = m.to_numpy(dtype=np.float64)
        self.answers = side["x"]
        self.n_old, self.n_new = side["x"].shape[1], side["y"].shape[1]
        k_old, k_new = side["x"].sum(1), side["y"].sum(1)
        self.old = 100.0 * k_old / self.n_old
        self.new = 100.0 * k_new / self.n_new
        self.x = np.log((k_old + 0.5) / (self.n_old - k_old + 0.5))
        self.y = np.log((k_new + 0.5) / (self.n_new - k_new + 0.5))

    def odd_flags(self, dated):
        """Correlation of each model's old answers with the right answers of all other dated models."""
        a = self.answers
        total = a[dated].sum(0)
        flags = np.ones(len(a), dtype=bool)
        for i in np.flatnonzero(dated):
            u = a[i] - a[i].mean()
            v = total - a[i]
            v = v - v.mean()
            den = math.sqrt(np.sum(u * u) * np.sum(v * v))
            r = np.sum(u * v) / den if den > 0 else float("nan")
            flags[i] = not (r >= 0.05)  # a constant answer pattern counts as odd
        return flags


def fit_without(x, y, group, n_groups, degree):
    """Polynomial on logits, each developer with weight 1. Returns coefficients of all, and without each developer."""
    n = np.bincount(group, minlength=n_groups).astype(float)
    centre = x.mean()
    z = x - centre
    powers = np.stack([z ** k for k in range(2 * degree + 1)] + [y * z ** k for k in range(degree + 1)])
    sums = np.stack([np.bincount(group, weights=row, minlength=n_groups) / n for row in powers], axis=1)
    total = sums.sum(0)
    rows = np.vstack([total[None, :], total[None, :] - sums])
    k = degree + 1
    A = np.empty((len(rows), k, k))
    for i in range(k):
        for j in range(k):
            A[:, i, j] = rows[:, i + j]
    b = rows[:, 2 * degree + 1:]
    coef = np.linalg.solve(A, b[:, :, None])[:, :, 0]
    return centre, coef[0], coef[1:]


class Interval:
    """Everything that depends only on the set C of later models."""

    def __init__(self, link, C, degree):
        names, group = np.unique(link.developer[C], return_inverse=True)
        self.G = len(names)
        x, y = link.x[C], link.y[C]
        self.old_min, self.old_max = (link.old[C].min(), link.old[C].max()) if len(C) else (np.inf, -np.inf)
        self.half = np.inf
        self.half_nb = np.inf
        self.coef = None
        if self.G < 2:
            return
        self.centre, self.coef, loo = fit_without(x, y, group, self.G, degree)
        z = x - self.centre
        c = loo[group]
        fitted = c[:, -1]
        for k in range(degree - 1, -1, -1):
            fitted = fitted * z + c[:, k]
        err = np.abs(link.new[C] - 100.0 * expit(fitted))
        n = np.bincount(group, minlength=self.G)
        if self.G >= 9:
            w = 1.0 / ((self.G + 1) * n[group])
            order = np.argsort(err, kind="stable")
            pos = np.searchsorted(np.cumsum(w[order]), 0.90 - EPS)
            self.half = err[order][min(pos, len(err) - 1)]
            mse = np.bincount(group, weights=err ** 2, minlength=self.G) / n
            self.half_nb = t95(self.G - 1) * math.sqrt(mse.mean())

    def predict(self, x):
        """Middle (share) and slope on logits at old logit x."""
        z = x - self.centre
        value = sum(c * z ** k for k, c in enumerate(self.coef))
        slope = sum(k * c * z ** (k - 1) for k, c in enumerate(self.coef) if k)
        return float(expit(value)), float(slope)


def evaluate(link, later, old, odd, degree=1, drop_broken=False):
    """One record per old model. later and old are index arrays."""
    cache = {}
    later_devs = set(link.developer[later])
    out = []
    for i in old:
        if drop_broken and link.broken[i]:
            continue
        d = link.developer[i]
        key = d if d in later_devs else None
        if key not in cache:
            cache[key] = Interval(link, later[link.developer[later] != d], degree)
        iv = cache[key]
        reason = ""
        if iv.G < 9:
            reason = "too few developers"
        elif link.old[i] < iv.old_min - EPS or link.old[i] > iv.old_max + EPS:
            reason = "outside the range"
        elif link.old[i] < NEAR_GUESS[link.name] - EPS:
            reason = "near guessing"
        elif odd[i]:
            reason = "odd answers"
        r = {"i": i, "model": link.models[i], "developer": d, "reason": reason, "middle": np.nan, "half": np.nan,
             "inside": np.nan, "nb": np.nan, "bin": np.nan, "error": np.nan, "low": np.nan, "high": np.nan}
        if np.isfinite(iv.half):
            q, b = iv.predict(link.x[i])
            mid = 100.0 * q
            low, high = max(mid - iv.half, 0.0), min(mid + iv.half, 100.0)
            new = link.new[i]
            p = min(max(link.old[i] / 100.0, 0.5 / link.n_old), 1 - 0.5 / link.n_old)
            s = b * q * (1 - q) / (p * (1 - p))
            half_bin = 1.645 * math.sqrt(q * (1 - q) / link.n_new + s * s * p * (1 - p) / link.n_old)
            inside = float(low - EPS <= new <= high + EPS)
            if link.broken[i] and not reason:
                if inside:
                    print("note: broken model %s would fall inside; counted as a miss" % link.models[i])
                inside = 0.0
            r.update(middle=mid, half=iv.half, low=low, high=high, inside=inside, error=new - mid,
                     nb=float(abs(new - mid) <= iv.half_nb + EPS), bin=float(abs(new / 100.0 - q) <= half_bin + EPS))
        out.append(r)
    return pd.DataFrame(out)


def by_developer(t, column):
    return t.groupby("developer")[column].mean()


def summarise(link, later, old, res, ranges=True):
    ok = res[res.reason == ""]
    no = res[res.reason != ""]
    share = by_developer(ok, "inside")
    halves = ok.groupby("developer").half.first()
    s = {"later_models": len(later), "later_developers": len(set(link.developer[later])),
         "old_models": len(res), "old_developers": res.developer.nunique(),
         "judged_models": len(ok), "judged_developers": len(share),
         "refused": 100 * res.assign(r=(res.reason != "").astype(float)).groupby("developer").r.mean().mean(),
         "refused_by_model": 100 * len(no) / len(res),
         "half": halves.median() if len(halves) else np.nan,
         "inside": 100 * share.mean() if len(share) else np.nan,
         "inside_by_model": 100 * ok.inside.mean() if len(ok) else np.nan}
    s["wide"] = bool(s["half"] > 5)
    finite = no.dropna(subset=["inside"])
    s["inside_refused"] = 100 * by_developer(finite, "inside").mean() if len(finite) else np.nan
    for name, col in (("neighbours", "nb"), ("binomial", "bin")):
        s[name] = 100 * by_developer(ok, col).mean() if len(ok) else np.nan
    s["mean_error"] = by_developer(ok, "error").mean() if len(ok) else np.nan
    s["low"] = s["high"] = np.nan
    if ranges and len(share):
        rng = np.random.default_rng(SEED)
        v = share.to_numpy()
        draws = v[rng.integers(0, len(v), size=(10000, len(v)))].mean(1)
        s["low"], s["high"] = 100 * np.percentile(draws, [5, 95])
    return s


def split_at(link, dates, cut):
    dated = np.flatnonzero(dates != "")
    return dated[dates[dated] >= cut], dated[dates[dated] < cut]


def find_cuts(link, dates):
    """Main cut and the possible cuts just before and after it."""
    months = sorted(set(dates) - {""})
    best, size = None, 0
    for c in months:
        later, old = split_at(link, dates, c)
        n_later, n_old = len(set(link.developer[later])), len(set(link.developer[old]))
        if n_later >= 10 and min(n_later, n_old) > size:
            best, size = c, min(n_later, n_old)
    if best is None:
        return {}
    k = months.index(best)
    cuts = {"main": best}
    if k > 0:
        cuts["before"] = months[k - 1]
    if k + 1 < len(months):
        cuts["after"] = months[k + 1]
    return cuts


def random_deals(link, later, old, odd, n_deals=500):
    """Deals of developers to later only, old only and both, with the real numbers of developers."""
    members = {}
    for i in np.sort(np.concatenate([later, old])):
        members.setdefault(link.developer[i], []).append(i)
    is_later = set(later.tolist())
    shares = {d: np.mean([i in is_later for i in m]) for d, m in members.items()}
    both_shares = np.array([s for s in shares.values() if 0 < s < 1])
    n_both = len(both_shares)
    n_later = sum(s == 1 for s in shares.values())
    devs = sorted(members)
    big = [d for d in devs if len(members[d]) >= 2]
    rng = np.random.default_rng(SEED)
    out = []
    for _ in range(n_deals):
        both = [big[j] for j in rng.choice(len(big), n_both, replace=False)]
        taken = set(both)
        rest = [d for d in devs if d not in taken]
        rest = [rest[j] for j in rng.permutation(len(rest))]
        new_later, new_old = [], []
        for d in rest[:n_later]:
            new_later += members[d]
        for d in rest[n_later:]:
            new_old += members[d]
        for d in both:
            m = rng.permutation(members[d])
            k = int(round(float(rng.choice(both_shares)) * len(m)))
            k = min(max(k, 1), len(m) - 1)
            new_later += m[:k].tolist()
            new_old += m[k:].tolist()
        res = evaluate(link, np.array(sorted(new_later)), np.array(sorted(new_old)), odd)
        ok = res[res.reason == ""]
        out.append(100 * by_developer(ok, "inside").mean() if len(ok) else np.nan)
    return np.array(out)


def main():
    rows, models, deals, decided = [], [], {}, {}
    for name in LINKS:
        link = Link(name)
        for date in ("base", "page"):
            if name == "mmbench" and date == "page":
                continue
            dates = link.dates[date]
            cuts = find_cuts(link, dates)
            if not cuts:
                print(name, date, "no split: no month leaves 10 later developers")
                continue
            odd = link.odd_flags(dates != "")
            for which, cut in cuts.items():
                later, old = split_at(link, dates, cut)
                both = len(set(link.developer[later]) & set(link.developer[old]))
                print("%s %s %s cut %s: developers on both sides %d, without a date %d"
                      % (name, date, which, cut, both, int((dates == "").sum())))
                variants = [("straight", 1, False)]
                if link.broken[old].any():
                    variants.append(("straight without the broken runs", 1, True))
                if which == "main":
                    variants.append(("parabola", 2, False))
                for variant, degree, drop in variants:
                    res = evaluate(link, later, old, odd, degree, drop)
                    s = summarise(link, later, old, res)
                    s.update(link=name, date=date, which=which, cut=cut, variant=variant)
                    rows.append(s)
                    if which == "main" and variant == "straight":
                        models.append(res.assign(link=name, date=date))
                        print("   refusals:", res.reason[res.reason != ""].value_counts().to_dict())
                        if name in DECIDING and date == "base":
                            shares = random_deals(link, later, old, odd)
                            got = shares[~np.isnan(shares)]
                            deals[name] = (100 * np.mean(got <= s["inside"] + 1e-7), got.mean(), len(got))
                            decided[name] = s

    columns = ["link", "date", "which", "cut", "later_models", "later_developers", "old_models", "old_developers",
               "judged_models", "judged_developers", "refused", "refused_by_model", "half", "wide", "inside", "low", "high",
               "inside_by_model", "inside_refused", "neighbours", "binomial", "mean_error", "variant"]
    table = pd.DataFrame(rows)[columns]
    table.to_csv(os.path.join(DIR, "second_links.csv"), index=False)
    pd.concat(models)[["link", "date", "model", "developer", "middle", "half", "reason", "inside"]].to_csv(
        os.path.join(DIR, "second_models.csv"), index=False)
    pd.set_option("display.width", 300)
    print(table.to_string(index=False, float_format=lambda v: "%.3f" % v))
    for name, (at_or_below, mean, n) in deals.items():
        print("deals %s: %.1f%% at or below the real share, average share inside %.2f (%d deals)" % (name, at_or_below, mean, n))

    tests = [("1a", lambda s: s["refused_by_model"] > 50), ("1b", lambda s: s["wide"]),
             ("2", lambda s: s["judged_developers"] < 16), ("3", lambda s: s["inside"] < 80)]
    for row, test in tests:
        hit = [n for n in DECIDING if test(decided[n])]
        if hit:
            print("outcome row %s, met by %s" % (row, ", ".join(hit)))
            break
    else:
        print("outcome row 4")


if __name__ == "__main__":
    main()
