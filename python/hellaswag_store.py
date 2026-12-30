"""HellaSwag on the first Open LLM Leaderboard: right or wrong per model and question. No score is printed at any step.

    .venv/bin/python -I python/hellaswag_store.py fetch     only the needed columns, by range requests, into data/ext/hellaswag/
    .venv/bin/python -I python/hellaswag_store.py blind     are the questions, their order and the key the same in every file? how many questions per source and part?
    .venv/bin/python -I python/hellaswag_store.py dry       made-up verdicts in the real shape, for trying R/hellaswag.R
    .venv/bin/python -I python/hellaswag_store.py real      once, only when the rules allow it
Rules: notes/rules_hellaswag.md. Models and files: results/hellaswag_models.csv (made from names, before any verdict was read).
"""
import collections
import concurrent.futures as cf
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "data", "ext", "hellaswag"), os.path.join(ROOT, "data", "derived", "hellaswag")
RULES = "notes/rules_hellaswag.md"
SITE = "https://huggingface.co/datasets/%s/resolve/main/%s"
PUBLIC = ("Rowan/hellaswag", "data/validation-00000-of-00001.parquet")
RIGHT, PLAIN, KEY, TEXT = ("metrics.acc_norm", "acc_norm"), ("metrics.acc", "acc"), ("gold_index", "gold"), "example"
NEEDED = {"python/hellaswag_store.py", "R/hellaswag.R", "R/single_model_miss.R", "results/hellaswag_models.csv", "results/hellaswag_questions.csv", "results/hellaswag_checksums.csv"}
N = 10042


class Remote(io.RawIOBase):
    """A file on the server, read piece by piece."""

    def __init__(self, url, size):
        self.url, self.size, self.at, self.got = url, size, 0, 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, to, whence=0):
        self.at = {0: to, 1: self.at + to, 2: self.size + to}[whence]
        return self.at

    def tell(self):
        return self.at

    def read(self, n=-1):
        n = self.size - self.at if n < 0 else min(n, self.size - self.at)
        if n <= 0:
            return b""
        for attempt in range(5):
            try:
                q = urllib.request.Request(self.url, headers={"Range": "bytes=%d-%d" % (self.at, self.at + n - 1), "User-Agent": "python"})
                b = urllib.request.urlopen(q, timeout=60).read()
                break
            except OSError:
                if attempt == 4:
                    raise
        if len(b) != n:
            raise OSError("%d bytes instead of %d" % (len(b), n))
        self.at += n
        self.got += n
        return b


def local(model):
    return os.path.join(RAW, "columns", model.replace("/", "__") + ".parquet")


def first(names, there):
    """The column under one of these names; in the newer files the key is a list of one ("gold_index.list.element")."""
    hit = [n for n in names if n in there or any(t.startswith(n + ".list.") for t in there)]
    if not hit:
        raise KeyError(names)
    return hit[0]


def single(column):
    """A list of one becomes its element; anything else is a fault."""
    c = column.combine_chunks() if isinstance(column, pa.ChunkedArray) else column
    if pa.types.is_list(c.type) or pa.types.is_large_list(c.type):
        n = np.asarray(c.value_lengths().fill_null(0))
        if not (n == 1).all():
            raise ValueError("lists that do not hold one element")
        return c.flatten()
    return c


def flat(table):
    while any(pa.types.is_struct(f.type) for f in table.schema):
        table = table.flatten()
    return table


def fetch_one(row, text=False):
    path = local(row.model) if not text else os.path.join(RAW, "one_file_with_texts.parquet")
    if os.path.exists(path):
        return row.model, 0, ""
    try:
        r = Remote(SITE % (row.dataset, urllib.parse.quote(row.file)), int(row.bytes))
        f = pq.ParquetFile(r)
        there = {f.metadata.schema.column(i).path for i in range(f.metadata.num_columns)}
        want = {"right": first(RIGHT, there), "plain": first(PLAIN, there), "key": first(KEY, there)}
        if text:
            want = {"text": TEXT, "key": want["key"]}
        t = flat(f.read(columns=list(want.values())))
        t = pa.table({k: single(t.column(v)) for k, v in want.items()})
        if t.num_rows != N:
            return row.model, r.got, "%d rows" % t.num_rows
        os.makedirs(os.path.dirname(path), exist_ok=True)
        pq.write_table(t, path + ".part")
        os.replace(path + ".part", path)
        return row.model, r.got, ""
    except Exception as e:      # reported by name, never silently left out
        return row.model, 0, "%s: %s" % (type(e).__name__, str(e)[:80])


def fetch():
    m = pd.read_csv(os.path.join(ROOT, "results", "hellaswag_models.csv"))
    os.makedirs(RAW, exist_ok=True)
    p = os.path.join(RAW, "validation.parquet")
    got = 0
    if not os.path.exists(p):
        b = urllib.request.urlopen(urllib.request.Request(SITE % PUBLIC, headers={"User-Agent": "python"}), timeout=120).read()
        got += len(b)
        with open(p, "wb") as f:
            f.write(b)
    rows = list(m.itertuples(index=False))
    done = [fetch_one(rows[0], text=True)]
    with cf.ThreadPoolExecutor(6) as ex:
        done += list(ex.map(fetch_one, rows))
    got += sum(d[1] for d in done)
    bad = [d for d in done if d[2]]
    print("files %d, not usable %d, fetched %.1f MB" % (len(rows), len(bad), got / 1e6))
    for d in bad:
        print("  ", d[0], d[2])


def clean(s):
    """As the harness writes a question."""
    s = s.strip().replace(" [title]", ". ")
    return re.sub(r"\[.*?\]", "", s).replace("  ", " ")


def squeeze(s):
    return re.sub(r"\W+", " ", s).strip().lower()


def questions():
    """The public questions in the order of the verdict files. The key of that order is what every file is held against."""
    q = pd.read_parquet(os.path.join(RAW, "validation.parquet"))
    if len(q) != N:
        raise SystemExit("%d public questions" % len(q))
    q["text"] = [squeeze(clean("%s: %s %s" % (a, x, y.capitalize()))) for a, x, y in zip(q.activity_label, q.ctx_a, q.ctx_b)]
    t = pd.read_parquet(os.path.join(RAW, "one_file_with_texts.parquet"))
    where = collections.defaultdict(list)
    for i, (x, k) in enumerate(zip(q.text, q.label.astype(int))):
        where[x, k].append(i)
    order, double = [], 0
    for x, k in zip(t.text, t.key.astype(int)):
        x = squeeze(clean(x))
        hit = where.get((x, k)) or []
        if not hit:
            order.append(-1)
            continue
        double += len(hit) > 1
        order.append(hit.pop(0))
    return q, np.array(order), double, t.key.to_numpy().astype(int)


def blind():
    q, order, double, key = questions()
    print("questions found among the public ones %d of %d, with a twin of the same text and key %d" % ((order >= 0).sum(), N, double))
    if (order < 0).any():
        raise SystemExit("not every question was found")
    d = q.iloc[order].reset_index(drop=True)
    d["source"] = d.source_id.str.extract(r"^(activitynet|wikihow)", expand=False)
    out = pd.DataFrame({"id": range(N), "ind": d.ind, "source": d.source, "part": d.split_type, "topic": pd.factorize(d.activity_label)[0], "unit": pd.factorize(d.source_id)[0],
                        "key": key, "words": d.endings.map(lambda e: round(float(np.mean([len(x.split()) for x in e])), 1))})
    if out.isna().any().any():
        raise SystemExit("a question without source or part")
    out.to_csv(os.path.join(ROOT, "results", "hellaswag_questions.csv"), index=False)
    print(pd.crosstab(out.source, out.part, margins=True).to_string())
    print("units %d, topics %d; topics in both parts %d; topics in both sources %d" % (out.unit.nunique(), out.topic.nunique(), (out.groupby("topic").part.nunique() > 1).sum(), (out.groupby("topic").source.nunique() > 1).sum()))
    m = pd.read_csv(os.path.join(ROOT, "results", "hellaswag_models.csv"))
    rows, seen = [], {}
    for x in m.model:
        p = local(x)
        if not os.path.exists(p):
            rows.append((x, "no file", "", "", ""))
            continue
        t = pd.read_parquet(p)
        k = t.key.astype(int).to_numpy()
        same = int((k == key).sum())
        lost = int(t.right.isna().sum() + (~t.right.isin([0, 1])).sum())
        h = hashlib.sha256(t.right.fillna(-1).astype(int).to_numpy().astype("int8").tobytes()).hexdigest()
        twin = seen.setdefault(h, x)
        rows.append((x, "ok" if same == N and not lost else "key %d of %d, no verdict %d" % (same, N, lost), "" if twin == x else twin, hashlib.sha256(open(p, "rb").read()).hexdigest(), ""))
    r = pd.DataFrame(rows, columns=["model", "state", "same_as", "sha256", "note"]).drop(columns="note")
    r.to_csv(os.path.join(ROOT, "results", "hellaswag_checksums.csv"), index=False)
    print(r.state.value_counts().to_string())
    print("models whose verdicts are all equal to another's:", (r.same_as != "").sum())


def ready():
    text = open(os.path.join(ROOT, RULES), encoding="utf-8").read()
    want = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|", text, re.M))
    git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout
    if not NEEDED <= set(want):
        raise SystemExit("not frozen: " + ", ".join(sorted(NEEDED - set(want))))
    for f, h in want.items():
        if hashlib.sha256(open(os.path.join(ROOT, f), "rb").read()).hexdigest() != h:
            raise SystemExit("changed since the freeze: " + f)
        if not git("ls-files", f).strip():
            raise SystemExit("not in the repository: " + f)
    if git("status", "--porcelain", "--untracked-files=no").strip():
        raise SystemExit("something is not committed")
    git("fetch", "-q", "origin")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        raise SystemExit("not pushed")
    if os.path.exists(os.path.join(OUT, "real.csv.gz")):
        raise SystemExit("already opened")


def store(mode):
    q = pd.read_csv(os.path.join(ROOT, "results", "hellaswag_questions.csv"))
    c = pd.read_csv(os.path.join(ROOT, "results", "hellaswag_checksums.csv"), keep_default_na=False)
    c = c[(c.state == "ok") & (c.same_as == "")]
    rng, parts = np.random.default_rng(20261230), []
    hard = rng.normal(0, 1.2, N)
    if mode == "dry":
        info = pd.read_csv(os.path.join(ROOT, "results", "hellaswag_models.csv")).set_index("model")
        lean = {k: rng.normal(0, .12) for k in info.maker.unique()}
    for x, h in zip(c.model, c.sha256):
        if mode == "real":
            if hashlib.sha256(open(local(x), "rb").read()).hexdigest() != h:
                raise SystemExit("file changed: " + x)
            t = pd.read_parquet(local(x))
            right, plain = t.right.astype(int).to_numpy(), t.plain.astype(int).to_numpy()
        else:                    # made up: one skill per model, one leaning per maker towards one of the sources
            z = rng.normal(1, .8) + lean[info.maker[x]] * np.where(q.source == "wikihow", 1, -1) - hard
            right, plain = ((rng.random(N) < .25 + .75 / (1 + np.exp(-(z - s)))).astype(int) for s in (0, .4))
        parts.append(pd.DataFrame({"model": x, "id": q.id, "right": right, "plain": plain}))
    os.makedirs(OUT, exist_ok=True)
    pd.concat(parts).to_csv(os.path.join(OUT, mode + ".csv.gz"), index=False)
    print("written: %d models, %d questions, %s" % (len(parts), N, mode))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what == "fetch":
        fetch()
    elif what == "blind":
        blind()
    elif what == "dry":
        store("dry")
    elif what == "real":
        ready()
        store("real")
    else:
        raise SystemExit(__doc__)
