"""MMBench 1.0 and 1.1 (OpenVLMRecords): right or wrong per model and question. No score is printed.

    .venv/bin/python -I python/mmbench_store.py dry     made-up verdicts in the real shape, for trying the measuring program
    .venv/bin/python -I python/mmbench_store.py real    once, only when the rules allow it
Tables in data/derived/mmbench/{dry,real}_{EN,CN}.csv.gz: model, id, version, right (every rotated copy right: the official rule),
first (the unrotated copy alone), official (letters read as in the maintainers' program where it reads one), lost (a copy could not be read).
"""
import glob
import hashlib
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "ext", "mmbench", "raw")
OUT = os.path.join(ROOT, "data", "derived", "mmbench")
RULES = "notes/rules_mmbench.md"
NAME = {("EN", "old"): "MMBench", ("EN", "new"): "MMBench_V11", ("CN", "old"): "MMBench_CN", ("CN", "new"): "MMBench_CN_V11"}
ROTATED = 1000000                       # a rotated copy has the number of its question plus a multiple of this
NEEDED = {"python/mmbench_store.py", "python/mmbench_blind.py", "R/mmbench.R", "R/single_model_miss.R", "results/mmbench_questions.csv",
          "results/mmbench_replies.csv", "results/mmbench_models.csv", "results/mmbench_checksums.csv", "python/mmbench_page.py"}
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
    hit = [c for c, x in options.items() if x and x.lower() in t.lower()]
    return hit[0] if len(hit) == 1 else None


def official(reply, options):
    """The maintainers' rule in short form: a lone letter, then the text of one option. Their present program has more steps and hands the rest to a judge model; there we keep our own letter."""
    t = "" if reply is None else str(reply)
    w = re.sub(r"[.()\[\],:;!*#{}]", " ", t).split()
    hit = [c for c in options if c in w]
    if len(hit) == 1 and not ("A" in w and len(w) > 3):
        return hit[0]
    if len(hit) != 1 and len(t) <= 2 * sum(len(x) for x in options.values()):
        hit = [c for c, x in options.items() if x.lower() in t.lower()]
        if len(hit) == 1:
            return hit[0]
    return letter(reply, options)


def models(lang):
    name = [set(os.path.basename(f)[:-len("__%s.xlsx" % NAME[lang, v])] for f in glob.glob(os.path.join(RAW, "*__%s.xlsx" % NAME[lang, v])))
            for v in ("old", "new")]
    return sorted(name[0] & name[1])


def sheet(model, lang, version, columns):
    return pd.read_excel(os.path.join(RAW, "%s__%s.xlsx" % (model, NAME[lang, version])), engine="openpyxl",
                         usecols=lambda c: c in columns, dtype={c: str for c in "ABCD"}, keep_default_na=False)


def options(d):
    return [{c: str(x).strip() for c, x in zip("ABCD", r) if str(x).strip() not in ("", "nan")}
            for r in d[list("ABCD")].itertuples(index=False)]


def verdicts(job):
    model, lang, version = job
    d = sheet(model, lang, version, ["index", *"ABCD", "prediction", "answer"])
    o, key = options(d), d.answer.astype(str).str.strip()
    ours = pd.Series([letter(p, x) for p, x in zip(d.prediction, o)])
    d["right"] = ours == key
    d["official"] = pd.Series([official(p, x) for p, x in zip(d.prediction, o)]) == key
    d["lost"] = ours.isna()
    d["id"] = d["index"] % ROTATED
    d = d.sort_values("index")
    g = d.groupby("id")
    t = pd.DataFrame(dict(right=g.right.all(), first=g.right.first(), official=g.official.all(), lost=g.lost.any())).astype(int)
    return t.reset_index().assign(model=model, version=version)


def allowed():
    """The scores are opened only with frozen and pushed rules, with unchanged programs and data, and once."""
    def git(*a):
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()
    text = open(os.path.join(ROOT, RULES)).read()
    if "*Frozen on" not in text:
        sys.exit("the rules are not frozen")
    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit("uncommitted changes")
    sums = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|", text, re.M))
    if NEEDED - set(sums):
        sys.exit("no checksum for " + ", ".join(sorted(NEEDED - set(sums))))
    for name, want in sums.items():
        if not git("ls-files", "--", name):
            sys.exit("not in the repository: " + name)
        if hashlib.sha256(open(os.path.join(ROOT, name), "rb").read()).hexdigest() != want:
            sys.exit("changed since the freeze: " + name)
    git("fetch", "-q", "origin")
    if git("rev-list", "origin/main..HEAD"):
        sys.exit("not pushed")
    if glob.glob(os.path.join(OUT, "real_*")) or os.path.exists(os.path.join(ROOT, "results", "mmbench_numbers.csv")):
        sys.exit("already opened")
    marks = pd.read_csv(os.path.join(ROOT, "results", "mmbench_checksums.csv"))
    for name, want in zip(marks.file, marks.sha256):
        if hashlib.sha256(open(os.path.join(RAW, name), "rb").read()).hexdigest() != want:
            sys.exit("another file than the one downloaded: " + name)


def made_up(lang):
    """Skills by maker and model, one difficulty per question; the added questions ask a little for a second skill."""
    import numpy as np
    r = np.random.default_rng(7)
    q = pd.read_csv(os.path.join(ROOT, "results", "mmbench_questions.csv"))
    m = pd.read_csv(os.path.join(ROOT, "results", "mmbench_models.csv"))
    k = {x: i for i, x in enumerate(m.maker.unique())}
    f = m.maker.map(k).values
    a = 1.2 + r.normal(0, .7, len(k))[f] + r.normal(0, .4, len(m))
    b = r.normal(0, .25, len(k))[f]
    p = 1 / (1 + np.exp(-(a[:, None] + b[:, None] * (q.part == "added").values - r.normal(0, 1.3, len(q)))))
    x = (r.random(p.shape) < p).astype(int)
    for i, name in enumerate(m.model):
        if name in models(lang):
            for v, gone in (("old", "added"), ("new", "removed")):
                s = (q.part != gone).values
                yield pd.DataFrame(dict(id=q.id[s], right=x[i, s], first=np.maximum(x[i, s], r.random(s.sum()) < .05).astype(int),
                                        official=x[i, s], lost=0, model=name, version=v))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) == 2 else ""
    if mode not in ("dry", "real"):
        sys.exit(__doc__)
    if mode == "real":
        allowed()
    os.makedirs(OUT, exist_ok=True)
    for lang in ("EN", "CN"):
        if mode == "real":
            with ProcessPoolExecutor(12) as ex:
                t = pd.concat(ex.map(verdicts, [(m, lang, v) for m in models(lang) for v in ("old", "new")], chunksize=4))
        else:
            t = pd.concat(made_up(lang))
        t[["model", "id", "version", "right", "first", "official", "lost"]].to_csv(os.path.join(OUT, "%s_%s.csv.gz" % (mode, lang)), index=False)
        print(mode, lang, len(t), "rows,", t.model.nunique(), "models,", t.id.nunique(), "questions")
