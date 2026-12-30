"""Where each MMLU-Pro question comes from (field "src" of the test file). Writes data/derived/mmlu_pro_sources.csv: id, category, src. No question text.

    .venv/bin/python -I python/mmlu_pro_sources.py
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "data/items/mmlu_pro_test.jsonl")) as f, open(os.path.join(ROOT, "data/derived/mmlu_pro_sources.csv"), "w") as g:
    w = csv.writer(g)
    w.writerow(["id", "category", "src"])
    for line in f:
        d = json.loads(line)
        w.writerow([d["question_id"], d["category"], d["src"]])
