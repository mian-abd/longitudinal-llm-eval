"""Fetch both tests for a list of models, a few at a time. Safe to rerun: finished
models are skipped. Usage: .venv/bin/python python/fetch_models.py LIST.csv [workers]
LIST.csv needs a `model` column: results/pilot_models.csv for the pilot, or
results/shared_models_mmlu_runs.csv for all usable models (rows with state `match`),
strongest models first. Messages go to data/runs/fetch.log.
"""
import csv, glob, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

JOBS = {"mmlu": "python/fetch_v1_mmlu.py", "mmlu_pro": "python/fetch_v2_mmlu_pro.py"}
lock, log = threading.Lock(), open("data/runs/fetch.log", "a", buffering=1)


def fetch(job):
    test, model = job
    out = f"data/runs/{test}/{glob.escape(model.replace('/', '__'))}__*.csv.gz"
    if glob.glob(out):
        return True
    for attempt in range(4):
        p = subprocess.run([sys.executable, JOBS[test], model], capture_output=True, text=True)
        text = p.stdout + p.stderr
        ok = p.returncode == 0 and "PASS" in p.stdout
        if ok or "429" not in text and "Timeout" not in text and "ConnectionError" not in text:
            break
        time.sleep(60)
    keep = [l for l in p.stdout.splitlines() if l.strip()] + ([] if ok else p.stderr.splitlines()[-3:])
    with lock:
        print("OK  " if ok else "FAIL", test, model, "|", " / ".join(keep), file=log)
    return ok


rows = [r for r in csv.DictReader(open(sys.argv[1])) if r.get("state", "match") == "match"]
rows.sort(key=lambda r: -float(r.get("published", 0)))
models = [r["model"] for r in rows]
jobs = [(t, m) for m in models for t in JOBS]
with ThreadPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 5) as ex:
    done = list(ex.map(fetch, jobs))
print(sum(done), "of", len(jobs), "fetched;", "failed:", [j for j, d in zip(jobs, done) if not d])
