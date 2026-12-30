"""Second program for the test on kinds of question, from the text of the rules alone.

    second_helm.py TABLE.csv OUT.csv [KINDS.csv]

How the 90% interval is derived
-------------------------------
Stack the kind means M(k,t) = m(k,t) + e(k,t). m is fixed. The noise e_k (one value per draw) comes from
the questions; its covariance over the draws, after taking off the mean over the draws, is S_k. It is
estimated from the questions' own changes inside kind k, texts as units; different kinds are independent.
P takes off the means of kind and draw (rank D = (n-1)(T-1)), r = P(m + e), MS = |r|^2 / D. For normal e:
    mean of MS     = theta + N,    theta = |Pm|^2 / D = K^2 (n-1)/(2n),    N = mean over kinds of tr(S_k)/(T-1)
    variance of MS = [ 2 tr((P S)^2) + 4 (Pm)' S (Pm) ] / D^2
    tr((P S)^2)    = (1-1/n)^2 sum_k tr(S_k^2) + (1/n^2) sum_{j != k} tr(S_j S_k)
    (Pm)' S (Pm)   = D theta w,    w = the noise S_k weighted by where the movement is.
K fixes theta but not w. w is taken from the observed pattern, w = sum_k r_k' S_k r_k / sum_k |r_k|^2, so a
noisy kind that carries the movement widens the interval; if all kinds are equally noisy, w = N whatever the
pattern. MS is then taken as a * chi-square(v) with a = var/(2 mean), v = 2 mean^2/var. The interval holds
every K for which neither P(MS >= observed) nor P(MS <= observed) is below 5%.
"""
import math
import sys

import numpy as np
import pandas as pd

LIMIT = 2.0            # points, section 4
DEALS = 200            # section 6, points 6 and 9
CLASSES = 10
SEED = 20261230
YES_NO = ["6", "9", "10", "17", "18"]                 # the five yes-or-no kinds of bAbI
NOT_SHOWN = ["5", "7", "8", "15", "16", "19"]         # right answer never among the five shown

MAKERS = {"AlephAlpha": "Aleph Alpha", "ai21": "AI21", "anthropic": "Anthropic", "cohere": "Cohere",
          "microsoft": "Microsoft", "openai": "OpenAI", "writer": "Writer"}
HOSTED = {"bloom": "BigScience", "gpt-j-6b": "EleutherAI", "gpt-neox-20b": "EleutherAI",
          "opt-175b": "Meta", "opt-66b": "Meta", "yalm": "Yandex"}


# ---------------------------------------------------------------- chi-square
def gamma_p(a, x):
    """Regularised lower incomplete gamma function."""
    if x <= 0:
        return 0.0
    front = math.exp(-x + a * math.log(x) - math.lgamma(a))
    if x < a + 1:
        term = total = 1.0 / a
        k = a
        while abs(term) > abs(total) * 1e-15:
            k += 1
            term *= x / k
            total += term
        return min(1.0, total * front)
    tiny = 1e-300
    b = x + 1 - a
    c = 1 / tiny
    d = 1 / b
    h = d
    for i in range(1, 100000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1 / d
        step = d * c
        h *= step
        if abs(step - 1) < 1e-15:
            break
    return max(0.0, 1 - front * h)


def chi2_cdf(x, df):
    return gamma_p(df / 2.0, x / 2.0)


def bisect(f, lo, hi, steps=80):
    """Root of a function that is positive at lo and negative at hi."""
    for _ in range(steps):
        mid = (lo + hi) / 2
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def chi2_quantile(p, df):
    hi = df + 10
    while chi2_cdf(hi, df) < p:
        hi *= 2
    return bisect(lambda x: p - chi2_cdf(x, df), 0.0, hi)


def check_chi2():
    table = [(.95, 1, 3.841), (.95, 3, 7.815), (.95, 10, 18.307), (.95, 38, 53.384), (.95, 100, 124.342),
             (.05, 1, 0.00393), (.05, 3, 0.352), (.05, 10, 3.940), (.05, 38, 24.884), (.05, 100, 77.929),
             (.99, 20, 37.566), (.50, 2, 1.386)]
    for p, df, value in table:
        if abs(chi2_quantile(p, df) - value) > 6e-4:
            raise SystemExit("chi-square is wrong at p=%s, df=%s" % (p, df))
    return len(table)


# ---------------------------------------------------------------- means and noise of the kinds
def summarise(Y, kind, story, n, cell=None, cell_weight=None):
    """M (kinds x draws) and S (kinds x draws x draws, noise of these means without the mean over draws).

    Y: questions x draws in points; kind: 0..n-1; story: integer code. cell: parts of a kind that get a fixed
    weight (yes and no); without it a kind is one cell. A cell's variance has its number of texts less one
    below the line."""
    T = Y.shape[1]
    if cell is None:
        cell, cell_weight = kind, np.ones(n)
    C = len(cell_weight)
    size = np.bincount(cell, minlength=C).astype(float)
    if (size == 0).any():
        raise SystemExit("an empty kind")
    mean = np.column_stack([np.bincount(cell, Y[:, t], C) for t in range(T)]) / size[:, None]
    weight = cell_weight[cell] / size[cell]
    M = np.column_stack([np.bincount(kind, weight * Y[:, t], n) for t in range(T)])

    base = int(story.max()) + 1
    texts = np.bincount(np.unique(cell.astype(np.int64) * base + story) // base, minlength=C).astype(float)
    if (texts < 2).any():
        print("note: a kind or a sort of answer with a single text; its noise cannot be measured and is taken as 0")
    E = Y - mean[cell]
    E = E - E.mean(axis=1, keepdims=True)
    E = E * (weight * np.sqrt(texts / np.maximum(texts - 1, 1))[cell])[:, None]
    unit, where = np.unique(kind.astype(np.int64) * base + story, return_inverse=True)
    z = np.column_stack([np.bincount(where, E[:, t], len(unit)) for t in range(T)])
    owner = unit // base
    S = np.empty((n, T, T))
    for a in range(T):
        for b in range(T):
            S[:, a, b] = np.bincount(owner, z[:, a] * z[:, b], n)
    return M, S


class Measure:
    """K and its interval from the means and the noise of the kinds."""

    def __init__(self, M, S, interval=True, spread="observed"):
        n, T = M.shape
        self.n, self.T, self.D = n, T, (n - 1) * (T - 1)
        self.M = M
        self.r = M - M.mean(1, keepdims=True) - M.mean(0, keepdims=True) + M.mean()
        self.squares = (self.r ** 2).sum(1)
        self.MS = self.squares.sum() / self.D
        self.N = np.trace(S, axis1=1, axis2=2).mean() / (T - 1)
        self.excess = self.MS - self.N
        self.factor = 2.0 * n / (n - 1)
        self.K = math.sqrt(max(0.0, self.factor * self.excess))
        same = np.einsum("kab,kba->k", S, S)
        total = S.sum(0)
        crossed = np.einsum("ab,ba->", total, total) - same.sum()
        self.V0 = 2 * ((1 - 1 / n) ** 2 * same.sum() + crossed / n ** 2) / self.D ** 2
        if spread == "observed" and self.squares.sum() > 0:
            self.w = np.einsum("ka,kab,kb->", self.r, S, self.r) / self.squares.sum()
        else:
            self.w = self.N
        self.low = self.high = float("nan")
        if interval:
            self.low, self.high = self.limits()

    def matched(self, K, w):
        theta = K * K / self.factor
        mean = theta + self.N
        var = self.V0 + 4 * theta * w / self.D
        return var / (2 * mean), 2 * mean * mean / var

    def below(self, x, K, w):
        """P(MS <= x) at a true K."""
        a, v = self.matched(K, w)
        return chi2_cdf(x / a, v)

    def limits(self, w=None):
        w = self.w if w is None else w
        if self.N <= 0:
            return self.K, self.K
        top = 2 * math.sqrt(self.factor * (self.MS + self.N)) + 1
        while self.below(self.MS, top, w) > .05:
            top *= 2
        # P(MS >= observed) grows with K: the lower end is where it reaches 5%
        low = 0.0 if 1 - self.below(self.MS, 0.0, w) >= .05 else \
            bisect(lambda K: .05 - (1 - self.below(self.MS, K, w)), 0.0, top, 60)
        # P(MS <= observed) falls with K: the upper end is where it reaches 5%
        high = 0.0 if self.below(self.MS, 0.0, w) <= .05 else \
            bisect(lambda K: self.below(self.MS, K, w) - .05, 0.0, top, 60)
        return low, high

    def chances(self):
        """Chance that the interval alone passes at a true K of 4 and fails at a true K of 0. From the noise
        only: movement is spread evenly (w = N), so nothing here depends on how the kinds moved."""
        a, v = self.matched(LIMIT, self.N)
        needed = a * chi2_quantile(.95, v)
        allowed = a * chi2_quantile(.05, v)
        return 1 - self.below(needed, 4.0, self.N), self.below(allowed, 0.0, self.N)


def without_largest(M, S):
    top = int(np.argmax(Measure(M, S, interval=False).squares))
    keep = np.arange(len(M)) != top
    return top, keep


# ---------------------------------------------------------------- reading
def maker(model):
    host, _, name = model.partition("_")
    if host == "together":
        if name not in HOSTED:
            raise SystemExit("maker of %s unknown" % model)
        return HOSTED[name]
    if host not in MAKERS:
        raise SystemExit("maker of %s unknown" % model)
    return MAKERS[host]


def read_table(path):
    d = pd.read_csv(path, dtype={"model": str, "question": str, "kind": str, "story": str, "answer": str},
                    keep_default_na=False)
    for column in ("right", "starts_right"):
        d[column] = pd.to_numeric(d[column])
        if not d[column].isin([0, 1]).all():
            raise SystemExit("%s is not 0 or 1 everywhere" % column)
    q = d.drop_duplicates("question")[["question", "kind", "story", "answer"]].reset_index(drop=True)
    if len(d[["question", "kind", "story", "answer"]].drop_duplicates()) != len(q):
        raise SystemExit("a question with two kinds, stories or answers")
    models, draws = sorted(d.model.unique()), sorted(d.draw.unique())
    shape = (len(q), len(models), len(draws))
    if len(d) != np.prod(shape) or d.duplicated(["question", "model", "draw"]).any():
        raise SystemExit("replies are missing or double")
    i = pd.Index(q.question).get_indexer(d.question)
    j = pd.Index(models).get_indexer(d.model)
    t = pd.Index(draws).get_indexer(d.draw)
    verdicts = {}
    for column in ("right", "starts_right"):
        a = np.empty(shape)
        a[i, j, t] = d[column].to_numpy()
        verdicts[column] = a
    return q, models, draws, verdicts


def level_classes(Y):
    """Ten classes by the share right over all draws; questions with the same share stay in one class."""
    rank = pd.Series(np.round(Y.mean(1), 9)).rank(method="average").to_numpy()
    return np.minimum(CLASSES - 1, np.floor(CLASSES * (rank - .5) / len(rank))).astype(int)


def deals(Y, kind, story, n, classes, rng):
    """K from the average of MS - N over the deals; beside it the average of the K of the single deals."""
    excess, single = [], []
    groups = [np.flatnonzero(classes == c) for c in np.unique(classes)]
    for _ in range(DEALS):
        new = kind.copy()
        for g in groups:
            new[g] = kind[rng.permutation(g)]
        m = Measure(*summarise(Y, new, story, n), interval=False)
        excess.append(m.excess)
        single.append(m.K)
    return math.sqrt(max(0.0, m.factor * np.mean(excess))), float(np.mean(single))


def judge(whole, rest, noisy):
    if noisy:
        return "NO VERDICT, too noisy"
    if whole.low > LIMIT and rest.low > LIMIT:
        return "PASSED"
    if whole.high < LIMIT:
        return "FAILED"
    if whole.low > LIMIT:
        return "UNDECIDED (only the kind that moves most stands against a pass)"
    return "UNDECIDED"


# ---------------------------------------------------------------- main
def main(table, out, kinds_file=None):
    checked = check_chi2()
    q, models, draws, verdicts = read_table(table)
    names = list(q.kind.unique())
    names.sort(key=lambda k: (0, int(k), k) if k.isdigit() else (1, 0, k))
    n, T = len(names), len(draws)
    kind = pd.Index(names).get_indexer(q.kind)
    story = pd.factorize(q.story)[0].astype(np.int64)
    share = lambda column, who=slice(None): 100 * verdicts[column][:, who, :].mean(1)
    Y = share("right")
    M, S = summarise(Y, kind, story, n)
    rows, other = [], []

    def add(what, count, K, low=float("nan"), high=float("nan")):
        rows.append((what, count, K, low, high))

    def add_measure(what, m):
        add(what, m.n, m.K, m.low, m.high)
        other.append((what,) + m.limits(m.N))
        return m

    def subset(keep):
        return Measure(M[keep], S[keep])

    whole = add_measure("all kinds", Measure(M, S))
    top, keep = without_largest(M, S)
    rest = add_measure("without the kind that moves most", subset(keep))

    info = own = None
    if kinds_file:
        info = pd.read_csv(kinds_file, dtype={"kind": str}).set_index("kind")
        if set(info.index) != set(names):
            raise SystemExit("the kinds of the two files differ")
        info = info.loc[names]
        if (info["questions"].to_numpy() != np.bincount(kind, minlength=n)).any():
            print("note: numbers of questions differ from the file of kinds")
        own = info[["examples_draw%s" % t for t in draws]].to_numpy() > 0
        never = ~own.any(1)
        inner = add_measure("kinds that never have an example of their own", subset(never))
        inner_top, inner_keep = without_largest(M[never], S[never])
        inner_rest = add_measure("of these, without the kind that moves most",
                                 Measure(M[never][inner_keep], S[never][inner_keep]))
        add_measure("kinds that have one", subset(~never))
    if set(NOT_SHOWN) <= set(names):
        add_measure("kinds whose right answer the examples never show", subset(np.isin(names, NOT_SHOWN)))

    pairs = [(a, b) for a in range(T) for b in range(a + 1, T)]
    square = np.mean([(M[:, b] - M[:, a]) ** 2 for a, b in pairs])
    add("no shift at all", n, math.sqrt(max(0.0, square - 2 * whole.N)))
    for a, b in pairs:
        add("average shift, draws %s and %s" % (draws[a], draws[b]), n, (M[:, b] - M[:, a]).mean())
    if own is not None:
        some = own.any(1) & ~own.all(1)
        level = M - M.mean(0)
        gains = [level[k, own[k]].mean() - level[k, ~own[k]].mean() for k in np.flatnonzero(some)]
        add("gain of a kind from an example of its own", int(some.sum()), float(np.mean(gains)))
    for a, b in pairs:
        add_measure("draws %s and %s" % (draws[a], draws[b]),
                    Measure(*summarise(Y[:, [a, b]], kind, story, n)))

    if set(YES_NO) <= set(names):
        answer = q.answer.str.strip().str.lower()
        part = np.where(q.kind.isin(YES_NO), np.where(answer == "yes", 1, np.where(answer == "no", 2, 0)), 0)
        code, cell = np.unique(kind * 3 + part, return_inverse=True)
        size = np.bincount(cell).astype(float)
        weight = size / np.bincount(kind, minlength=n)[code // 3]
        for k in range(n):       # yes and no share their common weight equally; any other answer keeps its own
            two = np.flatnonzero((code // 3 == k) & (code % 3 > 0))
            weight[two] = weight[two].mean() if len(two) else weight[two]
        add_measure("yes and no count the same", Measure(*summarise(Y, kind, story, n, cell, weight)))
    add_measure("start of the reply counts", Measure(*summarise(share("starts_right"), kind, story, n)))

    made = np.array([maker(m) for m in models])
    for name in sorted(set(made), key=str.lower):
        add_measure("without %s" % name,
                    Measure(*summarise(share("right", np.flatnonzero(made != name)), kind, story, n)))

    rng = np.random.default_rng(SEED)
    like, like_single = deals(Y, kind, story, n, level_classes(Y), rng)
    free, free_single = deals(Y, kind, story, n, np.zeros(len(Y), int), rng)
    add("kinds dealt anew among questions of like level", n, like)
    add("kinds dealt anew freely", n, free)

    result = pd.DataFrame(rows, columns=["what", "kinds", "K", "low", "high"])
    result.to_csv(out, index=False, float_format="%.6f")

    # ------------------------------------------------------------ printed
    pd.set_option("display.width", 200)
    print("%d models, %d questions, %d texts, %d kinds, %d draws; chi-square agrees with %d table values"
          % (len(models), len(q), q.story.nunique(), n, T, checked))
    print("makers: " + ", ".join("%s %d" % (m, (made == m).sum()) for m in sorted(set(made), key=str.lower)))
    print(result.to_string(index=False, na_rep="", float_format=lambda x: "%.3f" % x))
    print("\nOther reading of the variance (movement spread evenly over the kinds, w = N): limits")
    for what, low, high in other:
        print("  %-52s %.3f %.3f" % (what, low, high))
    print("Other reading of the deals (average of the K of the deals): like level %.3f, freely %.3f"
          % (like_single, free_single))
    print("\nMS %.4f, N %.4f, noise where the movement is (w) %.4f; s of an average kind %.1f points"
          % (whole.MS, whole.N, whole.w, math.sqrt(2 * whole.N / np.mean(1 / np.bincount(kind)))))
    miss = {(k, a, b): n / (n - 1) * ((M[k, b] - M[k, a]) - (M[:, b] - M[:, a]).mean())
            for k in range(n) for a, b in pairs}
    title = (lambda k: names[k]) if info is None else (lambda k: "%s (%s)" % (names[k], info["name"].iloc[k]))
    print("\nkind: level in each draw; miss by pair of draws; share of the squares")
    for k in range(n):
        print("  %-32s %s | %s | %4.1f%%" % (
            title(k), " ".join("%5.1f" % x for x in M[k]),
            " ".join("%6.2f" % miss[k, a, b] for a, b in pairs), 100 * whole.squares[k] / whole.squares.sum()))

    print("")
    pass4, fail0 = whole.chances()
    first = judge(whole, rest, min(pass4, fail0) < .5)
    print("FIRST PART: %s. K %.2f (%.2f to %.2f); without %s %.2f (%.2f to %.2f)"
          % (first, whole.K, whole.low, whole.high, title(top), rest.K, rest.low, rest.high))
    print("  chance to pass at a true K of 4: %.3f; to fail at a true K of 0: %.3f" % (pass4, fail0))
    if own is None:
        print("SECOND PART: cannot be judged, no examples by kind")
    else:
        pass4, fail0 = inner.chances()
        second = judge(inner, inner_rest, min(pass4, fail0) < .5)
        label = second if first == "PASSED" else "NOT JUDGED, the first part did not pass (its numbers would say: %s)" % second
        at = np.flatnonzero(never)[inner_top]
        print("SECOND PART: %s. K %.2f (%.2f to %.2f); without %s %.2f (%.2f to %.2f)"
              % (label, inner.K, inner.low, inner.high, title(at), inner_rest.K, inner_rest.low, inner_rest.high))
        print("  chance to pass at a true K of 4: %.3f; to fail at a true K of 0: %.3f" % (pass4, fail0))
    print("Kind that moves most: %s, %.1f%% of the squares" % (title(top), 100 * whole.squares[top] / whole.squares.sum()))
    k, a, b = max(miss, key=lambda x: abs(miss[x]))
    print("Largest single miss: %s, draws %s and %s, %.2f points" % (title(k), draws[a], draws[b], miss[k, a, b]))


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
