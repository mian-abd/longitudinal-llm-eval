# The two held-out cases of notes/design_v6.md section 6c, single-turn part of the function-calling leaderboard. Prints counts only, never a score.
#   .venv/bin/python python/bfcl_sets.py        Output in data/derived/bfcl: CASE_questions.csv, CASE_models.csv, CASE_old.csv.gz, CASE_new.csv.gz; CASEx_...: the same models with the executable entries added
import os, re, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from bfcl_record import load, compare, norm
D, F = "data/derived/bfcl", "data/ext/bfcl/files"; CASES = {"B1": ("2024-10-04", "c834e57", "2024-10-21", "1fe2cde"), "B2": ("2024-10-21", "1fe2cde", "2024-12-06", "d7e52e5")}   # the run of 4 October used f09f7a2 or later; the question files are those of c834e57
OUT = re.compile(r"^(multi_turn.*|exec_.*|rest|live_relevance)$"); OUTX = re.compile(r"^(multi_turn.*|live_relevance)$")   # left out by their files alone, see the design
# Handlers whose code hands the model the shared prompt, for models without a recorded prompt length (read in the code of the versions above). FC: function-calling handler, new on 21 October.
SHARED = re.compile(r"^(Qwen_|google_gemma|openbmb_MiniCPM3-4B$|Team-ACE_ToolACE|Salesforce_xLAM|meta-llama_.*Instruct$)"); NEW_HANDLER = {"B1": re.compile(r"^meta-llama_Llama-3.1.*-FC$"), "B2": re.compile(r"^$")}
# How replies are read. B1: the reader shared by these models changed (column reread). B2: a library upgrade changed how Gemini function calls arrive (whole numbers as 5.0, then as 5).
READER = re.compile(r"^(gpt|o1|gemini|meta-llama_.*Instruct$|Qwen_|google_gemma|Team-ACE|openbmb)(?!.*-FC$)"); READ_ANEW = {"B1": re.compile(r"^$"), "B2": re.compile(r"^gemini.*-FC$")}
FAMILY = [("openai", r"^(gpt|o1)"), ("anthropic", r"^claude"), ("gemini", r"^gemini"), ("gemma", r"^google_gemma"), ("mistral", r"^(mistral|open-mi)|Hermes-2-Pro-Mistral|xLAM-(7b-r|8x)"), ("llama", r"^meta-llama|Hermes.*Llama|ToolACE|functionary|Raven"),
          ("qwen", r"^Qwen|Hammer"), ("deepseek", r"xLAM-\d+b-fc-r|gorilla"), ("cohere", r"^command"), ("databricks", r"dbrx"), ("ibm", r"granite"), ("minicpm", r"MiniCPM"), ("bitagent", r"BitAgent")]
fam = lambda m: next((f for f, p in FAMILY if re.search(p, m)), None)
def cluster(i): p = re.match(r"(live_\w+?)_\d+-(\d+)-\d+$", i); return p.group(1) + ":" + p.group(2) if p else i   # live entries that share one tool description stay together
def edit_groups(r, X, Y):                                                                                            # entries that met the same edit stay together too: the group of the edited tool that most entries share (no chains); all Java and JavaScript entries met one rewording
    N = {norm(i): i for i in Y}; E = {}
    for i, cat, c in r.loc[r.change == "prompt", ["id", "category", "cluster"]].values:
        ta, tb = ({f["name"]: f for f in q.get("function", [])} for q in (X[i][0], Y[N[norm(i)]][0])); E[i] = (c, {"reworded java and javascript"} if cat in ("java", "javascript") else {n for n in set(ta) | set(tb) if ta.get(n) != tb.get(n)})
    n = collections.Counter(e for _, S in E.values() for e in S); best = {}
    for c, S in E.values():
        for e in S: best[c] = max(best.get(c, e), e, key=lambda t: (n[t], t))
    return r.cluster.map(lambda c: "edit:" + best[c] if c in best else c), len(n)
for case, (d0, v0, d1, v1) in CASES.items():
    X, Y = load(f"{F}/{v0}"), load(f"{F}/{v1}"); full = pd.DataFrame(compare(X, Y), columns=["id", "category", "change"]); full["cluster"] = full.id.map(cluster); full = full[~full.category.str.match(OUTX)].sort_values(["category", "id"]).reset_index(drop=True)
    full["cluster"], edits = edit_groups(full, X[0], Y[0]); AA, BB = (pd.read_csv(f"{D}/{d}.csv.gz").query("id in @full.id") for d in (d0, d1)); r = full[~full.category.str.match(OUT)].reset_index(drop=True)
    A, B = (z[z.id.isin(r.id)] for z in (AA, BB)); ids = lambda q: (q.id[q.change != "added"], q.id[q.change != "removed"]); oi, ni = ids(r)
    m = A.merge(B, on=["model", "id"], suffixes=("", "_n")); k = m[m.id.isin(set(r.id[r.change == "identical"]))].copy(); k["known"] = (k.tokens > 0) & (k.tokens_n > 0); k["length"] = k.tokens != k.tokens_n; k["copy"] = k.reply == k.reply_n
    g = k.groupby("model").agg(known=("known", "mean"), length_changed=("length", "mean"), same_reply=("copy", "mean")); g["growth"] = k.assign(x=k.tokens_n - k.tokens).groupby("model").x.median(); g["reread"] = A.groupby("model").reread.mean().where(lambda x: x.index.str.match(READER) & (case == "B1"), 0)
    s = k[k["copy"]].assign(d=lambda x: x.ok != x.ok_n).groupby("model").d; g["verdict_differs"] = s.mean() > .01                # among equal replies to identical entries; only yes or no is kept
    g["failed_calls"] = pd.concat([A, B]).groupby("model").failed_call.mean(); g["complete"] = (A.groupby("model").id.nunique() == len(oi)) & (B.groupby("model").id.nunique() == len(ni)); g = g.reset_index(); g["family"] = g.model.map(fam)
    def setup(x):
        if x.known > .8: return "same" if x.length_changed <= .05 else "changed" if x.length_changed >= .95 else "mixed"
        if NEW_HANDLER[case].match(x.model): return "changed"
        return "changed" if case == "B2" and SHARED.match(x.model) else "same"
    g["setup"] = g.apply(setup, axis=1); g["evidence"] = ["length" if a > .8 else "code" for a in g.known]
    g["left_out"] = ["not complete" if not x.complete else "copied" if x.same_reply > .98 else "failed calls" if x.failed_calls > .05 else "mixed set-up" if x.setup == "mixed" else "replies read differently" if x.reread > .01 or READ_ANEW[case].match(x.model) else "verdicts differ on equal replies" if x.verdict_differs else "" for x in g.itertuples()]
    assert g.family.notna().all(), g.model[g.family.isna()].tolist()
    for tag, q, P, Q in ((case, r, A, B), (case + "x", full, AA, BB)):
        a, b = ids(q); ok = [n for n in g.model if tag == case or (P[P.model == n].id.nunique() == len(a) and Q[Q.model == n].id.nunique() == len(b))]; h = g[g.model.isin(ok)]
        for z, i, n in ((P, a, "old"), (Q, b, "new")): z[z.model.isin(ok)].pivot(index="model", columns="id", values="ok").reindex(index=h.model, columns=i).to_csv(f"{D}/{tag}_{n}.csv.gz")
        q.to_csv(f"{D}/{tag}_questions.csv", index=False); h.round(4).to_csv(f"{D}/{tag}_models.csv", index=False)
    z = r[r.change != "identical"]; print(case, r.change.value_counts().to_dict(), "| groups", r.cluster.nunique(), "| edits", edits, "| in the rest", z.cluster.nunique(), "groups, largest", z.cluster.value_counts().head(4).tolist(), "| with executable entries", full.change.value_counts().to_dict(), len(h), "models complete")
    print("    models", len(g), "left out", g.left_out[g.left_out != ""].value_counts().to_dict(), g[g.left_out != ""][["model", "left_out"]].values.tolist())
    for s, x in g[g.left_out == ""].groupby("setup"): n = x.family.value_counts(); print("   ", s, len(x), "models,", len(n), "families, effective %.1f" % (len(x) ** 2 / (n ** 2).sum()), n.to_dict(), "| by", x.evidence.value_counts().to_dict(), "| growth", x[x.evidence == "length"].growth.min(), "to", x[x.evidence == "length"].growth.max(), "| same reply %.2f to %.2f, median %.2f" % (x.same_reply.min(), x.same_reply.max(), x.same_reply.median()))
