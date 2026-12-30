"""MMBench after the opening: the verdicts of InternVL2_5-78B again, with the key of the other files (its own files have none for the test part),
and then the frozen program, unchanged, in a copy of the repository's files. The verdict of the test stays the one of 30 December 2026, 04:05.

    .venv/bin/python -I python/mmbench_corrected.py        3 minutes
Writes results/mmbench_corrected_{numbers,groups,control}.csv and results/mmbench_corrected_verdict.txt
"""
import importlib.util
import os
import shutil
import subprocess
import tempfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
s = importlib.util.spec_from_file_location("mmbench_store", os.path.join(ROOT, "python", "mmbench_store.py"))
store = importlib.util.module_from_spec(s)
s.loader.exec_module(store)
FAULTY, DONOR = "InternVL2_5-78B", ("InternVL2_5-78B-MPO", "InternVL2_5-38B-MPO")
plain = store.sheet


def mended(model, lang, version, columns):
    d = plain(model, lang, version, columns)
    if model == FAULTY and "answer" in d:
        keys = [plain(m, lang, version, ["index", "answer"]).set_index("index").answer.astype(str).str.strip() for m in DONOR]
        assert keys[0].sort_index().equals(keys[1].sort_index()) and (keys[0] != "").all()
        own = d.answer.astype(str).str.strip()
        new = d["index"].map(keys[0])
        assert new.notna().all() and (own[own != ""] == new[own != ""]).all()      # where the file has a key, it is the same one
        d["answer"] = new
    return d


store.sheet = mended
work = tempfile.mkdtemp()
for f in ("R/mmbench.R", "R/single_model_miss.R", "notes/rules_mmbench.md", "python/mmbench_store.py", "python/mmbench_blind.py", "python/mmbench_page.py",
          *("results/mmbench_%s.csv" % x for x in ("questions", "replies", "models", "checksums"))):
    os.makedirs(os.path.dirname(os.path.join(work, f)), exist_ok=True)
    shutil.copy(os.path.join(ROOT, f), os.path.join(work, f))
os.makedirs(os.path.join(work, "data/derived/mmbench"))
for lang in ("EN", "CN"):
    t = pd.read_csv(os.path.join(store.OUT, "real_%s.csv.gz" % lang))
    n = pd.concat([store.verdicts((FAULTY, lang, v)) for v in ("old", "new")])[list(t.columns)]
    o = t[t.model == FAULTY].merge(n, on=["model", "id", "version"], suffixes=("_was", "_is"))
    assert len(o) == len(n) == (t.model == FAULTY).sum() and (o.lost_was == o.lost_is).all()
    print(lang, "verdicts of", FAULTY, "changed:", int((o.right_was != o.right_is).sum()), "of", len(o))
    pd.concat([t[t.model != FAULTY], n]).to_csv(os.path.join(work, "data/derived/mmbench/real_%s.csv.gz" % lang), index=False)
if os.path.exists(os.path.join(ROOT, "renv/library")):
    lib = subprocess.run(["Rscript", "-e", "cat(.libPaths(), sep=':')"], cwd=ROOT, capture_output=True, text=True).stdout.strip().splitlines()[-1]
else:
    lib = ""
r = subprocess.run(["Rscript", "R/mmbench.R", "real"], cwd=work, env={**os.environ, "R_LIBS": lib}, capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-500:])
for f in ("numbers.csv", "groups.csv", "control.csv", "verdict.txt"):
    shutil.copy(os.path.join(work, "results", "mmbench_" + f), os.path.join(ROOT, "results", "mmbench_corrected_" + f))
shutil.rmtree(work)
