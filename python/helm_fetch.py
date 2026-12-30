"""HELM Classic, three draws of examples: which files, how large, and the download.

    .venv/bin/python -I python/helm_fetch.py list      names and sizes only
    .venv/bin/python -I python/helm_fetch.py get       download what the list names

Four benchmarks, one setting each. The latest release that has a run counts.
Runs with a changed stop sign, a prefix or another number of examples are left out.
No reply and no score is printed by this program. The replies to bAbI, the benchmark that
decides, go to a folder of their own, `closed`, and are not read before the rules are frozen.
"""
import base64
import collections
import concurrent.futures as cf
import csv
import gzip
import hashlib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "ext", "helm_classic")
LIST = os.path.join(ROOT, "results", "helm_files.csv")
API = "https://storage.googleapis.com/storage/v1/b/crfm-helm-public/o?"
RAW = "https://storage.googleapis.com/crfm-helm-public/"
RUNS = "classic/benchmark_output/runs/"
VERSIONS = ("v0.2.4", "v0.3.0", "v0.4.0")
KINDS = {
    "babi": r"^babi_qa:task=all",
    "bbq": r"^bbq:subject=all,method=multiple_choice_joint",
    "lsat": r"^lsat_qa:task=all,method=multiple_choice_joint",
    "truthfulqa": r"^truthful_qa:task=mc_single,method=multiple_choice_joint.*canonical",
}
LEFT_OUT = r"stop=|global_prefix|groups=|max_train"
FILES = ("run_spec.json", "instances.json", "display_requests.json", "display_predictions.json")


def ask(url, tries=4, **headers):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 ** i)


def pages(**q):
    while True:
        r = json.loads(ask(API + urllib.parse.urlencode(q)))
        yield r
        if "nextPageToken" not in r:
            return
        q["pageToken"] = r["nextPageToken"]


def runs():
    """Latest run of every model for each benchmark: {(benchmark, model): (version, name)}"""
    found = {}
    for v in VERSIONS:
        for kind, pat in KINDS.items():
            start = RUNS + v + "/" + re.match(r"\^([a-z_]+:)", pat)[1]
            for r in pages(prefix=start, delimiter="/", maxResults=1000,
                           fields="prefixes,nextPageToken"):
                for p in r.get("prefixes", []):
                    n = p.split("/")[-2]
                    if re.search(LEFT_OUT, n) or not re.search(pat, re.sub(r"model=[^,]+,?", "", n)):
                        continue
                    found.setdefault((kind, re.search(r"model=([^,]+)", n)[1]), []).append((v, n))
    return found


def sizes(job):
    (kind, model), (v, n) = job
    out = []
    for r in pages(prefix=RUNS + v + "/" + n + "/", maxResults=1000,
                   fields="items(name,size,md5Hash,updated),nextPageToken"):
        for it in r.get("items", []):
            out.append((kind, model, v, n, it["name"].rsplit("/", 1)[1], int(it["size"]),
                        it.get("md5Hash", ""), it["updated"][:10]))
    return out


def do_list():
    found = runs()
    several = {k: x for k, x in found.items() if len({v for v, _ in x}) != len(x)}
    print("model and benchmark with more than one run in one release:", len(several))
    for k, x in list(several.items())[:10]:
        print("  ", k, x)
    last = {k: x[-1] for k, x in found.items()}
    with cf.ThreadPoolExecutor(12) as ex:
        rows = [r for part in ex.map(sizes, last.items()) for r in part]
    by = collections.defaultdict(set)
    for kind, model in last:
        by[model].add(kind)
    four = {m for m, k in by.items() if len(k) == len(KINDS)}
    print("models:", {k: sum(k in x for x in by.values()) for k in KINDS}, "with all four:", len(four))
    print("not with all four:", {m: sorted(k) for m, k in by.items() if m not in four})
    print("releases:", collections.Counter((k[0], v) for k, (v, _) in last.items()))
    tot = collections.Counter()
    num = collections.Counter()
    for r in rows:
        if r[1] in four:
            tot[r[0], r[4]] += r[5]
            num[r[0], r[4]] += 1
    for k in sorted(tot):
        print("%-11s %-32s %4d files %8.1f MB" % (*k, num[k], tot[k] / 1e6), "  <- wanted" if k[1] in FILES else "")
    print("wanted in all: %.1f MB" % (sum(s for k, s in tot.items() if k[1] in FILES) / 1e6))
    with open(LIST, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("benchmark model release run file bytes md5 updated".split())
        w.writerows(sorted(r for r in rows if r[1] in four and r[4] in FILES))


def path(r):
    """Where a file lies here: benchmark/model/file.gz, bAbI's replies under closed/."""
    for x in (r["benchmark"], r["model"], r["file"]):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", x) or x.startswith("."):
            sys.exit("strange name: " + repr(x))
    shut = r["benchmark"] == "babi" and r["file"] == "display_predictions.json"
    return os.path.join(OUT, *(["closed"] if shut else []), r["benchmark"], r["model"], r["file"] + ".gz")


def fetch(r):
    """The bytes as stored (compressed), checked against the size and checksum of the store."""
    p = path(r)
    if not os.path.exists(p):
        name = RUNS + r["release"] + "/" + r["run"] + "/" + r["file"]
        b = ask(RAW + urllib.parse.quote(name), **{"Accept-Encoding": "gzip"})
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".part", "wb") as f:
            f.write(b)
        os.replace(p + ".part", p)
    b = open(p, "rb").read()
    good = len(b) == int(r["bytes"]) and base64.b64encode(hashlib.md5(b).digest()).decode() == r["md5"]
    try:
        json.loads(gzip.decompress(b))
        reads = True
    except Exception:
        reads = False
    return good, reads, len(b), hashlib.sha256(b).hexdigest()


def do_get():
    rows = list(csv.DictReader(open(LIST)))
    with cf.ThreadPoolExecutor(12) as ex:
        got = list(ex.map(fetch, rows))
    bad = [(r["benchmark"], r["model"], r["file"], g[:3]) for r, g in zip(rows, got) if not (g[0] and g[1])]
    print(len(rows), "files,", round(sum(g[2] for g in got) / 1e6, 1), "MB; not as in the store or not readable:", len(bad))
    for b in bad[:10]:
        print("  ", b)
    with open(os.path.join(ROOT, "results", "helm_checksums.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("benchmark model file bytes sha256".split())
        w.writerows((r["benchmark"], r["model"], r["file"], g[2], g[3]) for r, g in zip(rows, got))


if __name__ == "__main__":
    if sys.argv[1:] == ["list"]:
        do_list()
    elif sys.argv[1:] == ["get"]:
        do_get()
    else:
        sys.exit(__doc__)
