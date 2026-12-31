"""For a rerun by somebody else: the table for the HellaSwag test, checked by its content.

    .venv/bin/python -I python/hellaswag_table.py

python/hellaswag_store.py (frozen) compares the packed files with ours byte by byte. Another computer or another
version of pyarrow can pack the same verdicts differently, and then it stops with "file changed". This program
builds the same table from the files that python/hellaswag_store.py fetch has written and compares the content.
Rules: notes/rules_hellaswag.md. Steps: notes/check_it_yourself.md.
"""
import hashlib
import importlib.util
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("store", os.path.join(HERE, "hellaswag_store.py"))
store = importlib.util.module_from_spec(spec)
spec.loader.exec_module(store)
OURS = "c968eb463b1456c4eefbc8b9eac6cbc74fdea4a22494ce3f407f9f1dd43521fb"      # sha256 of the table behind the published result, unpacked

ids = pd.read_csv(os.path.join(store.ROOT, "results", "hellaswag_questions.csv")).id
used = pd.read_csv(os.path.join(store.ROOT, "results", "hellaswag_checksums.csv"), keep_default_na=False)
used = used[(used.state == "ok") & (used.same_as == "")].model
missing = [x for x in used if not os.path.exists(store.local(x))]
if missing:
    raise SystemExit("not fetched yet: %d models, for example %s" % (len(missing), missing[0]))
parts = []
for x in used:
    t = store.verdicts(x)[0]
    if len(t) != store.N or not t.right.isin([0, 1]).all() or not t.plain.isin([0, 1]).all():
        raise SystemExit("not 10,042 verdicts of 0 or 1: " + x)
    parts.append(pd.DataFrame({"model": x, "id": ids, "right": t.right.astype(int).to_numpy(), "plain": t.plain.astype(int).to_numpy()}))
text = pd.concat(parts).to_csv(index=False).encode()
same = hashlib.sha256(text).hexdigest() == OURS
os.makedirs(store.OUT, exist_ok=True)
pd.concat(parts).to_csv(os.path.join(store.OUT, "real.csv.gz"), index=False)
print("written: %d models, %d questions; content %s" % (len(parts), store.N, "the same as ours" if same else "NOT the same as ours: please tell us"))
