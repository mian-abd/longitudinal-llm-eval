"""Check that each of the 194 usable models has an MMLU run behind its published score.

Reads only file lists and small results files from the first leaderboard archive.
A model passes if some run has all 57 subject files and its mean over subjects is
within 0.01 points of the published score.
Output: results/shared_models_mmlu_runs.csv
"""
import csv, json, re, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from huggingface_hub import HfApi, HfFileSystem

api, fs = HfApi(), HfFileSystem()


def call(f, *a, **k):
    for _ in range(15):
        try:
            return f(*a, **k)
        except Exception as e:
            if "429" not in str(e):
                raise
            time.sleep(25)
    raise RuntimeError("still rate limited")


def check(r):
    repo = "open-llm-leaderboard-old/details_" + r["model"].replace("/", "__")
    try:
        files = call(api.list_repo_files, repo, repo_type="dataset")
    except Exception as e:
        return dict(model=r["model"], state="no archive: " + type(e).__name__, run="", score="", published=r["mmlu"])
    n = Counter(f.split("/")[0] for f in files if "hendrycksTest-" in f and f.endswith(".parquet"))
    best = None
    for run in sorted((k for k, v in n.items() if v == 57), reverse=True):
        name = next((f for f in files if f.endswith(f"results_{run}.json")), None)
        if not name:
            continue
        text = call(fs.cat_file, f"datasets/{repo}/{name}").decode()
        res = json.loads(re.sub(r"\bNaN\b", "null", text))
        res = res.get("results", res)
        acc = [v["acc"] for k, v in res.items() if "hendrycksTest-" in k]
        score = 100 * sum(acc) / len(acc) if len(acc) == 57 else float("nan")
        gap = abs(score - float(r["mmlu"]))
        if best is None or gap < best[0]:
            best = (gap, run, score)
        if gap < 0.01:
            break
    if best is None:
        return dict(model=r["model"], state="no complete run", run="", score="", published=r["mmlu"])
    return dict(model=r["model"], state="match" if best[0] < 0.01 else "score differs",
                run=best[1], score=round(best[2], 3), published=r["mmlu"])


info = {r["model"]: r for r in csv.DictReader(open("results/shared_models_weights.csv"))}
pool = [info[r["model"]] for r in csv.DictReader(open("results/shared_models_runs.csv"))
        if r["chat_template"] == "False"]
with ThreadPoolExecutor(8) as ex:
    out = list(ex.map(check, pool))
with open("results/shared_models_mmlu_runs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys())
    w.writeheader()
    w.writerows(out)
print(len(out), dict(Counter(r["state"] for r in out)))
for r in out:
    if r["state"] != "match":
        print("  ", *r.values())
