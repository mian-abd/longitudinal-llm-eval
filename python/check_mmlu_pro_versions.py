"""Find which MMLU-Pro release each shared model was tested on, and choose its run.

MMLU-Pro was edited many times under one name. The leaderboard did not record the
release, but it stored a fingerprint (a hash of every question, prompt and answer).
This recomputes the fingerprint for each release and matches them.
Needs `hf auth login`; reads only small settings files (about 0.1 MB each).

Outputs: data/items/mmlu_pro_versions/COMMIT/   the releases (not in Git)
         results/mmlu_pro_versions.csv          what changed in each release
         results/mmlu_pro_question_changes.csv  questions edited since June 2024
         results/shared_models_runs.csv         chosen MMLU-Pro run per model
The chosen run is the newest full one that reproduces the published score.
"""
import csv, hashlib, json, os, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pyarrow.parquet as pq
from huggingface_hub import HfApi, HfFileSystem, hf_hub_download
from huggingface_hub.errors import HfHubHTTPError

DATA, TASK, LETTERS = "TIGER-Lab/MMLU-Pro", "leaderboard_mmlu_pro", "ABCDEFGHIJ"
BASE = "241199e1"                       # 11 June 2024, used by most models
api, fs = HfApi(), HfFileSystem()


def call(f, *a, **k):                   # wait out the hub's rate limit
    for _ in range(15):
        try:
            return f(*a, **k)
        except HfHubHTTPError as e:
            if "429" not in str(e):
                raise
            time.sleep(25)
    raise RuntimeError("still rate limited")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def prompt(r):
    return r["question"] + "\n" + "".join(
        f"{l}. {o}\n" for l, o in zip(LETTERS, r["options"])) + "Answer:"


def release(c):
    d = f"data/items/mmlu_pro_versions/{c.commit_id[:8]}"
    os.makedirs(d, exist_ok=True)
    files = [f for f in call(api.list_repo_files, DATA, repo_type="dataset", revision=c.commit_id)
             if f.endswith(".parquet")]
    test, val = [pq.read_table(call(hf_hub_download, DATA, next(f for f in files if k in f),
                                    repo_type="dataset", revision=c.commit_id,
                                    local_dir=d)).to_pylist() for k in ("test", "valid")]
    shots = "".join(prompt(v) + " " + v["answer"] + "\n\n" for v in val[:5])
    parts = [sha(json.dumps(t, indent=2, ensure_ascii=False)) + sha(shots + prompt(t)) + sha(t["answer"])
             for t in test]
    # Runs on several GPUs stored questions interleaved, which changes the hash only.
    prints = {sha("".join(parts[i] for k in range(n) for i in range(k, len(parts), n)))
              for n in (1, 2, 4, 8)}
    return dict(id=c.commit_id[:8], date=str(c.created_at.date()), rows=test, prints=prints,
                shots=sha(shots)[:8])


def runs(r):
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
                out.append(dict(model=r["model"], run=t, fingerprint=j["task_hashes"][TASK],
                                harness=j["git_hash"][:8], dtype=j["config"]["model_dtype"][6:],
                                chat_template=bool(j.get("chat_template")),
                                score=round(100 * j["results"][TASK]["acc,none"], 3),
                                published=float(r["mmlu_pro"]), mb=round(size[f] / 1e6)))
    return r["model"], out


commits = [c for c in call(api.list_repo_commits, DATA, repo_type="dataset")][::-1]
commits = [c for c in commits if str(c.created_at.date()) >= "2024-05-20" and c.title == "Upload dataset"]
models = [r for r in csv.DictReader(open("results/shared_models_weights.csv"))
          if r["weights"] in ("same_commit", "same_weights")
          and r["v1_chat_template"] == r["v2_chat_template"] == "False"]
with ThreadPoolExecutor(6) as a, ThreadPoolExecutor(5) as b:
    rel, got = a.map(release, commits), b.map(runs, models)
    rel, got = list(rel), list(got)

key = lambda t: (t["question"], tuple(t["options"]), t["answer"])
for r in rel:
    r["by"] = {t["question_id"]: key(t) for t in r["rows"]}
of = {}
for r in rel:
    for p in r["prints"]:
        of.setdefault(p, r["id"])       # identical releases share a hash; keep the first

chosen = []
for model, rs in got:
    ok = [x for x in rs if abs(x["score"] - x["published"]) < 0.01]
    if not ok:
        print("no run reproduces", model, [(x["run"][:10], x["score"], x["published"]) for x in rs[-2:]])
        continue
    x = max(ok, key=lambda x: x["run"])
    x["release"] = of.get(x.pop("fingerprint"), "unknown")
    chosen.append(x)
used = Counter(x["release"] for x in chosen)
with open("results/shared_models_runs.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["model", "run", "release", "harness", "dtype", "chat_template",
                           "score", "published", "mb"])
    w.writeheader()
    w.writerows(chosen)

base = next(r for r in rel if r["id"] == BASE)
prev = None
with open("results/mmlu_pro_versions.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["release", "date", "questions", "edited_vs_previous", "answer_text_changed_vs_previous",
                "examples_hash", "models"])
    for r in rel:
        both = [] if prev is None else [q for q in r["by"] if q in prev["by"]]
        gold = lambda k: k[1][LETTERS.index(k[2])].strip() if LETTERS.index(k[2]) < len(k[1]) else None
        w.writerow([r["id"], r["date"], len(r["rows"]), sum(r["by"][q] != prev["by"][q] for q in both),
                    sum(gold(r["by"][q]) != gold(prev["by"][q]) for q in both), r["shots"], used[r["id"]]])
        prev = r
inuse = [r for r in rel if used[r["id"]]]
last = rel[-1]
strip = lambda k: (k[0].strip(), tuple(o.strip() for o in k[1]), k[2])
with open("results/mmlu_pro_question_changes.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["question_id", "source", "edited_during_leaderboard", "edited_later", "answer_changed_now"])
    n = Counter()
    for t in base["rows"]:
        q, k = t["question_id"], key(t)
        during = any(r["by"][q] != k for r in inuse)
        later = strip(last["by"][q]) != strip(k)
        if during or later:
            ans = gold(last["by"][q]) != gold(k)
            w.writerow([q, t["src"], during, later, ans])
            mm = t["src"].startswith("ori_mmlu")
            n.update([("during", mm)] * during + [("later", mm)] * later + [("answer", mm)] * ans)
print(len(chosen), "of", len(models), "models have a run that reproduces the published score")
print("releases used:", dict(used))
print("harness:", dict(Counter(x["harness"] for x in chosen)), "| dtype:", dict(Counter(x["dtype"] for x in chosen)),
      "| chat template:", sum(x["chat_template"] for x in chosen), "| GB:", sum(x["mb"] for x in chosen) / 1e3)
print("edited questions (kind, from MMLU):", dict(n))
