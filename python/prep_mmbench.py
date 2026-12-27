"""MMBench 1.0 and 1.1 (OpenVLMRecords): one row per model and base question, right only if every rotated copy is right (the official rule).

    .venv/bin/python -I python/prep_mmbench.py data/ext/mmbench/raw data/derived/mmbench EN      (or CN)
Prints counts and how many replies can be read as a letter. It never prints a score: the set is held out until the rules are frozen.
"""
import glob
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

RAW, OUT, LANG = sys.argv[1], sys.argv[2], sys.argv[3]
V = {"old": "MMBench" if LANG == "EN" else "MMBench_CN", "new": "MMBench_V11" if LANG == "EN" else "MMBench_CN_V11"}
FINAL = re.compile(r"(?:answer|option|choice|答案|选项|选择|选)\s*(?:is|:|：|为|是|应该是|应为)*\s*[\*\s\"'“\(（\[]*(?:\\boxed\{)?\s*(?:\\text\{)?\s*([A-D])(?![A-Za-z])", re.I)
BOXED = re.compile(r"\\boxed\{\s*(?:\\text\{)?\s*\(?([A-D])(?![A-Za-z])")


def letter(reply, options):
    """The option a reply chose, or None. First a marked final answer, then a lone letter, then the text of exactly one option."""
    t = "" if reply is None else str(reply).strip()
    if not t or t == "nan":
        return None
    for pat in (BOXED, FINAL):
        m = pat.findall(t)
        if m and m[-1].upper() in options:
            return m[-1].upper()
    w = re.sub(r"[.()\[\],:;!*#{}。，、：；（）\"'“”]", " ", t).split()
    hit = [c for c in options if c in w]
    if len(hit) == 1 and not (hit[0] == "A" and len(w) > 3 and w[0] != "A"):
        return hit[0]
    low = t.lower()
    hit = [c for c, x in options.items() if x and x.lower() in low]
    return hit[0] if len(hit) == 1 else None


def read(model, v):
    d = pd.read_excel(f"{RAW}/{model}__{V[v]}.xlsx", engine="openpyxl", dtype={c: str for c in "ABCD"}, keep_default_na=False)
    o = [{c: str(r[k]).strip() for k, c in enumerate("ABCD") if str(r[k]).strip() not in ("", "nan")} for r in d[list("ABCD")].itertuples(index=False)]
    d["got"] = [letter(p, x) for p, x in zip(d.prediction, o)]
    d["base"] = d["index"].astype(int) % 1000000
    d["right"] = d.got == d.answer.astype(str).str.strip()
    return d


def one(model):
    try:
        r = {}
        for v in V:
            d = read(model, v)
            r[v] = (d.groupby("base").right.all().astype(int), d.got.notna().mean(), len(d), (d.prediction.astype(str).str.strip() == "").mean(), d.set_index("index").prediction.astype(str).str.strip())
        a, b = r["old"][4], r["new"][4]
        k = a.index.intersection(b.index)
        return model, r["old"][0], r["new"][0], dict(model=model, rows_old=r["old"][2], rows_new=r["new"][2], read_old=r["old"][1], read_new=r["new"][1], empty_old=r["old"][3], empty_new=r["new"][3], same_reply=(a[k] == b[k]).mean())
    except Exception as e:  # a damaged file: listed, not hidden
        return model, None, None, dict(model=model, error=str(e)[:100])


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    models = sorted(os.path.basename(f)[: -len(f"__{V['old']}.xlsx")] for f in glob.glob(f"{RAW}/*__{V['old']}.xlsx") if os.path.exists(f.replace(f"__{V['old']}.xlsx", f"__{V['new']}.xlsx")))
    q = {}
    for v in V:  # the questions, from the first model's file: key, and does each rotated copy carry its own key?
        d = pd.read_excel(f"{RAW}/{models[0]}__{V[v]}.xlsx", engine="openpyxl", dtype={c: str for c in "ABCD"}, keep_default_na=False)
        d["base"] = d["index"].astype(int) % 1000000
        d["keytext"] = [str(r[a]).strip() for r, a in zip(d.to_dict("records"), d.answer)]
        print(v, "rows", len(d), "questions", d.base.nunique(), "| copies whose key points to the same option text:", round((d.groupby("base").keytext.nunique() == 1).mean(), 4))
        q[v] = d.groupby("base").agg(split=("split", "first"), category=("category", "first"), copies=("index", "size"), text=("question", "first"), opts=("keytext", "first")).reset_index()
    m = q["old"].merge(q["new"], on="base", how="outer", suffixes=("_old", "_new"), indicator=True)
    m["identical"] = (m._merge == "both") & (m.text_old == m.text_new) & (m.opts_old == m.opts_new) & (m.copies_old == m.copies_new)
    print("questions kept", (m._merge == "both").sum(), "identical", m.identical.sum(), "removed", (m._merge == "left_only").sum(), "added", (m._merge == "right_only").sum())
    m.drop(columns=["text_old", "text_new", "opts_old", "opts_new"]).to_csv(f"{OUT}/{LANG}_questions.csv", index=False)
    with ProcessPoolExecutor(12) as ex:
        res = list(ex.map(one, models))
    info = pd.DataFrame([r[3] for r in res])
    info.to_csv(f"{OUT}/{LANG}_runs.csv", index=False)
    for i, v in enumerate(V):
        pd.DataFrame({r[0]: r[1 + i] for r in res if r[1] is not None}).to_csv(f"{OUT}/{LANG}_{v}.csv.gz")
    print(len(models), "models with both versions; damaged:", int(info.get("error", pd.Series(dtype=str)).notna().sum()))
    lo = info[["read_old", "read_new"]].min(axis=1)
    print("share of replies read as a letter, lowest of the two versions: quantiles", lo.quantile([0, 0.05, 0.1, 0.25, 0.5]).round(3).to_dict())
    print("below 95%:", info.assign(lo=lo)[lo < 0.95][["model", "read_old", "read_new", "empty_old", "empty_new"]].round(3).to_string(index=False))
    print("same reply on kept rows: quantiles", info.same_reply.quantile([0, 0.1, 0.25, 0.5, 0.75]).round(3).to_dict())
