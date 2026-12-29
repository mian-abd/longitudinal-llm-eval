# MedCalc-Bench v1.2 against its verified version (test files): which questions changed for a model, and by calculator. Counts only, no text is printed.   .venv/bin/python -I python/medcalc_recount.py
#   Seen by a model: patient note and question. Decides the grade: right answer, lower and upper limit. Neither: explanation, list of values, output type (the maintainers' program grades by the number of the calculator).   Writes results/medcalc_recount.csv (one row for each calculator)
import pandas as pd, unicodedata, re
R = {k: pd.read_csv(f"data/ext/medcalc/{k}/test_data.csv", dtype=str, keep_default_na=False) for k in ("old", "new")}
SEEN, KEY, UNSEEN = ["Patient Note", "Question"], ["Ground Truth Answer", "Lower Limit", "Upper Limit"], ["Ground Truth Explanation", "Relevant Entities"]
a, b = R["old"], R["new"]; assert (a["Row Number"] == b["Row Number"]).all() and a["Row Number"].is_unique
print("questions", len(a), "| same calculator", (a["Calculator ID"] == b["Calculator ID"]).sum(), "| same note ID", (a["Note ID"] == b["Note ID"]).sum(), "| same output type", (a["Output Type"] == b["Output Type"]).sum())
flat = lambda t: re.sub(r"\s+", " ", unicodedata.normalize("NFKC", t)).strip()
def num(t):
    try: return float(t)
    except ValueError: return flat(t)
def same(x, y): x, y = num(x), num(y); return abs(x - y) <= 1e-6 * max(1, abs(x), abs(y)) if isinstance(x, float) and isinstance(y, float) else x == y
D = pd.DataFrame({"calculator": a["Calculator ID"], "category": a["Category"], "type": a["Output Type"]})
for c in SEEN + UNSEEN: D[c] = a[c] != b[c]; D[c + " (not only spaces)"] = [flat(x) != flat(y) for x, y in zip(a[c], b[c])]
for c in KEY: D[c] = a[c] != b[c]; D[c + " (as a number)"] = [not same(x, y) for x, y in zip(a[c], b[c])]
print(D.drop(columns=["calculator", "category", "type"]).sum().to_string())
D["seen"] = D[[c + " (not only spaces)" for c in SEEN]].any(axis=1); D["key"] = D[[c + " (as a number)" for c in KEY]].any(axis=1); D["changed"] = D.seen | D.key; D["touched"] = (a != b).any(axis=1)
T = pd.DataFrame({"c": a["Calculator ID"], "o": a["Question"], "n": b["Question"]})[D["Question"]]; one = [c for c, g in T.groupby("c") if len(g[["o", "n"]].drop_duplicates()) == 1 and len(g) == (a["Calculator ID"] == c).sum()]; D["wording"] = D["Question"] & a["Calculator ID"].isin(one) & ~D["Patient Note (not only spaces)"] & ~D.key
D["case"] = D.wording & (a["Question"].str.lower() == b["Question"].str.lower())
print("the same few words changed in all questions of a calculator:", len(one), "calculators,", D.wording.sum(), "questions with nothing else changed, of these only upper or lower case:", D.case.sum())
print("\ntouched anywhere", D.touched.sum(), "| changed for a model or its grade", D.changed.sum(), ": seen only", (D.seen & ~D.key).sum(), ", key only", (D.key & ~D.seen).sum(), ", both", (D.seen & D.key).sum())
# would the old right answer still be right, and the new one have been? (numbers only)
f = pd.DataFrame({k + c: pd.to_numeric(R[k][c], errors="coerce") for k in R for c in KEY}); n = f.notna().all(axis=1)
out = lambda v, k: ~((f[v + KEY[0]] >= f[k + KEY[1]]) & (f[v + KEY[0]] <= f[k + KEY[2]])); print("key changed, numbers:", (D.key & n).sum(), "| of these the old right answer is outside the new limits:", (D.key & n & out("old", "new")).sum(), "| key changed, dates and texts:", (D.key & ~n).sum())
G = D.groupby(["calculator", "category", "type"]).agg(questions=("changed", "size"), touched=("touched", "sum"), changed=("changed", "sum"), seen=("seen", "sum"), key=("key", "sum"), wording_only=("wording", "sum")).reset_index().sort_values("changed", ascending=False); G["calculator"] = G.calculator.astype(int)
s = G.changed; print("\ncalculators", len(G), "| with a changed question", (s > 0).sum(), "| effective groups (n^2 / sum of squares)", round(s.sum() ** 2 / (s ** 2).sum(), 1), "| the largest five hold", int(s.head(5).sum()), "of", int(s.sum())); print(G.head(20).to_string(index=False)); s = s - G.wording_only; print("without the reworded ones:", int(s.sum()), "questions,", (s > 0).sum(), "calculators, effective groups", round(s.sum() ** 2 / (s ** 2).sum(), 1)); print(G.groupby("category")[["questions", "touched", "changed"]].sum().to_string())
G.to_csv("results/medcalc_recount.csv", index=False)
