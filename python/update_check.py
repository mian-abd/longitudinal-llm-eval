"""Exploratory. Real updates (old model -> its successor): how far does the difference seen on one pool of questions move on another pool,
beyond the draw of questions? Rule for the list: notes/update_pairs.md (list written from names, before any score of a pair was looked at).
  Rscript R/export_updates.R; .venv/bin/python python/update_check.py      Writes results/update_pairs.csv, results/update_check.csv"""
import numpy as np, pandas as pd, re
MMLU_OPEN = """Qwen/Qwen1.5-0.5B>Qwen/Qwen2-0.5B; Qwen/Qwen1.5-1.8B>Qwen/Qwen2-1.5B; Qwen/Qwen1.5-7B>Qwen/Qwen2-7B; Qwen/Qwen1.5-110B>Qwen/Qwen2-72B; 01-ai/Yi-9B>01-ai/Yi-1.5-9B
mistralai/Mistral-7B-v0.1>mistral-community/Mistral-7B-v0.2; mistral-community/Mistral-7B-v0.2>mistralai/Mistral-7B-v0.3; huggyllama/llama-65b>meta-llama/Llama-2-70b-hf; meta-llama/Llama-2-70b-hf>meta-llama/Meta-Llama-3-70B
Intel/neural-chat-7b-v3>Intel/neural-chat-7b-v3-1; Intel/neural-chat-7b-v3-1>Intel/neural-chat-7b-v3-2; Intel/neural-chat-7b-v3-2>Intel/neural-chat-7b-v3-3
Kukedlc/NeuralSynthesis-7B-v0.1>Kukedlc/NeuralSynthesis-7B-v0.3; Kukedlc/NeuralSynthesis-7B-v0.3>Kukedlc/NeuralSynthesis-7b-v0.4-slerp; MaziyarPanahi/Calme-4x7B-MoE-v0.1>MaziyarPanahi/Calme-4x7B-MoE-v0.2
jsfs11/MixtureofMerges-MoE-4x7b-v4>jsfs11/MixtureofMerges-MoE-4x7b-v5; mlabonne/ChimeraLlama-3-8B-v2>mlabonne/ChimeraLlama-3-8B-v3; openchat/openchat_v3.2>openchat/openchat_v3.2_super; pankajmathur/orca_mini_v3_7b>pankajmathur/orca_mini_v5_8b"""
MMLU_CHAT = """01-ai/Yi-34B-Chat>01-ai/Yi-1.5-34B-Chat-16K; google/gemma-7b-it>google/gemma-1.1-7b-it; mistralai/Mistral-7B-Instruct-v0.1>mistralai/Mistral-7B-Instruct-v0.2
openchat/openchat_3.5>openchat/openchat-3.5-1210; openchat/openchat-3.5-1210>openchat/openchat-3.5-0106; openchat/openchat-3.5-0106>openchat/openchat-3.6-8b-20240522; Azure99/blossom-v5-32b>Azure99/blossom-v5.1-34b
MaziyarPanahi/Llama-3-8B-Instruct-v0.8>MaziyarPanahi/Llama-3-8B-Instruct-v0.9; NousResearch/Nous-Hermes-2-Mistral-7B-DPO>NousResearch/Hermes-2-Pro-Mistral-7B; abhishek/autotrain-llama3-70b-orpo-v1>abhishek/autotrain-llama3-70b-orpo-v2
Weyaxi/Einstein-v4-7B>Weyaxi/Einstein-v6.1-Llama3-8B; failspy/Llama-3-8B-Instruct-abliterated>failspy/Meta-Llama-3-8B-Instruct-abliterated-v3; stabilityai/stablelm-2-zephyr-1_6b>stabilityai/stablelm-2-1_6b-chat"""
HELLA = MMLU_OPEN + "\n" + MMLU_CHAT + """
openlm-research/open_llama_3b>openlm-research/open_llama_3b_v2; openlm-research/open_llama_7b>openlm-research/open_llama_7b_v2; allenai/OLMo-7B-hf>allenai/OLMo-1.7-7B-hf; h2oai/h2o-danube-1.8b-base>h2oai/h2o-danube2-1.8b-base
stabilityai/stablelm-base-alpha-7b>stabilityai/stablelm-base-alpha-7b-v2; stabilityai/stablelm-base-alpha-3b>stabilityai/stablelm-3b-4e1t; lmsys/vicuna-7b-v1.3>lmsys/vicuna-7b-v1.5; microsoft/phi-1_5>microsoft/phi-2; tiiuae/falcon-7b>tiiuae/falcon-11B
bigcode/starcoderbase>bigcode/starcoder2-15b; bigcode/starcoderbase-7b>bigcode/starcoder2-7b"""
G = lambda s: s + "; " + "; ".join(">".join(z.strip() + "-FC" for z in p.split(">")) for p in s.replace("\n", ";").split(";") if p.strip())      # the same updates through the calling interface
B3 = G("""gemini-1.0-pro-002>gemini-1.5-pro-001; gemini-1.5-flash-001>gemini-1.5-flash-002; gemini-1.5-pro-001>gemini-1.5-pro-002; gpt-3.5-turbo-0125>gpt-4o-mini-2024-07-18""") + """
Qwen_Qwen2-1.5B-Instruct>Qwen_Qwen2.5-1.5B-Instruct; Qwen_Qwen2-7B-Instruct>Qwen_Qwen2.5-7B-Instruct; meta-llama_Meta-Llama-3-70B-Instruct>meta-llama_Llama-3.1-70B-Instruct; meta-llama_Meta-Llama-3-8B-Instruct>meta-llama_Llama-3.1-8B-Instruct"""
B5 = "gpt-4o-2024-11-20>gpt-5-2025-08-07; gpt-4o-mini-2024-07-18>gpt-5-mini-2025-08-07; o3-2025-04-16>gpt-5-2025-08-07; qwq-32b>Qwen_Qwen3-32B; qwq-32b-FC>Qwen_Qwen3-32B-FC"
B6 = G("gpt-4.1-mini-2025-04-14>gpt-5-mini-2025-08-07; gpt-4.1-nano-2025-04-14>gpt-5-nano-2025-08-07; o4-mini-2025-04-16>gpt-5-mini-2025-08-07") + """
ibm-granite_granite-3.1-8b-instruct>ibm-granite_granite-3.2-8b-instruct; meta-llama_Llama-3.3-70B-Instruct-FC>meta-llama_Llama-4-Maverick-17B-128E-Instruct-FP8-FC"""
LCB = """GPT-4-Turbo-2024-04-09>GPT-4O-2024-08-06; Claude-3.5-Sonnet-20241022>Claude-Sonnet-4; O3-Mini-2025-01-31 (High)>O4-Mini (High); O3-Mini-2025-01-31 (Med)>O4-Mini (Medium); O3-Mini-2025-01-31 (Low)>O4-Mini (Low)
Gemini-2.5-Flash-04-17>Gemini-2.5-Flash-05-20; Gemini-2.5-Pro-05-06>Gemini-2.5-Pro-06-05"""
SETS = [("MMLU-Pro", "pro_open134", MMLU_OPEN), ("MMLU-Pro", "pro_chat142c", MMLU_CHAT), ("MMLU", "sci_open134", MMLU_OPEN), ("MMLU", "sci_chat142c", MMLU_CHAT), ("HellaSwag", "hella_aw", HELLA),
        ("function calling", "bfcl_b3", B3), ("function calling", "bfcl_b5", B5), ("function calling", "bfcl_b6", B6), ("coding problems", "lcb", LCB)]
def dev(m):
    m = m.lower()
    for k, v in (("gpt", "openai"), ("o3", "openai"), ("o4", "openai"), ("o1-", "openai"), ("gemini", "google"), ("google", "google"), ("claude", "anthropic"), ("mistral", "mistral"), ("mixtral", "mistral"), ("open-mi", "mistral"), ("qw", "qwen"), ("meta-llama", "meta"), ("huggyllama", "meta")):
        if m.startswith(k): return v
    return re.split(r"[/_-]", m)[0]
rows = []; other = []
for label, name, txt in SETS:
    g = lambda z: pd.read_csv(f"data/derived/profile/{name}_{z}.csv.gz", header=None).to_numpy(float) * 100
    X, Y = g("x"), g("y"); m = pd.read_csv(f"data/derived/profile/{name}_models.csv").model.astype(str).tolist(); at = {k: i for i, k in enumerate(m)}
    pairs = [tuple(s.strip() for s in p.split(">")) for p in txt.replace("\n", ";").split(";") if p.strip()]; lost = [p for p in pairs if p[0] not in at or p[1] not in at]; pairs = [p for p in pairs if p not in lost]; print(name, len(pairs), 'pairs; not in this set:', lost)
    one = lambda i, j: (lambda a, b: dict(dx=a.mean(), dy=b.mean(), vx=a.var(ddof=1) / len(a), vy=b.var(ddof=1) / len(b)))(X[j] - X[i], Y[j] - Y[i])
    for a, b in pairs: rows.append(dict(benchmark=label, set=name, old=a, new=b, developer=dev(b), nx=X.shape[1], ny=Y.shape[1], **one(at[a], at[b])))
    P = set(pairs) | {(b, a) for a, b in pairs}; f = [dev(z) if "/" not in z else z.split("/")[0] for z in m]
    for i in range(len(m)):
        for j in range(i):
            if (m[i], m[j]) not in P: other.append(dict(benchmark=label, set=name, developer=f[i] + "|" + f[j], same=f[i] == f[j], **one(i, j)))
U, O = pd.DataFrame(rows), pd.DataFrame(other)
def tau(d, w): s = (d.dy - d.dx) ** 2; t = np.average(s, weights=w) - np.average(d.vx + d.vy, weights=w); return np.sign(t) * np.sqrt(abs(t))
def interval(d, seed=3, B=4000):                    # developers drawn again
    rng = np.random.default_rng(seed); u = d.developer.unique(); g = {k: ((v.dy - v.dx) ** 2 - v.vx - v.vy).mean() for k, v in d.groupby("developer")}; t = np.array([np.mean([g[k] for k in rng.choice(u, len(u))]) for _ in range(B)]); q = np.quantile(t, [.05, .95]); return np.sign(q) * np.sqrt(abs(q))
per = lambda d: 1 / d.groupby("developer").developer.transform("count")
U["se"] = np.sqrt(U.vx + U.vy); U["move"] = U.dy - U.dx; U["safe_on_test"] = U.dx - 1.645 * np.sqrt(U.vx) > -2; U["worse_on_target"] = U.dy <= -2; U["clearly_worse_on_target"] = U.dy + 1.645 * np.sqrt(U.vy) < -2
out = []
for b, d in U.groupby("benchmark", sort=False):
    o = O[O.benchmark == b]; big = d.dx.abs().max(); n = o[o.dx.abs() <= big]; lo, hi = interval(d)
    out.append(dict(benchmark=b, updates=len(d), developers=d.developer.nunique(), median_size=d.dx.abs().median(), move=tau(d, per(d)), low=lo, high=hi, move_same_developer=tau(n[n.same], per(n[n.same])) if n.same.any() else np.nan, move_any=tau(n[~n.same], per(n[~n.same])),
                    typical_se=np.sqrt((d.vx + d.vy).mean()), said_safe=int(d.safe_on_test.sum()), of_these_worse=int((d.safe_on_test & d.worse_on_target).sum()), of_these_clearly_worse=int((d.safe_on_test & d.clearly_worse_on_target).sum()), worse_on_target=int(d.worse_on_target.sum())))
R = pd.DataFrame(out); R.round(2).to_csv("results/update_check.csv", index=False); U.round(3).to_csv("results/update_pairs.csv", index=False)
pd.set_option("display.width", 260, "display.max_columns", 40); print(R.round(1).to_string()); print(U[["benchmark", "old", "new", "dx", "dy", "se", "safe_on_test", "worse_on_target", "clearly_worse_on_target"]].round(1).to_string())
