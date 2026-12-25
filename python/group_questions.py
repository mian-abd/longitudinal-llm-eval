"""Sort the clean matched questions into groups U, O and P.
U: same options in the same order (ignoring spacing). O: now 10 options. P: the rest.
Output: results/mmlu_pro_groups.csv (IDs only)."""
import csv, glob, json
from collections import Counter
import pyarrow.parquet as pq

mmlu = {f"test:{r['row_idx']}": r for r in map(json.loads, open("data/items/mmlu_test.jsonl"))}
pro = {r["question_id"]: r for r in pq.read_table(
    glob.glob("data/items/mmlu_pro_versions/241199e1/data/test*.parquet")[0]).to_pylist()}
squash = lambda xs: ["".join(x.split()) for x in xs]
out = []
for r in csv.DictReader(open("results/mmlu_pro_item_map.csv")):
    if (r["tier"], r["unique"], r["subject_agrees"], r["edited_during"]) != ("exact", "True", "True", "False"):
        continue
    a, b = mmlu[r["mmlu_id"]]["choices"], pro[int(r["pro_id"])]["options"]
    out.append((r["pro_id"], "U" if squash(a) == squash(b) else "O" if len(b) == 10 else "P"))
with open("results/mmlu_pro_groups.csv", "w", newline="") as f:
    csv.writer(f).writerows([("pro_id", "group"), *out])
print(len(out), dict(Counter(g for _, g in out)))
