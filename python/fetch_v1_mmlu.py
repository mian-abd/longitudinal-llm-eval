"""Get one model's MMLU answers from the first Open LLM Leaderboard archive.

Usage: .venv/bin/python python/fetch_v1_mmlu.py ORG/MODEL [--all-runs]

Downloads the 57 subject files of a run, keeps only scores, deletes the raw
files. The archive stores questions in a shuffled order, so each prompt is
matched to its question by text (question, options and their order), within
subject. Every question must be matched exactly once.
Output: data/runs/mmlu/ORG__MODEL__RUN.csv.gz with one row per MMLU test
question: row_idx, subject, correct, pred, shots, truncated, lp_A..lp_D. `shots` is
how many examples the prompt holds; `truncated` is how many tokens were cut to fit it. Runs
before November 2023 use a flatter file layout with the same content.
Without --all-runs, runs are tried newest first until one reproduces the published
score in results/shared_models_mmlu_pro.csv (within 0.01 points). This matters:
the same model was often run at several precisions. The score is the mean over
subjects, which is what the leaderboard published.
"""
import csv, gzip, json, os, shutil, sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import pyarrow.parquet as pq
from huggingface_hub import HfApi, hf_hub_download

LETTERS = "ABCD"


def expected():
    by = defaultdict(list)
    for line in open("data/items/mmlu_test.jsonl"):
        r = json.loads(line)
        by[r["subject"]].append(r)
    return by


def tail(r):
    q = r["question"].strip()
    return q + "".join(f"\n{l}. {c}" for l, c in zip(LETTERS, r["choices"])) + "\nAnswer:"


def cut(x):                     # stored as a number, a list per option, or that list as text
    x = json.loads(x) if isinstance(x, str) else x
    return int(max(x, default=0) if isinstance(x, list) else x)


def squash(s):
    return "".join(s.split())


def main(model, all_runs):
    repo = "open-llm-leaderboard-old/details_" + model.replace("/", "__")
    files = [f for f in HfApi().list_repo_files(repo, repo_type="dataset")
             if "hendrycksTest-" in f and f.endswith(".parquet")]
    runs = defaultdict(list)
    for f in files:
        runs[f.split("/")[0]].append(f)
    full = sorted(r for r, fs in runs.items() if len(fs) == 57)
    if not full:
        sys.exit(f"FAIL: no complete MMLU run for {model}")
    published = {r["model"].lower(): float(r["mmlu"])
                 for r in csv.DictReader(open("results/shared_models_mmlu_pro.csv"))}
    target, found = published[model.lower()], False
    items = expected()
    os.makedirs("data/runs/mmlu", exist_ok=True)
    for run in full[::-1]:
        raw = f"data/runs/raw_v1/{model.replace('/', '__')}/{run}"
        with ThreadPoolExecutor(6) as ex:
            paths = list(ex.map(lambda f: hf_hub_download(repo, f, repo_type="dataset",
                                                          local_dir=raw), runs[run]))
        out, subject_acc, text_bad, key_bad, ties, head_bad = [], [], 0, 0, 0, 0
        for f, p in zip(runs[run], paths):
            subject = f.split("hendrycksTest-")[1].split("|")[0]
            cols = ["example", "predictions", "full_prompt", "truncated"]
            cols.append("metrics" if "metrics" in pq.read_schema(p).names else "acc")
            t = pq.read_table(p, columns=cols).to_pylist()
            for a in t:
                a["acc"] = int(float(a["metrics"]["acc"] if "metrics" in a else a["acc"]))
            want = defaultdict(list)               # last 40 characters -> candidates
            for w in items[subject]:
                k = squash(tail(w))
                want[k[-40:]].append((k, w))
            assert len(t) == len(items[subject]), (subject, len(t))
            for a in t:
                e = squash(a["example"])
                c = [x for x in want[e[-40:]] if e.endswith(x[0])]
                if not c:
                    text_bad += 1
                    continue
                best = max(c, key=lambda x: len(x[0]))   # identical twins: take one each
                want[e[-40:]].remove(best)
                w = best[1]
                lp = a["predictions"]             # some 2023 runs store numbers as text
                lp = [float(x) for x in (json.loads(lp) if isinstance(lp, str) else lp)]
                pred, ok = max(range(4), key=lambda i: lp[i]), a["acc"]
                tied = lp.count(max(lp)) > 1
                ties += tied
                key_bad += not tied and ok != (pred == w["answer"])
                n = a["full_prompt"].count("\nAnswer:") - 1
                head = "The following are multiple choice questions (with answers) about " + subject.replace("_", " ")
                head_bad += not a["full_prompt"].lstrip().startswith(head)
                out.append([w["row_idx"], subject, ok, LETTERS[pred], n, cut(a["truncated"]), *lp])
            subject_acc.append(sum(a["acc"] for a in t) / len(t))
        print(f"{model} {run}: score {100 * sum(subject_acc) / 57:.3f}, text mismatches "
              f"{text_bad}, answer-key mismatches {key_bad}, tied top options {ties}, "
              f"no subject line {head_bad}, fewer than 5 examples {sum(o[4] < 5 for o in out)}, "
              f"truncated {sum(o[5] > 0 for o in out)}")
        assert text_bad == 0 and key_bad == 0, "archive does not line up with our questions"
        score = 100 * sum(subject_acc) / 57
        shutil.rmtree(raw)
        match = abs(score - target) < 0.01
        found |= match
        if not (match or all_runs):
            print(f"  skipped: published score is {target:.3f}")
            continue
        out.sort()
        assert [r[0] for r in out] == list(range(14042))
        dest = f"data/runs/mmlu/{model.replace('/', '__')}__{run}.csv.gz"
        with gzip.open(dest, "wt", newline="") as g:
            w = csv.writer(g)
            w.writerow(["row_idx", "subject", "correct", "pred", "shots", "truncated", *("lp_" + l for l in LETTERS)])
            w.writerows(out)
        if match and not all_runs:
            break
    print("PASS" if found else f"FAIL: no run reproduces the published {target:.3f}")


if __name__ == "__main__":
    main(sys.argv[1], "--all-runs" in sys.argv)
