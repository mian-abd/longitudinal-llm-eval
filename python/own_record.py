# Record of changes for the three revisions we may run ourselves (notes/design_v6.md, section 6d): a label per question from the two public files. Counts only, no question text is written.
#   .venv/bin/python -I python/own_record.py data/ext/own data/derived/own      Output: BENCHMARK_record.csv (part, old and new position or ID, label, similarity, answers: one or several)
import sys, os, re, json, collections
from difflib import SequenceMatcher
import pandas as pd
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); W = lambda s: re.sub(r"\s+", " ", s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)).strip(); Z = lambda s: re.sub(r"\s+", "", str(s)); lines = lambda f: [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
def by_id(name, part, A, B, prompt, key, kind=lambda x: ""):                                                                                         # same ID in both files
    R = [(part, i, i if i in B else "", "removed" if i not in B else "prompt" if prompt(A[i], 0) != prompt(B[i], 1) else "key" if key(A[i], 0) != key(B[i], 1) else "identical", 1.0, kind(A[i])) for i in A]
    return R + [(part, "", i, "added", 0.0, kind(B[i])) for i in B if i not in A]
def by_text(part, A, B, limit, kind):                                                                                                                # no IDs: one to one on the text, exact first, then the most similar pair above a limit
    t = lambda x: Z(x["passage"]) + "|" + Z(x["question"]) + "|" + Z(x["options"]); a, b = [t(x) for x in A], [t(x) for x in B]; free = collections.defaultdict(list); M = {}
    for j, s in enumerate(b): free[s].append(j)
    for i, s in enumerate(a):
        if free[s]: M[i] = (free[s].pop(0), 1.0)
    left = [i for i in range(len(a)) if i not in M]; lb = sorted(set(range(len(b))) - {j for j, _ in M.values()}); P = []
    for j in lb:
        m = SequenceMatcher(None, "", b[j], autojunk=False)
        for i in left:
            m.set_seq1(a[i])
            if m.real_quick_ratio() >= limit and m.quick_ratio() >= limit and (r := m.ratio()) >= limit: P.append((r, i, j))
    used = set()
    for r, i, j in sorted(P, reverse=True):
        if i not in M and j not in used: M[i] = (j, r); used.add(j)
    lab = lambda x: sorted(x["label"]) if isinstance(x["label"], list) else [x["label"]]; R = [(part, i, M[i][0], "prompt" if a[i] != b[M[i][0]] else "key" if lab(A[i]) != lab(B[M[i][0]]) else "identical", round(M[i][1], 3), kind(A[i])) if i in M else (part, i, "", "removed", 0.0, kind(A[i])) for i in range(len(a))]
    hit = {j for j, _ in M.values()}; return R + [(part, "", j, "added", 0.0, kind(B[j])) for j in range(len(b)) if j not in hit]
def save(name, R): D = pd.DataFrame(R, columns=["part", "old", "new", "label", "similarity", "answers"]); D.to_csv(f"{out}/{name}_record.csv", index=False); print(name, "old", (D.label != "added").sum(), "new", (D.label != "removed").sum(), D.label.value_counts().to_dict()); print(D.groupby(["part", "answers", "label"]).size().unstack(fill_value=0).to_string())
o = pd.read_parquet(f"{src}/bird/old_mpx.parquet").to_dict("records"); n = json.load(open(f"{src}/bird/new.json"))
save("bird", by_id("bird", "dev", {int(x["question_id"]): x for x in o}, {int(x["question_id"]): x for x in n}, lambda x, v: (x["db_id"], W(x["question"]), W(x["evidence"] or "")), lambda x, v: W(x["SQL"]).rstrip("; ")))   # BIRD is graded by running the query: the final label "key" needs the databases, so that queries written differently with the same result count as identical
o = {x["task_id"]: x for x in lines(f"{src}/mbpp/old.jsonl")}; n = {x["task_id"]: x for x in json.load(open(f"{src}/mbpp/new.json"))}
save("mbpp", by_id("mbpp", "all", o, n, lambda x, v: (W(x["prompt" if v else "text"]), [W(t) for t in x["test_list"]]), lambda x, v: 0, lambda x: "test split" if 11 <= x["task_id"] <= 510 else "other"))
several = lambda x: "several" if isinstance(x["label"], list) and len(x["label"]) != 1 else "one"
for lim in (.8, .6):
    R = [r for f in ("gaokao-biology", "gaokao-chemistry", "gaokao-physics", "jec-qa-kd", "jec-qa-ca") for r in by_text(f, lines(f"{src}/agi/v1/{f}.jsonl"), lines(f"{src}/agi/v1_1/{f}.jsonl"), lim, several)]; print("similarity limit", lim); save("agieval", R)
