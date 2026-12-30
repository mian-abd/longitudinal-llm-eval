"""The 57 subjects of MMLU, by number of the question as in our store. Reads data/items/mmlu_test.jsonl, writes data/derived/mmlu_subjects.csv (id, subject)."""
import csv
import json

rows = [json.loads(line) for line in open("data/items/mmlu_test.jsonl", encoding="utf-8")]
rows.sort(key=lambda r: r["row_idx"])
subject = [r.get("subject") or r["row"]["subject"] for r in rows]
assert len(rows) == 14042 and [r["row_idx"] for r in rows] == list(range(14042)) and len(set(subject)) == 57
with open("data/derived/mmlu_subjects.csv", "w", newline="") as f:
    csv.writer(f).writerows([("id", "subject"), *((i + 1, s) for i, s in enumerate(subject))])
print("written", len(rows))
