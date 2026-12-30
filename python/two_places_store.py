"""The same questions at two places: HELM and the first Open LLM Leaderboard. Right or wrong per model and question. No score is printed at any step.

    .venv/bin/python -I python/two_places_store.py fetch     only the needed columns and files, into data/ext/places/ (can be started again; what is there is kept)
    .venv/bin/python -I python/two_places_store.py blind     are the questions the same everywhere? twins, mixed-up models, form of the replies: passed, failed or counts
    .venv/bin/python -I python/two_places_store.py dry       made-up verdicts in the real shape, for trying R/two_places.R
    .venv/bin/python -I python/two_places_store.py real      once, only when the rules allow it
Rules: notes/rules_two_places.md. Models and runs: results/places_models.csv (from names, dates and settings, before any verdict was read).
"""
import collections
import gzip
import io
import concurrent.futures as cf
import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python"))
from hellaswag_store import Remote, chunks, first, flat      # reading a file on the server piece by piece

RAW, OUT, HERE = (os.path.join(ROOT, *p) for p in (("data", "ext", "places"), ("data", "derived", "places"), ("data", "runs", "mmlu")))
MODELS, QUESTIONS, SUMS, RULES = "results/places_models.csv", "results/places_questions.csv", "results/places_checksums.csv", "notes/rules_two_places.md"
NEEDED = {"python/two_places_store.py", "python/hellaswag_store.py", "R/two_places.R", "R/single_model_miss.R", MODELS, QUESTIONS, SUMS}
STORE, HELM = "open-llm-leaderboard-old/details_%s", "https://storage.googleapis.com/crfm-helm-public/"
SITE, API = "https://huggingface.co/datasets/%s/resolve/main/%s", "https://huggingface.co/api/datasets/%s?blobs=true"
RIGHT, N, G = ("metrics.acc", "acc"), 14042, 1000
END = 16                                                       # questions are looked up by their last letters, then compared in full; the shortest has fewer than 40
HUMANITIES = set("formal_logic high_school_european_history high_school_us_history high_school_world_history international_law jurisprudence logical_fallacies moral_disputes moral_scenarios philosophy prehistory professional_law world_religions".split())
SOCIAL = set("econometrics high_school_geography high_school_government_and_politics high_school_macroeconomics high_school_microeconomics high_school_psychology human_sexuality professional_psychology public_relations security_studies sociology us_foreign_policy".split())
STEM = set("abstract_algebra anatomy astronomy college_biology college_chemistry college_computer_science college_mathematics college_physics computer_security conceptual_physics electrical_engineering elementary_mathematics high_school_biology high_school_chemistry high_school_computer_science high_school_mathematics high_school_physics high_school_statistics machine_learning".split())
norm = lambda s: s.replace(":", "-")
SENT = []                                                      # bytes that came over the line, for the count at the end
TAIL, PIECE = 16384, 1000                                        # bytes read at the end of a file; bytes of the packed questions that go into its mark
squeeze = lambda s: re.sub(r"\s+", "", s)
name_of = lambda model, run: "%s__%s.parquet" % (model.replace("/", "__"), run)


def get(url, last=0):
    """A file, unpacked; or, with last, the last bytes of it as they are stored."""
    for attempt in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python", "Accept-Encoding": "gzip", **({"Range": "bytes=-%d" % last} if last else {})}), timeout=60) as reply:
                b, packed = reply.read(), reply.headers.get("Content-Encoding") == "gzip"
            SENT.append(len(b))
            if last:
                if not packed or len(b) != last:
                    raise ValueError("not a packed file, or not its end")
                return b
            return gzip.decompress(b) if packed else b
        except OSError as e:
            if attempt == 7 or getattr(e, "code", 0) in (401, 403, 404):
                raise
            wait = getattr(e, "headers", None) and e.headers.get("Retry-After", "")
            time.sleep(min(int(wait), 330) + 1 if wait and wait.isdigit() else 5 * (attempt + 1))


class Ended(Remote):
    """A file on the server whose end is read once and kept: the description of the columns stands there, and mostly the verdicts too."""

    def __init__(self, url, size):
        super().__init__(url, size)
        self.start, self.end = size, b""
        self.keep(min(TAIL, size))
        need = struct.unpack("<I", self.end[-8:-4])[0] + 8
        if need > len(self.end):
            self.keep(min(need, size))
        self.meta = pq.read_metadata(io.BytesIO(b"PAR1" + self.end[-need:]))

    def keep(self, n):
        self.seek(self.size - n)
        self.start, self.end = self.size - n, super().read(n)

    def read(self, n=-1):
        n = self.size - self.at if n < 0 else min(n, self.size - self.at)
        if self.at < self.start or not self.end:
            return super().read(n)
        b = self.end[self.at - self.start:self.at - self.start + n]
        self.at += len(b)
        return b


def save(table, path, info):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pq.write_table(table.replace_schema_metadata({"info": json.dumps(info)}), path + ".part")
    os.replace(path + ".part", path)


def info_of(path):
    return json.loads(pq.read_schema(path).metadata[b"info"])


def models():
    m = pd.read_csv(os.path.join(ROOT, MODELS), keep_default_na=False, dtype=str)
    return m


def runs(m):
    """Every run of the leaderboard that is needed: (model, run, benchmark)."""
    u = m[m.used == "yes"]
    r = {(x.model, t, "gsm8k" if x.arm == "G" else "mmlu") for x in u.itertuples() for t in (x.from_run, x.to_run) if t}
    return sorted(r)


def here(model, run):
    """The run as kept from the first study, if it is there."""
    for t in (run, re.sub(r"T(\d\d)-(\d\d)-(\d\d)", r"T\1:\2:\3", run)):
        p = os.path.join(HERE, "%s__%s.csv.gz" % (model.replace("/", "__"), t))
        if os.path.exists(p):
            return p


def board_files(model, run, what):
    d = json.loads(get(API % (STORE % model.replace("/", "__"))))
    f = {}
    for s in d["siblings"]:
        x = re.search(r"details_harness\|(?:hendrycksTest-([a-z_]+)|(gsm8k))\|5_(.+)\.parquet$", s["rfilename"])
        if x and norm(x[3]) == run and (x[2] or "mmlu") == what:
            f[x[1] or "gsm8k"] = (s["rfilename"], s["size"])
    return f


def board_one(model, run, what, part, file, size, texts):
    """One file of the leaderboard: verdicts and a mark of the packed column with the questions; with texts the questions themselves."""
    r = Ended(SITE % (STORE % model.replace("/", "__"), urllib.parse.quote(file)), size)
    f = pq.ParquetFile(r, metadata=r.meta)
    there = {f.metadata.schema.column(i).path for i in range(f.metadata.num_columns)}
    want = {"text": "example"} if texts else {"right": first(RIGHT, there), "said": "predictions"}
    t = flat(f.read(columns=list(want.values())))
    d = {k: t.column(v).to_pylist() for k, v in want.items()}
    if "said" in d and what == "mmlu":                          # kept: the likeliest letter (0 to 3), -1 if two share the first place
        z = [[float(v) for v in (json.loads(x) if isinstance(x, str) else x)] for x in d.pop("said")]
        d["letter"] = [int(np.argmax(v)) if len(v) == 4 and v.count(max(v)) == 1 else -1 for v in z]
    elif "said" in d:                                           # kept of a reply: is it empty, does it hold the asked mark?
        z = [json.dumps(x) if not isinstance(x, str) else x for x in d.pop("said")]
        d["marked"], d["blank"] = ["####" in x for x in z], [not re.sub(r'[\[\]"\s]|\\n', "", x) for x in z]
    c = chunks(f, "example")
    mark = hashlib.sha256()
    for at in (c[0][0], max(c[0][0], c[-1][0] + c[-1][1] - PIECE)):
        r.seek(at)
        mark.update(r.read(PIECE))
    return part, d, "%s %s" % (" ".join("%d/%d" % x[1:] for x in c), mark.hexdigest()[:16]), r.got


def board(model, run, what, texts=False, again=False):
    path = os.path.join(RAW, "texts" if texts else "again" if again else "board", name_of(model, run) if what == "mmlu" else "gsm8k__" + name_of(model, run))
    if os.path.exists(path) or (not texts and not again and what == "mmlu" and here(model, run)):
        return model, 0, ""
    try:
        f = board_files(model, run, what)
        if len(f) != (57 if what == "mmlu" else 1):
            return model, 0, "%d files" % len(f)
        with cf.ThreadPoolExecutor(4) as ex:
            got = list(ex.map(lambda p: board_one(model, run, what, p, *f[p], texts), sorted(f)))
        d = pd.concat([pd.DataFrame(x[1]).assign(subject=x[0], row=lambda z: range(len(z))) for x in got])
        if len(d) != (N if what == "mmlu" else 1319):
            return model, 0, "%d rows" % len(d)
        save(pa.Table.from_pandas(d, preserve_index=False), path, {x[0]: x[2] for x in got})
        return model, sum(x[3] for x in got), ""
    except Exception as e:                                      # reported by name, never silently left out
        return model, 0, "%s: %s" % (type(e).__name__, str(e)[:80])


def helm_paths(x, subjects):
    return {"gsm8k": x.helm_prefix} if x.arm == "G" else {s: x.helm_prefix.replace("us_foreign_policy", s) for s in subjects}


def content(path):
    """Checksum and length of the unpacked content: the last 8 bytes of a packed file. The checksum in the list of files is that of the packed file and differs with the time of packing."""
    return get(HELM + urllib.parse.quote(path), last=8).hex()


def helm(x, subjects):
    path = os.path.join(RAW, "helm", "%s__%s.parquet" % (x.arm, x.helm_model))
    if os.path.exists(path):
        return x.model, 0, ""
    try:
        def one(sp):
            s, p = sp
            q = content(p + "instances.json")
            b = get(HELM + urllib.parse.quote(p + "display_predictions.json"))
            z = json.loads(b)
            d = {i["instance_id"]: i for i in z}
            if len(d) != len(z):
                raise ValueError("a question comes twice")
            size, right = len(b), {k: i["stats"].get("exact_match") for k, i in d.items()}
            if x.arm == "G":
                b = get(HELM + urllib.parse.quote(p + "per_instance_stats.json"))
                size, right = size + len(b), {}
                for i in json.loads(b):
                    v = [z["mean"] for z in i["stats"] if z["name"]["name"] == "final_number_exact_match" and not z["name"].get("perturbation")]
                    if len(v) != 1 or i["instance_id"] in right:
                        raise ValueError("measure not found once")
                    right[i["instance_id"]] = v[0]
            if set(right) != set(d):
                raise ValueError("replies and verdicts of different questions")
            return s, q, pd.DataFrame({"subject": s, "id": list(d), "right": [right[k] for k in d], "reply": [d[k]["predicted_text"].strip()[:4] for k in d], "blank": [not d[k]["predicted_text"].strip() for k in d]}), size
        with cf.ThreadPoolExecutor(6) as ex:
            got = list(ex.map(one, sorted(helm_paths(x, subjects).items())))
        d = pd.concat([g[2] for g in got])
        if x.arm == "G":
            d = d.drop(columns="reply")                         # no reply text is kept
        save(pa.Table.from_pandas(d, preserve_index=False), path, {g[0]: g[1] for g in got})
        return x.model, 0, ""                                   # its bytes are counted in get()
    except Exception as e:
        return x.model, 0, "%s: %s" % (type(e).__name__, str(e)[:80])


def items():
    q = [json.loads(line) for line in open(os.path.join(ROOT, "data", "items", "mmlu_test.jsonl"), encoding="utf-8")]
    g = [json.loads(line) for line in open(os.path.join(ROOT, "data", "items", "gsm8k_test.jsonl"), encoding="utf-8")]
    q.sort(key=lambda r: r["row_idx"])
    g.sort(key=lambda r: r["row_idx"])
    return q, g


def helm_texts(m, subjects):
    """The questions of HELM as one run holds them: text, options, key."""
    for arm in ("M", "G"):
        x = next(m[(m.arm == arm) & (m.used == "yes")].itertuples())
        path = os.path.join(RAW, "texts", "helm_%s.json" % arm)
        if os.path.exists(path):
            continue
        with cf.ThreadPoolExecutor(8) as ex:
            got = list(ex.map(lambda sp: (sp[0], get(HELM + urllib.parse.quote(sp[1] + "instances.json"))), sorted(helm_paths(x, subjects).items())))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({s: [{"id": i["id"], "text": i["input"]["text"], "split": i.get("split"), "options": [r["output"]["text"] for r in i["references"]], "right": [k for k, r in enumerate(i["references"]) if "correct" in r["tags"]]} for i in json.loads(b)] for s, b in got}, f)


def fetch():
    m = models()
    q, _ = items()
    subjects = sorted({r["subject"] for r in q})
    todo = runs(m)
    if "try" in sys.argv:                                       # one small run of each sort, to try the program on real files
        todo, m = [r for r in todo if not (r[2] == "mmlu" and here(*r[:2]))][:1] + [r for r in todo if r[2] == "gsm8k"][:1], pd.concat([m[(m.arm == a) & (m.used == "yes")].head(1) for a in "MG"])
    helm_texts(m, subjects)
    with cf.ThreadPoolExecutor(4) as ex:
        done = list(ex.map(lambda r: board(*r), todo)) + list(ex.map(lambda x: helm(x, subjects), [x for x in m[(m.used == "yes") & m.arm.isin(["M", "G"])].itertuples()]))
    kept = [r for r in runs(m) if r[2] == "mmlu" and here(*r[:2])]
    kept = kept[::max(1, len(kept) - 1)][:2]                    # two of the runs kept from the first study are fetched anew, to compare
    with cf.ThreadPoolExecutor(2) as ex:
        done += list(ex.map(lambda r: board(*r, again=True), kept))
    # one run of every way the questions are packed is read with its texts
    seen = {}
    for place, (model, run, what) in [("board", r) for r in todo] + [("again", r) for r in kept]:
        p = os.path.join(RAW, place, name_of(model, run) if what == "mmlu" else "gsm8k__" + name_of(model, run))
        if os.path.exists(p):
            seen.setdefault((what, tuple(sorted(info_of(p).items()))), (model, run, what))
    print("ways the questions are packed:", collections.Counter(k[0] for k in seen))
    with cf.ThreadPoolExecutor(4) as ex:
        done += list(ex.map(lambda r: board(*r, texts=True), seen.values()))
    bad = [d for d in done if d[2]]
    print("files asked for %d, not usable %d, fetched %.1f MB" % (len(done), len(bad), (sum(SENT) + sum(d[1] for d in done)) / 1e6))
    for d in bad:
        print("  ", d[0], d[2])


def places_of(texts, wanted):
    """Which of our questions is each text? By the end of the text, longest first; twins one after the other. -1: not found."""
    by = collections.defaultdict(list)
    for i, w in wanted:
        by[w[-END:]].append((i, w))
    out = []
    for t in texts:
        t = squeeze(t)
        hit = [c for c in by[t[-END:]] if t.endswith(c[1])]
        if not hit:
            out.append(-1)
            continue
        best = max(hit, key=lambda c: len(c[1]))
        by[t[-END:]].remove(best)
        out.append(best[0])
    return np.array(out)


def order_of(q, g):
    """For every way of packing: which of our questions stands in which row."""
    tail = lambda r: squeeze(r["question"].strip() + "".join("\n%s. %s" % (c, o) for c, o in zip("ABCD", r["choices"])) + "\nAnswer:")
    out = {}
    folder = os.path.join(RAW, "texts")
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".parquet"):
            continue
        t, what = pq.read_table(os.path.join(folder, f)).to_pandas(), "gsm8k" if f.startswith("gsm8k__") else "mmlu"
        mark = info_of(os.path.join(folder, f))
        for s, z in t.groupby("subject"):
            if (what, s, mark[s]) in out:
                continue
            z = z.assign(text=z.text.str.replace(r"\s*Answer:\s*$", "", regex=True)) if what == "gsm8k" else z      # the leaderboard keeps the bare question
            w = [(r["row_idx"], squeeze(r["question"])) for r in g] if what == "gsm8k" else [(r["row_idx"], tail(r)) for r in q if r["subject"] == s]
            out[what, s, mark[s]] = places_of(z.sort_values("row").text, w)
    return out


def board_verdicts(model, run, what, order, key, folder="board"):
    """0 or 1 in the order of our questions, and the state of the run."""
    p = here(model, run) if what == "mmlu" and folder == "board" else None
    if p:
        d = pd.read_csv(p).sort_values("row_idx")
        return d.correct.to_numpy(), "ok" if d.row_idx.tolist() == list(range(N)) else "rows missing", p, None
    p = os.path.join(RAW, folder, name_of(model, run) if what == "mmlu" else "gsm8k__" + name_of(model, run))
    if not os.path.exists(p):
        return None, "no file", None, None
    d, mark = pq.read_table(p).to_pandas(), info_of(p)
    v = np.full(N if what == "mmlu" else 1319, np.nan)
    for s, z in d.groupby("subject"):
        at = order.get((what, s, mark[s]))
        if at is None:                                          # the file with the questions of this way of packing is not there
            return None, "no texts", p, None
        if (at < 0).any() or len(set(at)) != len(z):
            return None, "questions not found", p, None
        v[at] = pd.to_numeric(z.sort_values("row").right, errors="coerce")
        if what == "mmlu":                                      # does the verdict follow from the likeliest letter and our key?
            letter, right = z.sort_values("row").letter.to_numpy(), v[at]
            if ((letter >= 0) & (right != (letter == key[at]))).any():
                return None, "another key", p, None
    return v, "ok", p, None if what == "mmlu" else (d.marked.mean(), d.blank.mean())


def helm_order(q, g):
    out, other = {}, {"M": set(), "G": set()}
    h = json.load(open(os.path.join(RAW, "texts", "helm_M.json"), encoding="utf-8"))
    for s, z in h.items():
        where = collections.defaultdict(list)
        for r in q:
            if r["subject"] == s:
                where[squeeze(r["question"]) + "|" + "|".join(map(squeeze, r["choices"]))].append(r)
        for i in z:
            if i["split"] != "test":
                continue
            hit = where[squeeze(i["text"]) + "|" + "|".join(map(squeeze, i["options"]))]
            if hit:
                r = hit.pop(0)
                out["M", s, i["id"]] = r["row_idx"]
                if i["right"] != [r["answer"]]:
                    other["M"].add(r["row_idx"])
    where, last = {squeeze(r["question"]): r["row_idx"] for r in g}, lambda x: (re.findall(r"-?\d[\d,]*(?:\.\d+)?", x) or [""])[-1].replace(",", "")
    ours = {r["row_idx"]: last(r["answer"].split("####")[-1]) for r in g}
    for i in json.load(open(os.path.join(RAW, "texts", "helm_G.json"), encoding="utf-8"))["gsm8k"]:
        if i["split"] == "test" and squeeze(i["text"]) in where:
            out["G", "gsm8k", i["id"]] = where[squeeze(i["text"])]
            if float(last(i["options"][0]) or "nan") != float(ours[where[squeeze(i["text"])]]):
                other["G"].add(where[squeeze(i["text"])])
    return out, other


def helm_verdicts(x, at, n, good, other):
    p = os.path.join(RAW, "helm", "%s__%s.parquet" % (x.arm, x.helm_model))
    if not os.path.exists(p):
        return None, "no file", None, None, None
    d = pq.read_table(p).to_pandas()
    k = [at.get((x.arm, s, i), -1) for s, i in zip(d.subject, d.id)]
    d = d[np.array(k) >= 0].assign(k=[i for i in k if i >= 0])
    if len(d) != n or d.k.nunique() != n:
        return None, "%d of the questions" % d.k.nunique(), p, None, None
    d = d.sort_values("k")
    if x.arm == "M":                                            # a reply that is a letter must be right exactly when that option reads like the one of our key; questions with another key at HELM aside
        letter = d.reply.str.strip().map({c: i for i, c in enumerate("ABCD")}).fillna(-1).to_numpy(int)
        if ((letter >= 0) & ~d.k.isin(other["M"]).to_numpy() & (d.right.to_numpy(float) != good[d.k.to_numpy(), letter])).any():
            return None, "another key", p, None, None
    return d.right.to_numpy(float), "ok", p, (0 if x.arm == "G" else (~d.reply.str.strip().isin(list("ABCD"))).mean(), d.blank.mean()), d.k.to_numpy()


def load(m):
    """All verdicts in memory: for every arm, side and model a row in the order of the question list."""
    q, g = items()
    order = order_of(q, g)
    at, other = helm_order(q, g)
    found = collections.Counter(k[0] for k in at)
    drawn = np.array(sorted(v for k, v in at.items() if k[0] == "G"))
    key = np.array([r["answer"] for r in q])
    good = np.array([[o.strip() == r["choices"][r["answer"]].strip() for o in r["choices"]] for r in q])       # a few questions have the same option twice; HELM takes either
    keep = {"M": np.array([r["row_idx"] not in other["M"] for r in q]), "G": np.array([k not in other["G"] for k in drawn])}       # a question with another key at HELM is left out at both places
    rows, state = {}, []
    for x in m[m.used == "yes"].itertuples():
        for side in ("from", "to"):
            if side == "from" and x.arm in "MG":
                v, s, p, form, k = helm_verdicts(x, at, N if x.arm == "M" else G, good, other)
                if s == "ok" and x.arm == "G" and not (k == drawn).all():
                    s = "other questions"
            else:
                v, s, p, form = board_verdicts(x.model, x.from_run if side == "from" else x.to_run, "gsm8k" if x.arm == "G" else "mmlu", order, key)
                v = v[drawn] if v is not None and x.arm == "G" else v
            if s == "ok" and not np.isin(v, [0, 1]).all():
                s = "no verdict for some questions"
            if s == "ok":
                rows[x.arm, side, x.model] = v[keep["G" if x.arm == "G" else "M"]].astype(np.int8)
            state.append({"arm": x.arm, "side": side, "model": x.model, "state": s, "form": "" if not form else round(float(form[0]), 3), "empty": "" if not form else round(float(form[1]), 3), "sha256": hashlib.sha256(open(p, "rb").read()).hexdigest() if p else ""})
    return q, drawn, rows, pd.DataFrame(state), order, found, keep


def mixed_up(rows, m, arm):
    """Check 4: a model whose own row at the other place is not among the 20% that go best with it, and that goes best, both ways, with a model of another maker."""
    k = [x for x in m[(m.arm == arm) & (m.used == "yes")].itertuples() if (arm, "from", x.model) in rows and (arm, "to", x.model) in rows]
    c = []
    for side in ("from", "to"):
        a = np.array([rows[arm, side, x.model] for x in k], float)
        a = a - a.mean(1, keepdims=True) - a.mean(0, keepdims=True) + a.mean()
        c.append(a / np.sqrt((a ** 2).sum(1, keepdims=True)))
    with np.errstate(all="ignore"):                           # this Mac's library warns without cause
        r = c[0] @ c[1].T
    if not np.isfinite(r).all():
        raise SystemExit("a model with nothing but one answer")
    rank = (r > np.diag(r)[:, None]).sum(1)                    # how many go better with it than its own row
    outside = rank >= np.ceil(.2 * len(k))
    both = [int(r[i].argmax()) for i in range(len(k))]
    back = [int(r[:, j].argmax()) for j in range(len(k))]
    out = [k[i].model for i in range(len(k)) if outside[i] and back[both[i]] == i and k[both[i]].maker != k[i].maker]
    return int(outside.sum()), out


def blind():
    if os.path.exists(os.path.join(ROOT, SUMS)):                # check 4 is made once, on the list as it was before the checks
        raise SystemExit("done already; for a new start take the list of models of the last commit and remove " + SUMS)
    m = models()
    q, drawn, rows, state, order, found, keep = load(m)
    print("questions of HELM found by text among ours: MMLU %d of %d, GSM8K %d of %d; with another key there, left out at both places: MMLU %d, GSM8K %d" % (found["M"], N, found["G"], G, (~keep["M"]).sum(), (~keep["G"]).sum()))
    print("rows of the leaderboard not found: %d" % sum(int((v < 0).sum()) for v in order.values()))
    marks = collections.defaultdict(set)
    for x in m[(m.used == "yes") & m.arm.isin(["M", "G"])].itertuples():
        p = os.path.join(RAW, "helm", "%s__%s.parquet" % (x.arm, x.helm_model))
        if os.path.exists(p):
            marks[x.arm].add(json.dumps(info_of(p), sort_keys=True))
    print("different question files among the HELM runs (1 is right):", {k: len(v) for k, v in marks.items()})
    lost = state[state.state.isin(["no file", "no texts"])]
    if len(lost) or any(len(v) != 1 for v in marks.values()) or found["M"] != N or found["G"] != G:
        raise SystemExit("stopped, nothing written: files missing for %s" % (sorted(set(lost.model)) or "none"))
    key = np.array([r["answer"] for r in q])
    text = pd.factorize(pd.Series([r["subject"] + squeeze(r["question"] + "|".join(r["choices"])) for r in q]))[0]     # 28 questions stand twice: which of the two is which cannot be told
    same_again = 0
    for f in sorted(os.listdir(os.path.join(RAW, "again"))):    # two runs of the first study, fetched anew
        model, run = f[:-8].rsplit("__", 1)
        a, b = (board_verdicts(model.replace("__", "/", 1), run, "mmlu", order, key, folder=w) for w in ("board", "again"))
        ok = a[1] == b[1] == "ok" and (np.bincount(text, a[0]) == np.bincount(text, b[0])).all()
        same_again += ok
        print("kept run fetched anew:", model, run[:10], "same" if ok else "NOT THE SAME (%s)" % b[1])
    if same_again != 2:
        raise SystemExit("stopped, nothing written: %d of 2 kept runs are the same when fetched anew" % same_again)
    out = [{"set": "mmlu", "position": i, "item": r["row_idx"], "subject": r["subject"], "group": "STEM" if r["subject"] in STEM else "humanities" if r["subject"] in HUMANITIES else "social sciences" if r["subject"] in SOCIAL else "other"} for i, r in enumerate([r for r, k in zip(q, keep["M"]) if k])]
    out += [{"set": "gsm8k", "position": i, "item": int(k), "subject": "gsm8k", "group": "all"} for i, k in enumerate(drawn[keep["G"]])]
    pd.DataFrame(out).to_csv(os.path.join(ROOT, QUESTIONS), index=False)
    # twins: different models with the same row at the same place. All of them go out, in every comparison that uses that run
    same = collections.defaultdict(set)
    for (arm, side, model), v in rows.items():
        if v.any():
            same["helm" if side == "from" and arm in "MG" else "board", arm == "G", v.tobytes()].add((arm, model))
    twins = [t for t in same.values() if len({x[1] for x in t}) > 1]
    print("groups of different models with the same row at one place:", len(twins), [sorted({x[1] for x in t}) for t in twins])
    copies = [x.model for x in m[(m.used == "yes") & (m.arm == "R")].itertuples() if ("R", "from", x.model) in rows and ("R", "to", x.model) in rows and (rows["R", "from", x.model] == rows["R", "to", x.model]).all()]
    print("exact copies among the repeats:", len(copies))
    why = {}
    for arm in "MG":
        n, bad = mixed_up(rows, m, arm)
        print("%s: own row outside the best 20%%: %d; left out as mixed up: %d %s" % (arm, n, len(bad), bad))
        if arm == "M" and len(bad) > 4:
            raise SystemExit("NOT HELD: more than 4 models left out as mixed up")
        why.update({(arm, b): "mixed up (check 4)" for b in bad})
    for t in twins:
        why.update({x: "same row as another model (check 3)" for x in t})
    for s in state[state.state != "ok"].itertuples():
        why[s.arm, s.model] = s.state
        print("  ", s.arm, s.side, s.model, s.state)
    form = {(s.arm, s.model): s.form > .05 if s.arm == "M" else s.form < .80 for s in state[state.form != ""].itertuples() if (s.arm, s.side) in (("M", "from"), ("G", "to"))}      # G: under 80% of the replies hold the mark
    m["form_often_missing"] = ["yes" if form.get((x.arm, x.model)) else "no" if (x.arm, x.model) in form else "" for x in m.itertuples()]
    for (arm, model), w in why.items():
        m.loc[(m.arm == arm) & (m.model == model), ["used", "why"]] = ["no", w]
    m.to_csv(os.path.join(ROOT, MODELS), index=False)
    state[["arm", "side", "model", "state", "sha256"]].to_csv(os.path.join(ROOT, SUMS), index=False)      # no share of any reply: it would be a limit for the score
    print("replies often not in the asked form:", m[m.form_often_missing == "yes"].groupby("arm").size().to_dict(), "; HELM runs with over 5% empty replies:", int((pd.to_numeric(state["empty"]) > .05).sum()))
    print("used:", m[m.used == "yes"].groupby("arm").agg(models=("model", "size"), makers=("maker", "nunique")).to_dict("index"))


def ready():
    text = open(os.path.join(ROOT, RULES), encoding="utf-8").read()
    want = dict(re.findall(r"^\| `([^`]+)` \| `([0-9a-f]{64})` \|", text, re.M))
    git = lambda *a: subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True).stdout
    if not NEEDED <= set(want):
        raise SystemExit("not frozen: " + ", ".join(sorted(NEEDED - set(want))))
    for f, h in want.items():
        if hashlib.sha256(open(os.path.join(ROOT, f), "rb").read()).hexdigest() != h:
            raise SystemExit("changed since the freeze: " + f)
    for f in [*want, RULES]:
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
    m = models()
    m = m[m.used == "yes"]
    q = pd.read_csv(os.path.join(ROOT, QUESTIONS))
    if mode == "real":
        ours, drawn, rows, state, _, _, keep = load(m)
        if q[q.set == "gsm8k"]["item"].tolist() != drawn[keep["G"]].tolist() or q[q.set == "mmlu"]["item"].tolist() != [r["row_idx"] for r, k in zip(ours, keep["M"]) if k]:
            raise SystemExit("not the questions of the list")
        old = pd.read_csv(os.path.join(ROOT, SUMS), keep_default_na=False, dtype=str).set_index(["arm", "side", "model"]).sha256
        for s in state.itertuples():
            if s.state != "ok" or old[s.arm, s.side, s.model] != s.sha256:
                raise SystemExit("file changed: %s %s" % (s.arm, s.model))
    else:                                                       # made up: one skill per model, a small movement per model, no link to the real verdicts
        rng, rows = np.random.default_rng(20261230), {}
        for x in m.itertuples():
            n = int((q.set == ("gsm8k" if x.arm == "G" else "mmlu")).sum())
            hard, lucky, z = np.random.default_rng(n).normal(0, 1.3, n), rng.random(n), rng.normal(.7, .8)
            for side in ("from", "to"):
                low = 0 if x.arm == "G" else .25
                p = low + (1 - low) / (1 + np.exp(-(z - hard + rng.normal(0, .08) + rng.normal(0, .4, n))))
                rows[x.arm, side, x.model] = (lucky < p).astype(np.int8)
    os.makedirs(OUT, exist_ok=True)
    if mode == "real":
        state[["arm", "side", "model", "form", "empty"]].to_csv(os.path.join(OUT, "form.csv"), index=False)
    pd.DataFrame([{"arm": a, "side": s, "model": x, "answers": "".join(map(str, v))} for (a, s, x), v in rows.items()]).to_csv(os.path.join(OUT, mode + ".csv.gz"), index=False)
    print("written: %d rows, %s" % (len(rows), mode))


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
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
