# The held-out cases of notes/design_v6.md section 6c, single-turn part of the function-calling leaderboard. Prints counts only, never a score.
#   .venv/bin/python python/bfcl_sets.py [CASE ...]     Output in data/derived/bfcl: CASE_questions.csv, CASE_models.csv, CASE_old.csv.gz, CASE_new.csv.gz; B1x_...: the same models with the executable entries added
import os, re, sys, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pandas as pd
from bfcl_record import load, compare, norm
D, F = "data/derived/bfcl", "data/ext/bfcl/files"
CASES = {"B0": ("2024-07-25", "56f2cb2", "2024-08-11", "e8c9c5a"), "B1": ("2024-10-04", "c834e57", "2024-10-21", "1fe2cde"), "B2": ("2024-10-21", "1fe2cde", "2024-12-06", "d7e52e5"), "B3": ("2024-12-06", "d7e52e5", "2024-12-29", "0cea216"),      # the run of 4 October used f09f7a2 or later; the question files are those of c834e57
         "B4": ("2025-06-14", "1bb65c9", "2025-08-26", "58f57e9"), "B5": ("2025-08-26", "58f57e9", "2025-11-03", "86d0374"), "B6": ("2025-11-03", "86d0374", "2025-12-16", "f7cf735")}
OUT = re.compile(r"^(multi_turn.*|exec.*|rest|live_relevance|memory.*|web_search.*|format_sens.*)$"); OUTX = re.compile(r"^(multi_turn.*|live_relevance|memory.*|web_search.*|format_sens.*)$")   # left out by their files alone, see the design
# Handlers whose code hands the model the shared prompt, for models without a recorded prompt length (read in the code of the versions above). FC: function-calling handler, new on 21 October 2024.
SHARED = re.compile(r"^(Qwen_|google_gemma|openbmb_MiniCPM3-4B$|Team-ACE_ToolACE|Salesforce_xLAM|meta-llama_.*Instruct$)"); NEW_HANDLER = {"B1": re.compile(r"^meta-llama_Llama-3.1.*-FC$")}
# How replies are read. B1: the reader shared by these models changed (column reread). B2: a library upgrade changed how Gemini function calls arrive (whole numbers as 5.0, then as 5). B4: version 4 stopped removing brackets from both ends of a reply (counted by python/bfcl_readers.py). B6: Nova replies are taken apart in a new way.
READER = re.compile(r"^(gpt|o1|gemini|meta-llama_.*Instruct$|Qwen_|google_gemma|Team-ACE|openbmb)(?!.*-FC$)"); READ_ANEW = {"B2": re.compile(r"^gemini.*-FC$"), "B6": re.compile(r"^nova")}
# The set-up includes the sampling settings. B4: no temperature was sent for this model in June, 0.001 in August, while its prompt kept its length.
SETTINGS = {"B4": re.compile(r"^claude-3-5-haiku-20241022-FC$")}
# From June 2025 on the entries are the same in the files, but the sentence that names the language of the tool changed for Java and JavaScript: right in June, "Python 3" in August (the entries had been renamed and the code no longer knew them), right again in November (#1241).
HINT = {"B4", "B5"}; NEVER = re.compile(r"$^")
# B0: on 9 August 2024 the default sampling temperature went from 0.7 to 0.001 (#574). It did not reach handlers that had it fixed at 0 or 0.001 before, nor Claude with native function calling, which never sends one: for these the prompt length decides, as everywhere. The July answers to Python entries
# were made before 21 July, when the sentence "... is in Python." became "... is in Python 3 syntax." (#538).
# The July answers are older than the July question files. For two entries the prompt length moved out of line in 42% and 44% of the models (the next one: 11%), so their text was edited in between. The same check finds none in the other cases.
HIDDEN = {"parallel_multiple_function_86", "parallel_multiple_function_113"}
COLD = re.compile(r"^(Nexusflow|Salesforce_xLAM|ibm-granite|firefunction|claude.*-FC$)")
FAMILY = [("openai", r"^(gpt|o\d)"), ("anthropic", r"^claude"), ("gemini", r"^gemini"), ("gemma", r"^google_gemma"), ("mistral", r"^(mistral|open-mi)|Hermes-2-Pro-Mistral|xLAM-(7b-r|8x)|firefunction-v1|Bielik"),
          ("llama", r"^meta-llama|Hermes.*Llama|ToolACE|functionary|Raven|firefunction-v2|BitAgent-(8B|Bounty)|watt-tool|CoALM|Llama-xLAM-2|nemotron|ThinkAgent"), ("qwen", r"^Qwen|^qw|Hammer|_xLAM-2-|Arch-Agent|Sky-T1|RZN-T"),
          ("deepseek", r"^(deepseek|DeepSeek)|xLAM-\d+b-fc-r|gorilla"), ("cohere", r"^command"), ("databricks", r"dbrx"), ("ibm", r"granite"), ("minicpm", r"MiniCPM"), ("bitagent", r"GoGoAgent"), ("glm", r"(?i)^(thudm_)?glm"),
          ("phi", r"^microsoft_"), ("nova", r"^nova"), ("falcon", r"Falcon3"), ("writer", r"^palmyra"), ("xai", r"^grok"), ("moonshot", r"^kimi"), ("snowflake", r"^snowflake"), ("yi", r"^yi-")]    # by base model; Hammer, watt-tool, CoALM, Arch-Agent, RZN-T, xLAM-2, firefunction, Bielik and BitAgent as their pages on Hugging Face say, ThinkAgent by its chat format
fam = lambda m: next((f for f, p in FAMILY if re.search(p, m)), None)
def cluster(i): p = re.match(r"(live_\w+?)_\d+-(\d+)-\d+$", i); return p.group(1) + ":" + p.group(2) if p else i   # live entries that share one tool description stay together
def tools(q): t = q.get("function", []); return [t] if isinstance(t, dict) else t                                   # a single tool was not in a list in July 2024
def edit_groups(r, X, Y, case):                                                                                      # entries that met the same edit stay together too: the group of the edited tool that most entries share (no chains); entries that met one rewording for a whole language form one group
    N = {norm(i): i for i in Y}; E = {}
    for i, cat, c in r.loc[r.change == "prompt", ["id", "category", "cluster"]].values:
        ta, tb = ({f["name"]: f for f in tools(q)} for q in (X[i][0], Y[N[norm(i)]][0])); lang = re.sub("^simple_", "", cat)
        E[i] = (c, {"reworded java and javascript"} if case == "B1" and lang in ("java", "javascript") else {"hint " + lang} if case in HINT and lang in ("java", "javascript") else {n for n in set(ta) | set(tb) if ta.get(n) != tb.get(n)})
    n = collections.Counter(e for _, S in E.values() for e in S); best = {}; up = {}
    def top(x):
        while up.setdefault(x, x) != x: x = up[x]
        return x
    for c, S in E.values():                                                                                          # joined: all tools that share an entry or a group in one block, shown beside only
        for e in S: up[top("t:" + e)] = top("c:" + c)
    for c, S in E.values():
        for e in S: best[c] = max(best.get(c, e), e, key=lambda t: (n[t], t))
    return r.cluster.map(lambda c: "edit:" + best[c] if c in best else c), r.cluster.map(lambda c: "joined:" + top("c:" + c) if c in best else c), len(n)
eff = lambda n: n.sum() ** 2 / (n ** 2).sum()
for case in sys.argv[1:] or CASES:
    d0, v0, d1, v1 = CASES[case]; X, Y = load(f"{F}/{v0}"), load(f"{F}/{v1}"); full = pd.DataFrame(compare(X, Y), columns=["id", "category", "change"]); full["cluster"] = full.id.map(cluster); full = full[~full.category.str.match(OUTX)]
    if case in HINT: full.loc[full.category.str.match(r"^(simple_)?java(script)?$") & (full.change != "added"), "change"] = "prompt"
    if case == "B0": full.loc[(full.category == "javascript") & (full.change == "identical"), "change"] = "scoring"; full.loc[full.id.isin(HIDDEN), "change"] = "prompt"           # the program that reads JavaScript values was rewritten on 29 July 2024 (#549)
    full = full.sort_values(["category", "id"]).reset_index(drop=True); full["cluster"], full["joined"], edits = edit_groups(full, X[0], Y[0], case); old_name = {norm(i): i for i in full.id}
    named = lambda x: x.assign(id=[f"{c}_{i}" if i.isdigit() else i for c, i in zip(x.category, x.id.astype(str))])         # before August 2024 answers carry only the line number within their file
    AA, BB = (named(pd.read_csv(f"{D}/{d}.csv.gz", dtype={"id": str})).assign(id=lambda x: x.id.map(lambda i: old_name.get(norm(i), i))).query("id in @full.id") for d in (d0, d1))
    asked = [z.groupby("id").model.nunique().reindex(full.id).fillna(0).values / z.model.nunique() for z in (AA, BB)]; gone = ((full.change != "added") & (asked[0] < .5)) | ((full.change != "removed") & (asked[1] < .5)); lost = full.id[gone].tolist(); full = full[~gone].reset_index(drop=True)      # in the question file, but put to fewer than half of the models
    r = full[~full.category.str.match(OUT)].reset_index(drop=True)
    A, B = (z[z.id.isin(r.id)] for z in (AA, BB)); ids = lambda q: (q.id[q.change != "added"], q.id[q.change != "removed"]); oi, ni = ids(r)
    m = A.merge(B, on=["model", "id"], suffixes=("", "_n")); k = m[m.id.isin(set(r.id[r.change == "identical"]))].copy(); k["known"] = (k.tokens > 0) & (k.tokens_n > 0); k["length"] = k.tokens != k.tokens_n; k["copy"] = k.reply == k.reply_n
    g = k.groupby("model").agg(known=("known", "mean"), length_changed=("length", "mean"), same_reply=("copy", "mean")); g["growth"] = k.assign(x=k.tokens_n - k.tokens).groupby("model").x.median(); g["reread"] = A.groupby("model").reread.mean().where(lambda x: x.index.str.match(READER), 0) if case == "B1" else pd.read_csv(f"{D}/B4_readers.csv").set_index("model").share.reindex(g.index).fillna(0) if case == "B4" else 0; g["equal"] = k.groupby("model")["copy"].sum()
    s = k[k["copy"]].assign(d=lambda x: x.ok != x.ok_n).groupby("model").d; g["verdict_differs"] = s.mean().reindex(g.index).fillna(0) > .01                # among equal replies to identical entries; only yes or no is kept
    g["failed_calls"] = pd.concat([A, B]).groupby("model").failed_call.mean(); g["complete"] = (A.groupby("model").id.nunique() == len(oi)) & (B.groupby("model").id.nunique() == len(ni)); g = g.reset_index(); g["family"] = g.model.map(fam)
    def setup(x):
        if case == "B0" and not COLD.match(x.model): return "changed"
        if SETTINGS.get(case, NEVER).match(x.model): return "changed"
        if x.known > .8: return "same" if x.length_changed <= .05 else "changed" if x.length_changed >= .95 else "mixed"
        if NEW_HANDLER.get(case, NEVER).match(x.model): return "changed"
        return "changed" if case == "B2" and SHARED.match(x.model) else "same"
    g["setup"] = g.apply(setup, axis=1); g["evidence"] = ["length" if a > .8 and (case != "B0" or COLD.match(m)) and not SETTINGS.get(case, NEVER).match(m) else "code" for a, m in zip(g.known, g.model)]
    g["left_out"] = ["not complete" if not x.complete else "copied" if x.same_reply > .98 else "failed calls" if x.failed_calls > .05 else "mixed set-up" if x.setup == "mixed" else "replies read differently" if x.reread > .01 or READ_ANEW.get(case, NEVER).match(x.model) else "too few equal replies to check the grading" if x.equal < 100 else "verdicts differ on equal replies" if x.verdict_differs else "" for x in g.itertuples()]
    assert g.family.notna().all(), g.model[g.family.isna()].tolist()
    for tag, q, P, Q in ((case, r, A, B),) + (((case + "x", full, AA, BB),) if case == "B1" else ()):
        a, b = ids(q); ok = [n for n in g.model if tag == case or (P[P.model == n].id.nunique() == len(a) and Q[Q.model == n].id.nunique() == len(b))]; h = g[g.model.isin(ok)]
        for z, i, n in ((P, a, "old"), (Q, b, "new")): z[z.model.isin(ok)].pivot(index="model", columns="id", values="ok").reindex(index=h.model, columns=i).to_csv(f"{D}/{tag}_{n}.csv.gz")
        q.to_csv(f"{D}/{tag}_questions.csv", index=False); h.round(4).to_csv(f"{D}/{tag}_models.csv", index=False)
    z = r[r.change != "identical"]; y = z[(z.change != "added") & ~z.category.isin(["irrelevance", "live_irrelevance", "relevance"])]; print(case, d0, "to", d1, r.change.value_counts().to_dict(), "| groups", r.cluster.nunique(), "| edits", edits, "| never asked", lost, "| in the rest", z.cluster.nunique(), "groups, largest", z.cluster.value_counts().head(4).tolist(),
        "| rest that wants a call", len(y), "in", y.cluster.nunique(), "groups, effective %.1f" % eff(y.cluster.value_counts()), "| largest when joined", z.joined.value_counts().iloc[0])
    print("    models", len(g), "left out", g.left_out[g.left_out != ""].value_counts().to_dict(), g[g.left_out != ""][["model", "left_out"]].values.tolist())
    for s, x in g[g.left_out == ""].groupby("setup"): n = x.family.value_counts(); print("   ", s, len(x), "models,", len(n), "families, effective %.1f" % eff(n), n.to_dict(), "| by", x.evidence.value_counts().to_dict(), "| growth", x[x.known > .8].growth.min(), "to", x[x.known > .8].growth.max(), "| same reply %.2f to %.2f, median %.2f" % (x.same_reply.min(), x.same_reply.max(), x.same_reply.median()))
