"""Did the weights change between the two leaderboard runs of a shared model?

A different commit often means an edited README. This compares the LFS
fingerprints of the weight files at both commits (Hugging Face model API,
file listings only, no weights are fetched). Standard library only.
Input:  results/shared_models_mmlu_pro.csv
Output: results/shared_models_weights.csv
Status: same_commit, same_weights, changed_weights (same format, new hash),
        format_changed (no weight format in common), unavailable
"""
import collections, csv, json, os, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor


def weights(model, sha):
    url = (f"https://huggingface.co/api/models/{urllib.parse.quote(model)}"
           f"/tree/{urllib.parse.quote(sha or 'main')}?limit=1000")
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=15) as r:
                files = json.load(r)
            out = collections.defaultdict(set)
            for f in files:
                p = f["path"]
                if "lfs" not in f:
                    continue
                if p.endswith(".safetensors"):
                    out["safetensors"].add(f["lfs"]["oid"])
                elif p.endswith(".bin") and "training_args" not in p:
                    out["bin"].add(f["lfs"]["oid"])
            return dict(out)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                return None
            time.sleep(2 * (i + 1))
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2 * (i + 1))
    return "error"


def status(r):
    if r["same_sha"] == "True":
        return "same_commit"
    a, b = weights(r["model"], r["v1_sha"]), weights(r["model"], r["v2_sha"])
    if "error" in (a, b):
        return "error"
    if not a or not b:
        return "unavailable"
    common = set(a) & set(b)
    if not common:
        return "format_changed"
    return "same_weights" if any(a[k] == b[k] for k in common) else "changed_weights"


rows = list(csv.DictReader(open("results/shared_models_mmlu_pro.csv")))
OUT, done = "results/shared_models_weights.csv", {}
if os.path.exists(OUT):                        # resume: only errors are retried
    key = lambda r: (r["model"], r["v1_sha"], r["v2_sha"])
    done = {key(r): r["weights"] for r in csv.DictReader(open(OUT)) if r["weights"] != "error"}
    status_new = status
    status = lambda r: done.get(key(r)) or status_new(r)
with ThreadPoolExecutor(4) as ex:
    st = list(ex.map(status, rows))
for r, s in zip(rows, st):
    r["weights"] = s
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)
nt = [r for r in rows if r["v1_chat_template"] == r["v2_chat_template"] == "False"]
print("all     ", dict(collections.Counter(st)))
print("no chat template", dict(collections.Counter(r["weights"] for r in nt)))
good = [r for r in nt if r["weights"] in ("same_commit", "same_weights")]
sp = [r for r in good if r["same_precision"] == "True"]
ab = [r for r in good if float(r["mmlu_pro"]) > 15]
print("usable: same weights, no template", len(good), "| also same precision", len(sp),
      "| of the first group, above 15% on Pro", len(ab), "| organisations", len({r["org"] for r in good}))
print("PASS" if "error" not in st else "INCOMPLETE: network errors, rerun")
for r, s in zip(rows, st):
    if s == "error":
        print("  retry:", r["model"], r["v1_sha"][:12], r["v2_sha"][:12])
