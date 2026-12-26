"""Study C of plan v3: which unseen models can be used, and which of their runs.

The unseen models took MMLU-Pro through a chat template, so they were left out of the
development set. This applies the same checks as check_mmlu_pro_versions.py and
check_mmlu_runs.py to them: same weights at both runs, and on each leaderboard a full
run that reproduces the published score (within 0.01 points).
Reads file lists and small results files only; no answers are opened.
Output: results/template_models.csv, one row per model with both runs and its state.
"""
import csv, json, re, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from huggingface_hub import HfApi, HfFileSystem

TASK = "leaderboard_mmlu_pro"
api, fs = HfApi(), HfFileSystem()


def call(f, *a, **k):
    for i in range(15):
        try:
            return f(*a, **k)
        except Exception as e:
            if not any(s in str(e) for s in ("429", "timed out", "Connection", "502", "503", "504")):
                raise
            time.sleep(25 if "429" in str(e) else 5)
    raise RuntimeError("still failing")


def pro_runs(r):
    name = r["model"].replace("/", "__")
    repo, out = f"open-llm-leaderboard/{name}-details", []
    size = {f.path: f.size for f in call(lambda: list(
        api.list_repo_tree(repo, repo_type="dataset", recursive=True))) if hasattr(f, "size")}
    for f in size:
        if f"samples_{TASK}_" in f and size[f] > 100e6:
            t = f.split(TASK + "_")[1].rsplit(".json", 1)[0]
            info = f"{f.rsplit('/', 1)[0]}/results_{t}.json"
            if info in size:
                j = json.loads(call(fs.cat_file, f"datasets/{repo}/{info}"))
                out.append(dict(run=t, dtype=j["config"]["model_dtype"], template=bool(j.get("chat_template")),
                                score=100 * j["results"][TASK]["acc,none"], mb=round(size[f] / 1e6)))
    ok = [x for x in out if x["template"] and abs(x["score"] - float(r["mmlu_pro"])) < 0.01]
    return max(ok, key=lambda x: x["run"]) if ok else None


def mmlu_run(r):
    repo = "open-llm-leaderboard-old/details_" + r["model"].replace("/", "__")
    files = call(api.list_repo_files, repo, repo_type="dataset")
    n = Counter(f.split("/")[0] for f in files if "hendrycksTest-" in f and f.endswith(".parquet"))
    for run in sorted((k for k, v in n.items() if v == 57), reverse=True):
        name = next((f for f in files if f.endswith(f"results_{run}.json")), None)
        if not name:
            continue
        text = call(fs.cat_file, f"datasets/{repo}/{name}").decode()
        res = json.loads(re.sub(r"\bNaN\b", "null", text))
        res = res.get("results", res)
        acc = [v["acc"] for k, v in res.items() if "hendrycksTest-" in k]
        if len(acc) == 57 and abs(100 * sum(acc) / 57 - float(r["mmlu"])) < 0.01:
            return run


def check(r):
    out = dict(model=r["model"], type=r["type"], v1_chat_template=r["v1_chat_template"], hub_date=r["hub_date"],
               mmlu=r["mmlu"], mmlu_pro=r["mmlu_pro"], mmlu_run="", pro_run="", pro_dtype="", pro_mb="", state="")
    try:
        a, b = mmlu_run(r), pro_runs(r)
    except Exception as e:
        return {**out, "state": "archive: " + type(e).__name__}
    out["mmlu_run"] = a or ""
    if b:
        out.update(pro_run=b["run"], pro_dtype=b["dtype"], pro_mb=b["mb"])
    out["state"] = "match" if a and b else "no MMLU run" if b else "no MMLU-Pro run" if a else "neither run"
    return out


if __name__ == "__main__":
    dev = {r["model"].lower() for r in csv.DictReader(open("results/model_families_v2.csv"))}
    pool = [r for r in csv.DictReader(open("results/shared_models_weights.csv"))
            if r["v2_chat_template"] == "True" and r["weights"] in ("same_commit", "same_weights")
            and float(r["mmlu"]) >= 35 and r["model"].lower() not in dev]
    assert len({r["model"].lower() for r in pool}) == len(pool)
    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(check, pool))
    with open("results/template_models.csv", "w", newline="") as f:
        w = csv.DictWriter(f, out[0].keys())
        w.writeheader()
        w.writerows(out)
    good = [r for r in out if r["state"] == "match"]
    print(len(out), "candidates;", dict(Counter(r["state"] for r in out)))
    print("GB to read:", sum(r["pro_mb"] for r in good) / 1e3)
    print("G11", "PASS" if len(good) >= 60 else "FAIL")
