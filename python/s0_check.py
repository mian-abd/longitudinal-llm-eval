#!/usr/bin/env python
"""Independent second implementation of S0 "predict, then correct" (notes/s0_method.md).
Uses only numpy and pandas.  Modes:
  compare            fit from data/store for each case in data/derived/s0_exchange/
  coverage SET N     own random draws, coverage table
  selfcheck          internal checks
"""
import sys, os, math, glob
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORE = os.path.join(ROOT, "data", "store")
EXCH = os.environ.get("S0_EXCHANGE", os.path.join(ROOT, "data", "derived", "s0_exchange"))
RES = os.path.join(ROOT, "results")

TAUS = np.array([0.01, .05, .1, .15, .2, .25, .3, .37, .45, .55, .67, .82, 1, 1.25, 1.6, 2.1])


# ----------------------------------------------------------------- numerics
def logistic(x):
    return 0.5 * (1.0 + np.tanh(0.5 * np.asarray(x, dtype=float)))


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 2000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d; d = d if abs(d) > tiny else tiny
        c = 1.0 + aa / c; c = c if abs(c) > tiny else tiny
        d = 1.0 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d; d = d if abs(d) > tiny else tiny
        c = 1.0 + aa / c; c = c if abs(c) > tiny else tiny
        d = 1.0 / d; de = d * c; h *= de
        if abs(de - 1.0) < 1e-15:
            break
    return h


def betainc(a, b, x):
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def t_cdf(t, nu):
    x = nu / (nu + t * t)
    tail = 0.5 * betainc(nu / 2.0, 0.5, x)  # P(T > |t|)
    return 1.0 - tail if t > 0 else tail


def t_quantile(p, nu):
    lo, hi = 0.0, 1e3
    if p < 0.5: return -t_quantile(1 - p, nu)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_cdf(mid, nu) < p: lo = mid
        else: hi = mid
    return 0.5 * (lo + hi)


_tq_cache = {}
def tq975(nu):
    if nu not in _tq_cache: _tq_cache[nu] = t_quantile(0.975, nu)
    return _tq_cache[nu]


# ----------------------------------------------------------------- Rasch (section 1)
def _solve_diff(theta, mask, target):
    """For each item, d with sum_g mask*logistic(theta_g - d) = target (bisection then Newton polish)."""
    nI = len(target)
    lo = np.full(nI, -60.0); hi = np.full(nI, 60.0)
    for _ in range(70):
        mid = 0.5 * (lo + hi)
        f = (mask * logistic(theta[:, None] - mid[None, :])).sum(0) - target
        up = f > 0  # expected too large -> raise d
        lo = np.where(up, mid, lo); hi = np.where(up, hi, mid)
    d = 0.5 * (lo + hi)
    for _ in range(3):
        p = logistic(theta[:, None] - d[None, :])
        f = (mask * p).sum(0) - target
        fp = -(mask * p * (1 - p)).sum(0)
        d = d - f / np.where(np.abs(fp) > 1e-14, fp, -1e-14)
    return d


def rasch_fit(Y):
    """Y: models x items, NaN = missing.  JML, mean ability 0 over the models.  Returns theta, d, info."""
    Y = np.asarray(Y, dtype=float)
    M, Q = Y.shape
    mask = ~np.isnan(Y)
    Y0 = np.where(mask, Y, 0.0)
    n_i = mask.sum(0); s_i = Y0.sum(0)
    ext = (s_i <= 1e-9) | (s_i >= n_i - 1e-9) | (n_i == 0)
    keep = ~ext
    mk = mask[:, keep]
    Nk = mk.sum(1).astype(float)
    r = Y0[:, keep].sum(1)
    r = np.minimum(np.maximum(r, 0.5), Nk - 0.5)
    s = s_i[keep]
    complete = bool(mk.all())
    if complete:
        rr = np.round(r, 10); pa, pinv, pn = np.unique(rr, return_inverse=True, return_counts=True)
        ss = np.round(s, 10); ib, iinv, im = np.unique(ss, return_inverse=True, return_counts=True)
        r_a = pa.astype(float); n_a = pn.astype(float); s_b = ib.astype(float); m_b = im.astype(float)
        Wp = np.broadcast_to(m_b[None, :], (len(r_a), len(s_b)))
        Wi = np.broadcast_to(n_a[:, None], (len(r_a), len(s_b)))
        # persons all have N = number of kept items
    else:
        r_a = r; n_a = np.ones(M); s_b = s; m_b = np.ones(len(s))
        Wp = mk.astype(float); Wi = Wp
        pinv = np.arange(M); iinv = np.arange(len(s))
    A, B = len(r_a), len(s_b)
    if B == 0:
        raise ValueError("no non-extreme items")
    Np_a = Wp.sum(1)
    th = np.log(r_a / (Np_a - r_a)); d = np.log((Wi.sum(0) - s_b) / s_b)
    # centre
    th = 0.4 * th; d = 0.4 * d
    sh = (n_a * th).sum() / n_a.sum(); th = th - sh; d = d - sh
    converged = False
    for it in range(500):
        pm = logistic(th[:, None] - d[None, :]); pq = pm * (1 - pm)
        Fth = (Wp * pm).sum(1) - r_a
        Fd = (Wi * pm).sum(0) - s_b
        if max(np.abs(Fth).max(), np.abs(Fd).max()) < 1e-8:
            converged = True
            break
        Jtt = (Wp * pq).sum(1)
        Jdd = -np.maximum((Wi * pq).sum(0), 1e-12)
        Jtd = -(Wp * pq)
        Jdt = (Wi * pq).T            # B x A
        with np.errstate(all='ignore'):  # macOS Accelerate matmul raises spurious FP flags
            S = np.diag(Jtt) - (Jtd / Jdd[None, :]) @ Jdt
            rhs = -Fth + (Jtd / Jdd[None, :]) @ Fd
        dth = np.linalg.lstsq(S, rhs, rcond=1e-12)[0]
        with np.errstate(all='ignore'):
            dd = -(Fd + Jdt @ dth) / Jdd
        mx = max(np.abs(dth).max(), np.abs(dd).max())
        if mx > 1.0:
            dth *= 1.0 / mx; dd *= 1.0 / mx
        th = th + dth; d = d + dd
        sh = (n_a * th).sum() / n_a.sum(); th = th - sh; d = d - sh
    if not converged:
        raise RuntimeError('Rasch fit did not converge')
    theta = th[pinv]
    dfull = np.zeros(Q)
    dfull[keep] = d[iinv]
    if ext.any():
        target = s_i[ext] * (n_i[ext] - 1) / n_i[ext] + 0.5
        # unique targets (complete case) to save time
        if complete:
            ut, inv = np.unique(np.round(target, 9), return_inverse=True)
            dd_ = _solve_diff(theta, np.ones((M, len(ut))), ut)
            dfull[ext] = dd_[inv]
        else:
            dfull[ext] = _solve_diff(theta, mask[:, ext].astype(float), target)
    info = dict(keep=keep, r=r, s=s, mk=mk)
    return theta, dfull, info


# ----------------------------------------------------------------- subject abilities (section 2)
def subject_abilities(Ynew, theta, d, subj_new, subj_target):
    """Returns Theta (G x Ksub_all index by subject code) dict etc.
    subj_new: subject code per new question; subj_target: subject code per target question."""
    G = len(theta)
    mask = ~np.isnan(Ynew)
    Y0 = np.where(mask, Ynew, 0.0)
    J = len(subj_target)
    codes = np.unique(subj_target)
    # noise term 1
    p0 = logistic(theta[:, None] - d[None, :])
    noise1 = 1.0 / (mask * p0 * (1 - p0)).sum(1)
    n_new_subj = len(np.unique(subj_new))
    thk = {}; vk = {}; Ik = {}; wk = {}
    for k in codes:
        cols = np.where(subj_new == k)[0]
        if len(cols) < 5:
            thk[k] = theta.copy(); continue
        Yc = Y0[:, cols]; Mc = mask[:, cols].astype(float); dc = d[cols]
        delta = np.zeros(G); v = 0.0
        for _ in range(6):
            p = logistic((theta + delta)[:, None] - dc[None, :])
            I = (Mc * p * (1 - p)).sum(1)
            S = (Mc * (Yc - p)).sum(1)
            z = delta + np.clip(S / I, -1.0, 1.0)
            zb = z.mean()
            v = max(0.0, float(np.mean((z - zb) ** 2 * G / (G - 1) - 1.0 / I)))
            delta = z * v / (v + 1.0 / I)
        thk[k] = theta + delta; vk[k] = v; Ik[k] = I
        wk[k] = float((subj_target == k).sum()) / J
    K = len(vk)
    if n_new_subj == 1 or K <= 1:
        spread = 0.0
    else:
        spread = math.sqrt(np.mean(list(vk.values())) * K / (K - 1))
    noise2 = np.zeros(G)
    for k in vk:
        noise2 += wk[k] ** 2 * vk[k] / (vk[k] * Ik[k] + 1.0)
    noise = np.maximum(noise1, noise2)
    # Theta over targets
    Th = np.empty((G, J))
    for k in codes:
        Th[:, subj_target == k] = thk[k][:, None]
    return Th, spread, noise


# ----------------------------------------------------------------- sets
class SetData:
    pass


def load_set(name):
    S = SetData(); S.name = name
    S.models = pd.read_csv(f"{STORE}/{name}_models.csv")
    qo = pd.read_csv(f"{STORE}/{name}_questions_old.csv")
    qn = pd.read_csv(f"{STORE}/{name}_questions_new.csv")
    a = pd.read_csv(f"{STORE}/{name}_answers.csv.gz")
    M, Qo, Qn = len(S.models), len(qo), len(qn)
    S.Yold = np.full((M, Qo), np.nan); S.Ynew = np.full((M, Qn), np.nan)
    for v, Y in (("old", S.Yold), ("new", S.Ynew)):
        b = a[a.v == v]
        Y[b.m.values - 1, b.q.values - 1] = b.y.values
    allsub = pd.concat([qo.subject.astype(str), qn.subject.astype(str)])
    codes, uniq = pd.factorize(allsub)
    S.subj_old = codes[:Qo]; S.subj_new = codes[Qo:]
    tgt = np.arange(Qo)
    if name == "livebench":
        partners = set(qn.partner.dropna().astype(int).tolist())
        tgt = np.array([q for q in range(Qo) if (q + 1) not in partners])
    S.target = tgt
    S.fam = S.models.family.values
    return S


def prepare(S, old_idx, new_idx):
    """Fits both tables; returns dict with e (G x J), spread, noise, x."""
    _, b, _ = rasch_fit(S.Yold[old_idx])
    th, d, _ = rasch_fit(S.Ynew[new_idx])
    Th, spread, noise = subject_abilities(S.Ynew[new_idx], th, d, S.subj_new, S.subj_old[S.target])
    e = Th - b[S.target][None, :]
    xr = Th.mean(1)
    sd = xr.std(ddof=1)
    x = (xr - xr.mean()) / sd if sd > 0 else np.zeros_like(xr)
    return dict(e=e, spread=spread, noise=noise, x=x, theta=th)


# ----------------------------------------------------------------- method H (section 3)
def solve_shift(e, y):
    f = lambda a: float((y - logistic(e + a)).sum())
    lo, hi = -60.0, 60.0
    if f(lo) <= 0: return lo
    if f(hi) >= 0: return hi
    a = 0.0
    for _ in range(200):
        fa = f(a)
        if abs(fa) < 1e-12: break
        if fa > 0: lo = a
        else: hi = a
        p = logistic(e + a)
        step = fa / max(float((p * (1 - p)).sum()), 1e-12)
        an = a + step
        if not (lo < an < hi): an = 0.5 * (lo + hi)
        a = an
    return a


def method_H(P, gi, ji, y):
    e = P["e"]; G, J = e.shape; Q = len(y)
    ee = e[gi, ji]
    alpha = solve_shift(ee, y)
    est = float(logistic(e + alpha).mean())
    r = y - logistic(ee + alpha)
    s2 = ((r - r.mean()) ** 2).sum() / (Q - 2)
    se2 = s2 / Q * (1.0 - Q / (G * J))
    half = tq975(Q - 2) * math.sqrt(max(se2, 0.0))
    return est, est - half, est + half, alpha


# ----------------------------------------------------------------- method I (section 4)
def _tau_widths():
    w = np.diff(TAUS)
    return np.append(w, w[-1])


def fit_tau(ee, xg_i, gi, y, G, xg, s2g, tau2):
    """Maximise over (alpha, c, u).  Return mode w, Hinv, log marginal (Laplace)."""
    n = G + 2
    prec = 1.0 / (tau2 + s2g)   # per model
    pc = 1.0 / 0.1 ** 2
    w = np.zeros(n)

    def obj(w):
        eta = ee + w[0] + w[1] * xg_i + w[2:][gi]
        ll = float((y * eta - np.logaddexp(0.0, eta)).sum())
        return ll - 0.5 * pc * w[1] ** 2 - 0.5 * float((prec * w[2:] ** 2).sum())

    def grad_hess(w):
        eta = ee + w[0] + w[1] * xg_i + w[2:][gi]
        p = logistic(eta); r = y - p; q = p * (1 - p)
        sr = np.bincount(gi, weights=r, minlength=G)
        sq = np.bincount(gi, weights=q, minlength=G)
        sqx = sq * xg
        gr = np.empty(n)
        gr[0] = r.sum(); gr[1] = (r * xg_i).sum() - pc * w[1]
        gr[2:] = sr - prec * w[2:]
        H = np.zeros((n, n))
        H[0, 0] = sq.sum(); H[0, 1] = H[1, 0] = sqx.sum(); H[1, 1] = (sq * xg * xg).sum() + pc
        H[0, 2:] = sq; H[2:, 0] = sq
        H[1, 2:] = sqx; H[2:, 1] = sqx
        H[np.arange(2, n), np.arange(2, n)] = sq + prec
        return gr, H

    f0 = obj(w)
    for it in range(100):
        gr, H = grad_hess(w)
        try:
            step = np.linalg.solve(H, gr)
        except np.linalg.LinAlgError:
            step = np.linalg.lstsq(H, gr, rcond=None)[0]
        t = 1.0
        while True:
            f1 = obj(w + t * step)
            if f1 >= f0 - 1e-12 or t < 1e-10: break
            t *= 0.5
        w = w + t * step
        done = abs(f1 - f0) < 1e-12 and np.abs(t * step).max() < 1e-8
        f0 = f1
        if done: break
    gr, H = grad_hess(w)
    sign, logdet = np.linalg.slogdet(H)
    Hinv = np.linalg.inv(H)
    logjoint = f0 - 0.5 * math.log(2 * math.pi * 0.01) - 0.5 * float(np.log(2 * math.pi / prec).sum())
    logmarg = logjoint + 0.5 * n * math.log(2 * math.pi) - 0.5 * logdet
    return w, Hinv, logmarg


def method_I(P, gi, ji, y):
    e = P["e"]; x = P["x"]; noise = P["noise"]; G, J = e.shape
    ee = e[gi, ji]; xg_i = x[gi]
    spread = P["spread"]
    h = max(0.15, spread) if spread > 0 else 0.2
    wid = _tau_widths()
    prior = np.exp(-TAUS ** 2 / (2 * h * h)) * wid
    nobs = np.bincount(gi, minlength=G).astype(float)
    sumy = np.bincount(gi, weights=y, minlength=G)
    scores = []; vars_ = []; lms = []
    for ti, tau in enumerate(TAUS):
        w, Hinv, lm = fit_tau(ee, xg_i, gi, y, G, x, noise, tau * tau)
        eta_g = w[0] + w[1] * x + w[2:]
        pall = logistic(e + eta_g[:, None])
        eta_i = ee + eta_g[gi]
        pa = logistic(eta_i)
        Pun = pall.sum(1) - np.bincount(gi, weights=pa, minlength=G)
        PQun = (pall * (1 - pall)).sum(1) - np.bincount(gi, weights=pa * (1 - pa), minlength=G)
        score = (sumy + Pun) / J
        vi = Hinv[0, 0] + x * x * Hinv[1, 1] + np.diag(Hinv)[2:] + 2 * x * Hinv[0, 1] \
            + 2 * Hinv[0, 2:] + 2 * x * Hinv[1, 2:]
        var = (PQun / J) ** 2 * vi + PQun / J ** 2
        scores.append(score); vars_.append(var); lms.append(lm)
    scores = np.array(scores); vars_ = np.array(vars_); lms = np.array(lms)
    wt = prior * np.exp(lms - lms.max()); wt = wt / wt.sum()
    mean = (wt[:, None] * scores).sum(0)
    var = (wt[:, None] * vars_).sum(0) + (wt[:, None] * (scores - mean) ** 2).sum(0)
    return mean, np.sqrt(np.maximum(var, 0.0)), wt


# ----------------------------------------------------------------- sampling (section 5)
def draw_sample(rng, G, J, Q):
    Q = min(Q, (G * J) // 2)
    base, extra = divmod(Q, G)
    plus = np.zeros(G, dtype=int); plus[rng.choice(G, extra, replace=False)] = 1
    gi = []; ji = []
    for g in range(G):
        k = base + plus[g]
        ji.append(rng.choice(J, k, replace=False)); gi.append(np.full(k, g))
    return np.concatenate(gi), np.concatenate(ji)


# ----------------------------------------------------------------- compare mode
def compare():
    if not os.path.isdir(EXCH):
        print("no exchange folder", EXCH); return
    metas = sorted(glob.glob(os.path.join(EXCH, "*_meta.csv")))
    cache = {}
    rows = []
    for mf in metas:
        case = os.path.basename(mf)[:-len("_meta.csv")]
        meta = pd.read_csv(mf)
        sname = str(meta["set"].iloc[0]).strip()
        if "case" in meta.columns: case = str(meta["case"].iloc[0]).strip()
        sp = pd.read_csv(os.path.join(EXCH, f"{case}_split.csv"))
        sa = pd.read_csv(os.path.join(EXCH, f"{case}_sample.csv"))
        if sname not in cache: cache[sname] = load_set(sname)
        S = cache[sname]
        mcol = sp.iloc[:, 0].values.astype(int)
        oldflag = sp["old"].values.astype(int) if "old" in sp.columns else sp.iloc[:, 1].values.astype(int)
        old_idx = np.sort(mcol[oldflag == 1] - 1); new_idx = np.sort(mcol[oldflag == 0] - 1)
        P = prepare(S, old_idx, new_idx)
        tpos = {q: i for i, q in enumerate(S.target)}
        pos_new = {m: i for i, m in enumerate(new_idx)}
        m_s = sa["m"].values.astype(int) - 1; q_s = sa["q"].values.astype(int) - 1
        gi = np.array([pos_new[m] for m in m_s]); ji = np.array([tpos[q] for q in q_s])
        y = sa["y"].values.astype(float)
        est, lo, hi, _ = method_H(P, gi, ji, y)
        for qn, v in (("H_est", est), ("H_low", lo), ("H_high", hi)):
            rows.append((case, sname, qn, v))
        mean, se, _ = method_I(P, gi, ji, y)
        for i, m in enumerate(new_idx):
            rows.append((case, sname, f"I_est:{m + 1}", mean[i]))
            rows.append((case, sname, f"I_se:{m + 1}", se[i]))
    out = pd.DataFrame(rows, columns=["case", "set", "quantity", "value"])
    os.makedirs(RES, exist_ok=True)
    out.to_csv(os.environ.get("S0_OUT", os.path.join(RES, "s0_python.csv")), index=False, float_format="%.10f")
    print("wrote", len(out), "rows for", len(metas), "cases")


# ----------------------------------------------------------------- coverage mode
_S = None


def random_split(S, rng):
    fams = np.unique(S.fam); M = len(S.fam)
    while True:
        order = rng.permutation(fams); old = np.zeros(M, bool)
        for f in order:
            old |= (S.fam == f)
            if old.sum() >= M / 2: break
        no = old.sum()
        if no >= M / 3 and M - no >= M / 3:
            return np.where(old)[0], np.where(~old)[0]


def one_draw(seed):
    S = _S
    rng = np.random.default_rng(seed)
    old_idx, new_idx = random_split(S, rng)
    P = prepare(S, old_idx, new_idx)
    G, J = P["e"].shape
    truth = S.Yold[np.ix_(new_idx, S.target)]       # G x J
    tg = truth.mean(1)
    out = {}
    for Qreq in (300, 1000):
        gi, ji = draw_sample(rng, G, J, Qreq)
        y = truth[gi, ji]
        est, lo, hi, alpha = method_H(P, gi, ji, y)
        mean, se, _ = method_I(P, gi, ji, y)
        shift = logistic(P["e"] + alpha).mean(1)
        out[Qreq] = dict(
            Qeff=len(y), H_err=est - tg.mean(), H_in=float(lo <= tg.mean() <= hi), H_w=hi - lo,
            I_mse=float(np.mean((mean - tg) ** 2)), I_in=float(np.mean(np.abs(mean - tg) <= 1.96 * se)),
            I_se=float(np.mean(se)), sh_mse=float(np.mean((shift - tg) ** 2)), G=G, nold=len(old_idx))
    return out


def coverage(name, N):
    global _S
    import multiprocessing as mp
    _S = load_set(name)
    seeds = [int(1000003 * (i + 1) + 17) for i in range(N)]
    ctx = mp.get_context("fork")
    with ctx.Pool(3) as pool:
        res = pool.map(one_draw, seeds, chunksize=1)
    rows = []
    for Qreq in (300, 1000):
        R = [r[Qreq] for r in res]
        rows.append(dict(
            set=name, Q=Qreq, Q_used=R[0]["Qeff"], draws=N, G_mean=np.mean([r["G"] for r in R]),
            H_rmse_pts=100 * math.sqrt(np.mean([r["H_err"] ** 2 for r in R])),
            H_cover=np.mean([r["H_in"] for r in R]), H_width_pts=100 * np.mean([r["H_w"] for r in R]),
            I_rmse_pts=100 * math.sqrt(np.mean([r["I_mse"] for r in R])),
            I_cover=np.mean([r["I_in"] for r in R]), I_mean_se_pts=100 * np.mean([r["I_se"] for r in R]),
            shift_rmse_pts=100 * math.sqrt(np.mean([r["sh_mse"] for r in R]))))
    df = pd.DataFrame(rows)
    path = os.path.join(RES, "s0_python_coverage.csv")
    if os.path.exists(path):
        old = pd.read_csv(path)
        old = old[old.set != name]
        df = pd.concat([old, df], ignore_index=True)
    os.makedirs(RES, exist_ok=True)
    df.to_csv(path, index=False)
    print(df[df.set == name].round(4).to_string())


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "compare": compare()
    elif mode == "coverage": coverage(sys.argv[2], int(sys.argv[3]))
    else:
        print(__doc__)
