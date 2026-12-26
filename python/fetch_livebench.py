"""Fetch LiveBench's public judgments and question lists (Hugging Face, livebench/*) at pinned revisions.
Writes data/livebench/judgments.parquet and questions.csv (IDs, tasks and dates only, no question text), with checksums printed."""
import csv, hashlib, os, sys
import pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download

OUT, api = "data/livebench", HfApi()
SETS = ["language", "instruction_following", "coding", "math", "reasoning", "data_analysis"]


def files(name):
    i = api.dataset_info("livebench/" + name)
    return i.sha, [s.rfilename for s in i.siblings if s.rfilename.endswith(".parquet")]


def main():
    os.makedirs(OUT + "/raw", exist_ok=True)
    rows = []
    for s in ["model_judgment"] + SETS:
        sha, fs = files(s)
        for f in fs:
            p = hf_hub_download("livebench/" + s, f, repo_type="dataset", revision=sha, local_dir=f"{OUT}/raw/{s}")
            print(s, sha, f, os.path.getsize(p), hashlib.sha256(open(p, "rb").read()).hexdigest())
            if s == "model_judgment":
                os.replace(p, OUT + "/judgments.parquet"); continue
            t = pq.read_table(p); keep = [c for c in ("question_id", "category", "task", "subtask", "livebench_release_date", "livebench_removal_date") if c in t.column_names]
            rows += [dict(r, set=s) for r in t.select(keep).to_pylist()]
    with open(OUT + "/questions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, ["question_id", "set", "category", "task", "subtask", "livebench_release_date", "livebench_removal_date"]); w.writeheader(); w.writerows(rows)
    print(len(rows), "questions")


if __name__ == "__main__":
    sys.exit(main())
