"""List models scored on both MMLU (Open LLM Leaderboard v1) and MMLU-Pro (v2).

Standard library only. Uses the two public `contents` tables, no gated files.
Inputs:  data/meta/ollb_v1_contents.jsonl, data/meta/ollb_v2_contents.jsonl
Output:  results/shared_models_mmlu_pro.csv  one row per matched run pair
Runs are paired on model name; where several exist, a pair with the same
commit is preferred, then the same precision, then no chat template.
"""
import collections, csv, json


def no_template(r):
    return not r["v1_chat_template"] and not r["v2_chat_template"]


def load(p):
    return [json.loads(l) for l in open(p)]


v1 = collections.defaultdict(list)
R1 = load("data/meta/ollb_v1_contents.jsonl")
name1 = "fullname" if "fullname" in R1[0] else "model_name_for_query"
for r in R1:
    if r.get(name1):
        v1[r[name1].lower()].append(r)
pairs = {}
for r in load("data/meta/ollb_v2_contents.jsonl"):
    for q in v1.get((r["fullname"] or "").lower(), []):
        if q.get("MMLU") is None or r["MMLU-PRO Raw"] is None:
            continue
        row = dict(model=r["fullname"], org=r["fullname"].split("/")[0], type=r["Type"],
                   architecture=r["Architecture"], params_b=r["#Params (B)"],
                   v1_sha=q["Model sha"], v2_sha=r["Model sha"],
                   same_sha=q["Model sha"] == r["Model sha"],
                   v1_precision=q["Precision"], v2_precision=r["Precision"],
                   same_precision=q["Precision"] == r["Precision"],
                   v1_chat_template=q["Chat Template"], v2_chat_template=r["Chat Template"], merged=r["Merged"],
                   # v1's own Flagged column is True on every row, so it is not used
                   v2_flagged=bool(r["Flagged"]), base_model=r["Base Model"],
                   hub_date=r["Upload To Hub Date"], v2_date=r["Submission Date"],
                   mmlu=round(q["MMLU"], 3), mmlu_pro=round(100 * r["MMLU-PRO Raw"], 3))
        rank = (row["same_sha"], row["same_precision"], no_template(row))
        k = r["fullname"].lower()
        if k not in pairs or rank > pairs[k][0]:
            pairs[k] = (rank, row)
rows = [p[1] for _, p in sorted(pairs.items())]
with open("results/shared_models_mmlu_pro.csv", "w", newline="") as f:
    w = csv.DictWriter(f, rows[0].keys()); w.writeheader(); w.writerows(rows)

n = lambda f: sum(map(f, rows))
steps = [("scored on both, matched by name", lambda r: True),
         ("+ no chat template on either", lambda r: no_template(r)),
         ("+ same model commit", lambda r: no_template(r) and r["same_sha"]),
         ("+ same precision", lambda r: no_template(r) and r["same_sha"] and r["same_precision"]),
         ("+ MMLU-Pro above 15%", lambda r: no_template(r) and r["same_sha"] and r["same_precision"] and r["mmlu_pro"] > 15)]
for label, f in steps:
    print(f"{label:36s}{n(f):5d} models, {len({r['org'] for r in rows if f(r)}):4d} organisations")
print("PASS: shared model list written")
