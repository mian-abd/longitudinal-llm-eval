"""What the full run would cost, from the pilot: python python/own_price.py. Writes results/own_price.csv (one row for each model) and results/own_price_total.csv. Asks nothing.

For every model, benchmark and prompt: tokens read = characters of all prompts of the full run x tokens per character in the pilot; tokens written = mean of the ten pilot
replies x number of prompts; times the listed price. The range comes from drawing the ten questions again 2,000 times, the same ones for all models, because a long question is long for everybody. Prices charged in the pilot are compared with the list.

The full run gives every reply 16,384 tokens (log D-053), the pilot gave 8,192. So a pilot reply that was cut off counts with the length of its second try (`own_run.py again`), at most
16,384; two makers allow no second try, their replies keep the length at which they were cut off.
"""
import csv, json, os, sys
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_full
import own_run as O
Q = O.load(); ROOM = 16384


def cells():
    """Every prompt of the full run, as python/own_full.py asks it."""
    return [tuple(i.split("|")) for b in ("bird", "agieval") for p in own_full.pairs(Q, b) for i in p["ids"]]


def size(k):
    return sum(len(m["content"]) for m in O.ASK[k[0], k[1]](Q[k[0], k[2], k[3]]))


def main():
    C = cells()
    with ProcessPoolExecutor(6) as ex:
        F = pd.DataFrame(C, columns=["benchmark", "prompt", "version", "question"]).assign(chars=list(ex.map(size, C, chunksize=50)))
    full = F.groupby(["benchmark", "prompt"]).agg(n=("chars", "size"), chars=("chars", "sum")); print(full)
    T = O.tasks(Q); pc = {k: sum(len(m["content"]) for m in v) for k, v in T.items()}
    R = pd.read_csv(O.DIR + ".csv", dtype={"question": str}); R["chars"] = [pc["|".join(x)] for x in R[["benchmark", "prompt", "version", "question"]].astype(str).values]
    old = O.DIR; O.DIR += "/again"; again = {(r["model"], r["id"]): min(r["out"], ROOM) for r in O.replies()}; O.DIR = old
    ids = ["|".join(x) for x in R[["benchmark", "prompt", "version", "question"]].astype(str).values]
    R["wrote"] = R.out; R["out"] = [again.get((m, i), o) if f == "length" else o for m, i, o, f in zip(R.model, ids, R.out, R.finish)]
    M = pd.read_csv("results/own_models.csv").set_index("model"); g = np.random.default_rng(1); out = []
    pick = {(b, p): g.integers(0, 10, (2000, 10)) for b in ("bird", "agieval") for p in "AB"}; part = {}
    for m, r in R.groupby("model"):
        pi, po = M.loc[m, "usd_per_m_in"], M.loc[m, "usd_per_m_out"]; row = {"model": m, "answers": len(r), "charged": r.cost.sum(), "listed": (r["in"].sum() * pi + r.wrote.sum() * po) / 1e6}
        for b in ("bird", "agieval"):
            mid, draws = 0, np.zeros(2000)
            for p in "AB":
                x = r[(r.benchmark == b) & (r.prompt == p)].sort_values("question"); assert len(x) == 10
                f = full.loc[(b, p)]; read = f.chars * x["in"].sum() / x.chars.sum() * pi / 1e6; o = x.out.values
                mid += read + f.n * o.mean() * po / 1e6; draws += read + f.n * o[pick[b, p]].mean(1) * po / 1e6
            part[m, b] = draws
            row.update({f"{b}_usd": mid, f"{b}_low": np.quantile(draws, .05), f"{b}_high": np.quantile(draws, .95), f"{b}_out": r[r.benchmark == b].out.mean(), f"{b}_cut": (r[r.benchmark == b].finish == "length").sum()})
        out.append(row)
    D = pd.DataFrame(out); D["seconds"] = [R[R.model == m].seconds.median() for m in D.model]; D.round(4).to_csv("results/own_price.csv", index=False)
    print(D.round(3).to_string())
    U = D.set_index("model"); usd = U.bird_usd + U.agieval_usd; low = usd[usd <= own_full.DEAR].index; ten = sorted(own_full.repeats(own_full.parts(own_full.pairs(Q, "bird")), own_full.models())[0]); n = {b: sum(int(full.loc[(b, p)].n) for p in "AB") for b in ("bird", "agieval")}; X = []
    for name, who in (("all", U.index), (f"at most {own_full.DEAR} dollars each", low)):
        for bs in (("bird",), ("agieval",), ("bird", "agieval")):
            v = sum(part[m, b] for m in who for b in bs); X.append([name, len(who), "+".join(bs), len(who) * sum(n[b] for b in bs), sum(U.loc[who, b + "_usd"].sum() for b in bs), np.quantile(v, .05), np.quantile(v, .95),
                                                                     sum(2 * own_full.REPEAT / n[b] * U.loc[ten, b + "_usd"].sum() for b in bs)])
    X = pd.DataFrame(X, columns=["models", "n", "benchmark", "answers", "usd", "low", "high", "repeats_usd"]); X.round(2).to_csv("results/own_price_total.csv", index=False); print(X.round(1).to_string())
    print("left out by price:", usd[usd > own_full.DEAR].round(1).to_dict(), "; asked twice:", list(ten))


if __name__ == "__main__":
    main()
