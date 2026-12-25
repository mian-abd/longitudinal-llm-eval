"""Find where each original MMLU option sits in the MMLU-Pro version of a question.
Output: results/mmlu_pro_option_positions.csv: pro_id and positions p1..p4 (1 = A) of the
four original options, only for questions where all four are present exactly once."""
import csv, glob, json, re, unicodedata
import pyarrow.parquet as pq


def norm(s):
    s = unicodedata.normalize("NFKC", str(s)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip() or re.sub(r"\s+", "", s)


exact = lambda s: "".join(str(s).split())
mmlu = {f"test:{r['row_idx']}": r for r in map(json.loads, open("data/items/mmlu_test.jsonl"))}
pro = {r["question_id"]: r for r in pq.read_table(
    glob.glob("data/items/mmlu_pro_versions/241199e1/data/test*.parquet")[0]).to_pylist()}
grp = {r["pro_id"]: r["group"] for r in csv.DictReader(open("results/mmlu_pro_groups.csv"))}
out, lost = [], 0
for r in csv.DictReader(open("results/mmlu_pro_item_map.csv")):
    if r["pro_id"] not in grp:
        continue
    a, p = mmlu[r["mmlu_id"]], pro[int(r["pro_id"])]
    for f in (exact, norm):              # exact text first, then ignoring punctuation and case
        old, new = [f(c) for c in a["choices"]], [f(o) for o in p["options"]]
        if len(set(old)) == 4 and all(new.count(o) == 1 for o in old):
            pos = [new.index(o) for o in old]
            assert pos[a["answer"]] == p["answer_index"], r["pro_id"]
            out.append([r["pro_id"], *(i + 1 for i in pos)])
            break
    else:
        lost += 1
with open("results/mmlu_pro_option_positions.csv", "w", newline="") as f:
    csv.writer(f).writerows([["pro_id", "p1", "p2", "p3", "p4"], *out])
print(len(out), "questions with all four original options;", lost, "without")
