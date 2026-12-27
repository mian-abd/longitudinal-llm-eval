# The two held-out cases of notes/design_v6.md section 6c, single-turn part of the function-calling leaderboard. Prints counts only, never a score.
#   .venv/bin/python python/bfcl_sets.py        Output in data/derived/bfcl: CASE_questions.csv, CASE_models.csv, CASE_old.csv.gz, CASE_new.csv.gz
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from bfcl_record import load, compare, norm
D, F = "data/derived/bfcl", "data/ext/bfcl/files"; CASES = {"B1": ("2024-10-04", "c834e57", "2024-10-21", "1fe2cde"), "B2": ("2024-10-21", "1fe2cde", "2024-12-06", "d7e52e5")}
OUT = re.compile(r"^(multi_turn.*|exec_.*|rest|live_relevance)$")                  # left out by their files alone, see the design
# Handlers whose code hands the model the shared prompt, for models without a recorded prompt length (read in the code of the versions above). FC: function-calling handler, new on 21 October.
SHARED = re.compile(r"^(Qwen_|google_gemma|openbmb_MiniCPM3-4B$|Team-ACE_ToolACE|meta-llama_.*Instruct$)"); NEW_HANDLER = {"B1": re.compile(r"^meta-llama_Llama-3.1.*-FC$"), "B2": re.compile(r"^$")}
FAMILY = [("openai", r"^(gpt|o1)"), ("anthropic", r"^claude"), ("gemini", r"^gemini"), ("gemma", r"^google_gemma"), ("mistral", r"^(mistral|open-mi)|Hermes-2-Pro-Mistral|xLAM-(7b-r|8x)"), ("llama", r"^meta-llama|Hermes.*Llama|ToolACE|functionary|Raven"),
          ("qwen", r"^Qwen|Hammer"), ("deepseek", r"xLAM-\d+b-fc-r|gorilla"), ("cohere", r"^command"), ("databricks", r"dbrx"), ("ibm", r"granite"), ("minicpm", r"MiniCPM"), ("bitagent", r"BitAgent")]
fam = lambda m: next((f for f, p in FAMILY if re.search(p, m)), None)
def cluster(i): p = re.match(r"(live_\w+?)_\d+-(\d+)-\d+$", i); return p.group(1) + ":" + p.group(2) if p else i   # live entries that share one tool description stay together
for case, (d0, v0, d1, v1) in CASES.items():
    r = pd.DataFrame(compare(load(f"{F}/{v0}"), load(f"{F}/{v1}")), columns=["id", "category", "change"]); r = r[~r.category.str.match(OUT)].copy(); r["cluster"] = r.id.map(cluster); r = r.sort_values(["category", "id"]).reset_index(drop=True)
    A, B = (pd.read_csv(f"{D}/{d}.csv.gz").query("id in @r.id") for d in (d0, d1)); oi = r.id[r.change != "added"]; ni = r.id[r.change != "removed"]
    m = A.merge(B, on=["model", "id"], suffixes=("", "_n")); k = m[m.id.isin(set(r.id[r.change == "identical"]))].copy(); k["known"] = (k.tokens > 0) & (k.tokens_n > 0); k["length"] = k.tokens != k.tokens_n; k["copy"] = k.reply == k.reply_n
    g = k.groupby("model").agg(known=("known", "mean"), length_changed=("length", "mean"), same_reply=("copy", "mean"), growth=("tokens", "median")); g["growth"] = k.assign(x=k.tokens_n - k.tokens).groupby("model").x.median()
    g["failed_calls"] = pd.concat([A, B]).groupby("model").failed_call.mean(); g["complete"] = (A.groupby("model").id.nunique() == len(oi)) & (B.groupby("model").id.nunique() == len(ni)); g = g.reset_index(); g["family"] = g.model.map(fam)
    def setup(x):
        if x.known > .8: return "same" if x.length_changed <= .05 else "changed" if x.length_changed >= .95 else "mixed"
        if NEW_HANDLER[case].match(x.model): return "changed"
        return "changed" if case == "B2" and SHARED.match(x.model) else "same"
    g["setup"] = g.apply(setup, axis=1); g["evidence"] = ["length" if a > .8 else "code" for a in g.known]
    g["left_out"] = ["not complete" if not x.complete else "copied" if x.same_reply > .98 else "failed calls" if x.failed_calls > .05 else "mixed set-up" if x.setup == "mixed" else "" for x in g.itertuples()]
    assert g.family.notna().all(), g.model[g.family.isna()].tolist()
    w = lambda X, i: X[X.model.isin(g.model)].pivot(index="model", columns="id", values="ok").reindex(index=g.model, columns=i)
    w(A, oi).to_csv(f"{D}/{case}_old.csv.gz"); w(B, ni).to_csv(f"{D}/{case}_new.csv.gz"); r.to_csv(f"{D}/{case}_questions.csv", index=False); g.round(3).to_csv(f"{D}/{case}_models.csv", index=False)
    print(case, r.change.value_counts().to_dict(), "clusters", r.cluster.nunique(), "| models", len(g), "left out", g.left_out[g.left_out != ""].value_counts().to_dict(), g[g.left_out != ""][["model", "left_out"]].values.tolist())
    for s, x in g[g.left_out == ""].groupby("setup"): n = x.family.value_counts(); print("   ", s, len(x), "models,", len(n), "families, effective %.1f" % (len(x) ** 2 / (n ** 2).sum()), n.to_dict(), "| by", x.evidence.value_counts().to_dict(), "| growth", x[x.evidence == "length"].growth.min(), "to", x[x.evidence == "length"].growth.max(), "| same reply median %.2f" % x.same_reply.median())
