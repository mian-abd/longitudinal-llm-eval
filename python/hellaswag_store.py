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
import os
import re
import subprocess
import sys
import time
import urllib.error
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
RIGHT, PLAIN, OLD_KEY, TEXT = ("metrics.acc_norm", "acc_norm"), ("metrics.acc", "acc"), "gold", "example"
ANCHOR, NEWER, PIECE = "huggyllama/llama-13b", "huggyllama/llama-7b", 4000      # an older file with key and texts, a newer one with texts
GROUPS = {"things": ["Cars and Other Vehicles", "Computers and Electronics", "Food and Entertaining", "Hobbies and Crafts", "Home and Garden"],      # named before any label was read
          "people": ["Education and Communications", "Family Life", "Philosophy and Religion", "Relationships", "Work World", "Youth"]}
NEEDED = {"python/hellaswag_store.py", "R/hellaswag.R", "R/single_model_miss.R", "results/hellaswag_models.csv", "results/hellaswag_questions.csv", "results/hellaswag_checksums.csv"}
N = 10042


class Remote(io.RawIOBase):
    """A file on the server, read piece by piece."""

    def __init__(self, url, size):
        self.site, self.url, self.size, self.at, self.got = url, url, size, 0, 0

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
        for attempt in range(8):
            try:
                q = urllib.request.Request(self.url, headers={"Range": "bytes=%d-%d" % (self.at, self.at + n - 1), "User-Agent": "python"})
                with urllib.request.urlopen(q, timeout=60) as reply:
                    b, self.url = reply.read(), reply.geturl()              # the site is asked once per file, then its store
                break
            except OSError as e:
                if attempt == 7:
                    raise
                self.url, busy = self.site, isinstance(e, urllib.error.HTTPError) and e.code == 429
                wait = e.headers.get("Retry-After", "") if busy else ""
                time.sleep(min(int(wait), 330) + 1 if wait.isdigit() else 45 if busy else 2)
        if len(b) != n:
            raise OSError("%d bytes instead of %d" % (len(b), n))
        self.at += n
        self.got += n
        return b


def local(model):
    return os.path.join(RAW, "columns", model.replace("/", "__") + ".parquet")


def first(names, there):
    hit = [n for n in names if n in there]
    if not hit:
        raise KeyError(names)
    return hit[0]


def flat(table):
    while any(pa.types.is_struct(f.type) for f in table.schema):
        table = table.flatten()
    return table


def chunks(f, name):
    """Place, packed and unpacked size of a column in every row group of a file."""
    m = f.metadata
    i = [m.schema.column(j).path for j in range(m.num_columns)].index(name)
    c = [m.row_group(g).column(i) for g in range(m.num_row_groups)]
    return [(x.dictionary_page_offset if x.has_dictionary_page else x.data_page_offset, x.total_compressed_size, x.total_uncompressed_size) for x in c]


def fetch_one(row, texts=False):
    """Verdicts of one model. Older files carry the key. In newer ones it is empty: there the packed column with the questions is told by its sizes and three pieces of it."""
    path = os.path.join(RAW, "texts", row.model.replace("/", "__") + ".parquet") if texts else local(row.model)
    if os.path.exists(path):
        return row.model, 0, ""
    try:
        r = Remote(SITE % (row.dataset, urllib.parse.quote(row.file)), int(row.bytes))
        f = pq.ParquetFile(r)
        there = {f.metadata.schema.column(i).path for i in range(f.metadata.num_columns)}
        old = OLD_KEY in there and sum(c[1] for c in chunks(f, OLD_KEY)) >= 2510          # a key of four letters for 10,042 questions needs at least this many bytes
        want = {"text": TEXT} if texts else {"right": first(RIGHT, there), "plain": first(PLAIN, there)}
        if old:
            want["key"] = OLD_KEY
        t = flat(f.read(columns=list(want.values())))
        t = pa.table({k: t.column(v) for k, v in want.items()})
        if t.num_rows != N:
            return row.model, r.got, "%d rows" % t.num_rows
        c = chunks(f, TEXT)
        mark, middle = hashlib.sha256(), c[len(c) // 2]
        for at in (c[0][0], middle[0] + middle[1] // 2, c[-1][0] + c[-1][1] - PIECE):       # start, middle and end
            r.seek(at)
            mark.update(r.read(PIECE))
        t = t.replace_schema_metadata({"layout": "older" if old else "newer", "texts": "%s %s" % (" ".join("%d/%d" % x[1:] for x in c), mark.hexdigest())})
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
    done = [fetch_one(r, texts=True) for r in rows if r.model in (ANCHOR, NEWER)]
    with cf.ThreadPoolExecutor(4) as ex:
        done += list(ex.map(fetch_one, rows))
    got += sum(d[1] for d in done)
    bad = [d for d in done if d[2]]
    print("models %d, not usable %d, fetched %.1f MB" % (len(rows), len(bad), got / 1e6))
    for d in bad:
        print("  ", d[0], d[2])


def clean(s):
    """As the harness writes a question."""
    s = s.strip().replace(" [title]", ". ")
    return re.sub(r"\[.*?\]", "", s).replace("  ", " ")


def squeeze(s):
    return re.sub(r"\W+", " ", s).strip().lower()


def texts(model):
    t = pq.read_table(os.path.join(RAW, "texts", model.replace("/", "__") + ".parquet"))
    return t, dict(t.schema.metadata)


def questions():
    """The public questions in the order of the verdict files: by the texts and the key of one older file."""
    q = pd.read_parquet(os.path.join(RAW, "validation.parquet"))
    if len(q) != N:
        raise SystemExit("%d public questions" % len(q))
    q["text"] = [squeeze(clean("%s: %s %s" % (a, x, y.capitalize()))) for a, x, y in zip(q.activity_label, q.ctx_a, q.ctx_b)]
    t, info = texts(ANCHOR)
    if info[b"layout"] != b"older":
        raise SystemExit("the anchor has no key")
    t = t.to_pandas()
    where = collections.defaultdict(list)
    for i, (x, k) in enumerate(zip(q.text, q.label.astype(int))):
        where[x, k].append(i)
    order, double = [], 0
    for x, k in zip(t.text, t.key.astype(int)):
        hit = where.get((squeeze(clean(x)), k)) or []
        double += len(hit) > 1
        order.append(hit.pop(0) if hit else -1)
    n, mark = texts(NEWER)
    if mark[b"layout"] != b"newer" or n.column("text").to_pylist() != t.text.tolist():
        raise SystemExit("the newer files do not ask the same questions in the same order")
    return q, np.array(order), double, t.key.to_numpy().astype(int), mark[b"texts"]


def verdicts(model):
    """Both verdict columns as numbers (five older files hold them as text), and what the file says of itself."""
    t = pq.read_table(local(model))
    d = t.to_pandas()
    for c in ("right", "plain"):
        d[c] = pd.to_numeric(d[c], errors="coerce")
    return d, dict(t.schema.metadata)


def blind():
    q, order, double, key, newer = questions()
    print("questions found among the public ones %d of %d, with a twin of the same text and key %d" % ((order >= 0).sum(), N, double))
    if (order < 0).any():
        raise SystemExit("not every question was found")
    d = q.iloc[order].reset_index(drop=True)
    d["source"] = d.source_id.str.extract(r"^(activitynet|wikihow)", expand=False)
    letters = lambda x: re.sub(r"[^a-z]", "", x.lower().replace("&", "and"))
    group = {letters(x): g for g, names in GROUPS.items() for x in names}
    out = pd.DataFrame({"id": range(N), "ind": d.ind, "source": d.source, "part": d.split_type, "topic": pd.factorize(d.activity_label)[0], "unit": pd.factorize(d.source_id)[0],
                        "group": [group.get(letters(x), "") if s == "wikihow" else "" for x, s in zip(d.activity_label, d.source)],
                        "words": d.endings.map(lambda e: round(float(np.mean([len(x.split()) for x in e])), 1))})
    if out.isna().any().any():
        raise SystemExit("a question without source or part")
    g = out[out.group != ""].groupby("group").agg(questions=("id", "size"), topics=("topic", "nunique"))
    if len(g) < 2 or (g.questions < 500).any() or (g.topics < 3).any():
        out["group"] = ""
    out.to_csv(os.path.join(ROOT, "results", "hellaswag_questions.csv"), index=False)
    print(pd.crosstab(out.source, out.part, margins=True).to_string())
    print(out.groupby("source").agg(topics=("topic", "nunique"), units=("unit", "nunique")).to_string())
    print(g.to_string())
    m = pd.read_csv(os.path.join(ROOT, "results", "hellaswag_models.csv"))
    state, sums, right = {}, {}, {}
    for x in m.model:
        p = local(x)
        if not os.path.exists(p):
            state[x] = "no file"
            continue
        t, info = verdicts(x)
        sums[x] = hashlib.sha256(open(p, "rb").read()).hexdigest()
        if not t.right.isin([0, 1]).all() or not t.plain.isin([0, 1]).all():
            state[x] = "no verdict for some questions"
            continue
        if info[b"layout"] == b"older":
            state[x] = "ok" if (t.key.astype(int).to_numpy() == key).all() else "another key"
        else:
            state[x] = "ok" if info[b"texts"] == newer else "other questions"
        right[x] = t.right.astype("int8").to_numpy()
    good = [x for x in m.model if state[x] == "ok"]
    total, twin, seen = sum(right[x].astype(int) for x in good), {}, {}
    for x in good:              # in the same order as the others? only passed or failed is said
        if not np.corrcoef(right[x], total - right[x])[0, 1] > .05:
            state[x] = "does not go with the others"
        twin[x] = seen.setdefault(right[x].tobytes(), x)
    r = pd.DataFrame({"model": m.model, "state": [state[x] for x in m.model], "same_as": ["" if twin.get(x, x) == x else twin[x] for x in m.model], "sha256": [sums.get(x, "") for x in m.model]})
    r.to_csv(os.path.join(ROOT, "results", "hellaswag_checksums.csv"), index=False)
    print(r.state.value_counts().to_string())
    for x in r[r.state != "ok"].itertuples():
        print("  ", x.model, x.state)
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
            t = verdicts(x)[0]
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
