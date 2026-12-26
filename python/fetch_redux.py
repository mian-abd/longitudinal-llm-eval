"""Get MMLU-Redux 2.0 (CC BY 4.0) and match it to the MMLU test questions we hold.

Usage: .venv/bin/python -I python/fetch_redux.py
Reads the 57 subject files at one fixed commit. Matching is on the question and its
four options in order, within subject, spaces ignored; twins are taken one each.
Output: data/items/redux/redux.jsonl   (question text, not in Git)
        results/redux_map.csv          row_idx, subject, error_type, mmlu_key, redux_key, use
`use`: same = marked correct and key unchanged; rekeyed = key corrected to one single
option; "" = left out (unclear, no answer, several answers, or not matched).
"""
import csv, json, os, re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

import pyarrow as pa
from huggingface_hub import hf_hub_download

REPO, SHA = "edinburgh-dawg/mmlu-redux-2.0", "372ea425445d51e1ba1188c56e5e893f8138621f"
mmlu = [json.loads(l) for l in open("data/items/mmlu_test.jsonl")]
subjects = sorted({r["subject"] for r in mmlu})


def get(s):
    p = hf_hub_download(REPO, f"{s}/data-00000-of-00001.arrow", repo_type="dataset",
                        revision=SHA, local_dir="data/items/redux/raw")
    return [dict(subject=s, **r) for r in pa.ipc.open_stream(p).read_all().to_pylist()]


with ThreadPoolExecutor(6) as ex:
    rows = [r for rs in ex.map(get, subjects) for r in rs]
with open("data/items/redux/redux.jsonl", "w") as f:
    f.writelines(json.dumps(r) + "\n" for r in rows)

squash = lambda s: "".join(str(s).split())
key = lambda s, r: (s, squash(r["question"]), tuple(squash(c) for c in r["choices"]))
want = defaultdict(list)
for m in mmlu:
    want[key(m["subject"], m)].append(m)
out, state = [], Counter()
for r in rows:
    c = want.get(key(r["subject"], r)) or []
    if not c:
        state["not matched"] += 1
        continue
    same = [m for m in c if m["answer"] == r["answer"]]
    m = (same or c)[0]
    c.remove(m)
    state["matched"] += 1
    state["MMLU key differs from ours"] += m["answer"] != r["answer"]
    out.append([m["row_idx"], r["subject"], r["error_type"], m["answer"], r["answer"], r["correct_answer"]])
print(len(rows), dict(state), f"matched {100 * state['matched'] / len(rows):.1f}%",
      "G10", "PASS" if state["matched"] >= .95 * len(rows) else "FAIL")
print(Counter(r["error_type"] for r in rows))


def single(v):                         # one option as a letter, or a digit counting from 0
    v = re.sub(r"\.0$", "", str(v).strip())
    return "ABCD".index(v) if re.fullmatch("[ABCD]", v) else int(v) if re.fullmatch("[0-3]", v) else None


table = []
for row, subject, kind, old, _, fix in sorted(out):
    new = single(fix)
    use = "same" if kind == "ok" else "rekeyed" if kind == "wrong_groundtruth" and new not in (None, old) else ""
    table.append([row, subject, kind, "ABCD"[old], "ABCD"[old if use == "same" else new] if use else "", use])
with open("results/redux_map.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["row_idx", "subject", "error_type", "mmlu_key", "redux_key", "use"])
    w.writerows(table)
print(Counter(t[5] or "left out" for t in table))
