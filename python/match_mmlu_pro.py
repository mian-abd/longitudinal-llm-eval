"""Match MMLU-Pro questions that came from MMLU back to their MMLU originals.

Go/no-go check for the MMLU -> MMLU-Pro pair. Standard library only.
Inputs:  data/items/{mmlu_test,mmlu_validation,mmlu_dev}.jsonl
         data/items/mmlu_pro_versions/241199e1/  the June 2024 release, which the
         leaderboard used first, and results/mmlu_pro_question_changes.csv
         (run check_mmlu_pro_versions.py before this)
Outputs: results/mmlu_pro_item_map.csv      one row per MMLU-derived Pro item
         results/mmlu_pro_match_summary.csv counts by match type

`edited_during`: the question changed while the leaderboard was running, so models
saw different versions of it. `answer_fixed`: the authors later changed its answer.
`clean` leaves out the first kind.

Matching is on text, never on position or ID. Tiers, first hit wins:
  exact       same normalised question, same correct answer text
  answer_diff same normalised question and shared options, answer text differs
  fuzzy       same correct answer or shared options, question similarity >= 0.90
  none        nothing acceptable
A match is `unique` only if one MMLU item ties for best.
"""
import collections, csv, difflib, glob, json, re, unicodedata

import pyarrow.parquet as pq

D = "data/items/"


def load(name):
    return [json.loads(l) for l in open(f"{D}{name}.jsonl")]


def norm(s):
    s = unicodedata.normalize("NFKC", str(s)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip() or re.sub(r"\s+", "", s)


mmlu = []
for split in ("test", "validation", "dev"):
    for r in load(f"mmlu_{split}"):
        ch = [norm(c) for c in r["choices"]]
        mmlu.append(dict(id=f"{split}:{r['row_idx']}", split=split, subject=r["subject"],
                         q=norm(r["question"]), ch=ch, ans=ch[r["answer"]]))
by_q = collections.defaultdict(list)
for m in mmlu:
    by_q[m["q"]].append(m)
grams = collections.defaultdict(set)          # word -> MMLU indices
for i, m in enumerate(mmlu):
    for w in set(m["q"].split()):
        grams[w].add(i)

pro = pq.read_table(glob.glob(D + "mmlu_pro_versions/241199e1/data/test*.parquet")[0]).to_pylist()
changes = {int(r["question_id"]): r for r in csv.DictReader(open("results/mmlu_pro_question_changes.csv"))}
flag = lambda q, k: changes.get(q, {}).get(k) == "True"

out = []
for row, p in enumerate(pro):
    if not p["src"].startswith("ori_mmlu"):
        continue
    subj = p["src"].replace("ori_mmlu-", "")
    q, opts = norm(p["question"]), [norm(o) for o in p["options"]]
    ans = opts[p["answer_index"]]

    def score(m):                              # answer, options kept, subject, test split
        return (m["ans"] == ans, sum(c in opts for c in m["ch"]),
                m["subject"] == subj, m["split"] == "test")

    tier, cand = "none", []
    if q in by_q:
        best = max(map(score, by_q[q]))
        cand = [m for m in by_q[q] if score(m) == best]
        tier = "exact" if best[0] else ("answer_diff" if best[1] >= 2 else "none")
    if tier == "none":
        words = sorted(set(q.split()), key=lambda w: len(grams.get(w, ())))[:6]
        pool = collections.Counter(i for w in words for i in grams.get(w, ()))
        scored = []
        for i, _ in pool.most_common(40):
            m = mmlu[i]
            s = difflib.SequenceMatcher(None, q, m["q"], autojunk=False).ratio()
            if s >= 0.90 and (m["ans"] == ans or score(m)[1] >= 2):
                scored.append((s, m))
        if scored:
            top = max(s for s, _ in scored)
            cand, tier = [m for s, m in scored if s == top], "fuzzy"
        else:
            cand = []
    m = cand[0] if cand else None
    out.append(dict(pro_id=p["question_id"], pro_row=row, category=p["category"],
                    src_subject=subj, tier=tier, unique=len(cand) == 1,
                    mmlu_id=m["id"] if m else "", mmlu_split=m["split"] if m else "",
                    subject_agrees=bool(m) and m["subject"] == subj,
                    n_options=len(opts), kept_options=score(m)[1] if m else "",
                    answer_same=bool(m) and m["ans"] == ans,
                    edited_during=flag(p["question_id"], "edited_during_leaderboard"),
                    answer_fixed=flag(p["question_id"], "answer_changed_now")))

with open("results/mmlu_pro_item_map.csv", "w", newline="") as f:
    w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
n = len(out)
exact = [r for r in out if r["tier"] == "exact" and r["unique"] and r["subject_agrees"]]
clean = [r for r in exact if not r["edited_during"]]
used = collections.Counter(r["mmlu_id"] for r in clean)
rows = [("mmlu_derived_items", n)]
rows += sorted(("tier_" + k, v) for k, v in collections.Counter(r["tier"] for r in out).items())
rows += [("exact_unique_subject_agrees", len(exact)),
         ("clean_also_not_edited_during", len(clean)),
         ("clean_answer_fixed_later", sum(r["answer_fixed"] for r in clean)),
         ("clean_in_mmlu_test_split", sum(r["mmlu_split"] == "test" for r in clean)),
         ("clean_mmlu_item_used_twice", sum(v > 1 for v in used.values())),
         ("clean_4_options", sum(r["n_options"] == 4 for r in clean)),
         ("clean_10_options", sum(r["n_options"] == 10 for r in clean)),
         ("clean_all_4_original_options_kept", sum(r["kept_options"] == 4 for r in clean))]
with open("results/mmlu_pro_match_summary.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["quantity", "n"]); w.writerows(rows)
for k, v in rows:
    print(f"{k:40s}{v:7d}  {v / n:6.1%}")
print("options:", sorted(collections.Counter(r["n_options"] for r in clean).items()))
print("PASS: matching finished")
