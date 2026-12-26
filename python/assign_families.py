"""Give each usable model a family: the pretraining effort its weights descend from.

Fine-tunes, merges, expert mixtures and pruned copies go with their base. Different
sizes from one generation count as one family, which is the cautious choice: it makes
intervals wider. Families are used for resampling (C4) and for the family split.
Evidence, in order: named exceptions below, the declared base, the configuration
(type, width, layers, vocabulary), then the name.
Input: data/meta/model_configs.json, built here from Hugging Face on first run.
Output: results/model_families_v2.csv
"""
import csv, json, os, re, sys, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

EXCEPTIONS = {   # model: (family, reason)
    "152334H/miqu-1-70b-sf": ("llama-2", "Llama-2 70B layout; leaked Mistral model built on Llama-2"),
    "paloalma/ECE-TW3-JRGL-V1": ("llama-2", "merge based on miqu"),
    "abacusai/Smaug-72B-v0.1": ("qwen-1", "declared base MoMo-72B, a Qwen-72B fine-tune; Qwen vocabulary"),
    "freewheelin/free-evo-qwen72b-v0.8-re": ("qwen-1", "name and Qwen vocabulary"),
    "MTSAIR/MultiVerse_70B": ("qwen-1", "Qwen vocabulary and 72B layout"),
    "davidkim205/Rhea-72b-v0.5": ("qwen-1", "Qwen vocabulary and 72B layout"),
    "4season/final_model_test_v2": ("internlm-2", "InternLM2 vocabulary (92,544)"),
    "NucleusAI/nucleus-22B-token-500B": ("nucleus", "trained from scratch"),
    "jebcarter/psyonic-cetacean-20B": ("llama-2", "layers stacked from Orca-2 13B"),
    "TencentARC/LLaMA-Pro-8B": ("llama-2", "extra layers added to Llama-2 7B"),
    "TencentARC/Mistral_Pro_8B_v0.1": ("mistral-7b", "extra layers added to Mistral 7B"),
    "princeton-nlp/Sheared-LLaMA-1.3B": ("llama-2", "pruned from Llama-2 7B"),
    "princeton-nlp/Sheared-LLaMA-2.7B": ("llama-2", "pruned from Llama-2 7B"),
    "sarvamai/OpenHathi-7B-Hi-v0.1-Base": ("llama-2", "Hindi extension of Llama-2 7B"),
    "ai4bharat/Airavata": ("llama-2", "fine-tune of OpenHathi; configuration not public"),
    "NYTK/PULI-LlumiX-32K": ("llama-2", "configuration names Llama-2-7B-32K"),
    "NYTK/PULI-GPTrio": ("puli", "trained from scratch"),
    "IDEA-CCNL/Ziya-LLaMA-13B-v1": ("llama-1", "extended LLaMA-13B"),
    "huggyllama/llama-7b": ("llama-1", "original LLaMA"),
    "huggyllama/llama-13b": ("llama-1", "original LLaMA"),
    "huggyllama/llama-65b": ("llama-1", "original LLaMA"),
    "JackFram/llama-160m": ("llama-160m", "trained from scratch"),
    "uukuguy/speechless-coder-ds-6.7b": ("deepseek", "configuration names deepseek-coder-6.7b"),
    "Changgil/K2S3-v0.1": ("mistral-7b", "Mistral layout with 64 layers; exact base unclear"),
    "h2oai/h2o-danube-1.8b-chat": ("danube", "trained from scratch, Mistral code only"),
    "allknowingroger/ROGERphi-7B-slerp": ("mistral-7b", "Mistral layout and size, not Phi"),
    "dzakwan/dzakwan-MoE-4x7b-Beta": ("mistral-7b", "four 7B Mistral experts; configuration not public"),
    "Corianas/Quokka_2.7b": ("cerebras-gpt", "configuration names Cerebras-GPT"),
    "mistralai/Mixtral-8x7B-v0.1": ("mixtral", "trained as a mixture, not merged"),
    "mistralai/Mixtral-8x22B-v0.1": ("mixtral", "trained as a mixture, not merged"),
    "cloudyu/Mixtral_34Bx2_MoE_60B": ("yi", "two Yi-34B experts"),
    "cloudyu/Mixtral_11Bx2_MoE_19B": ("solar", "two SOLAR 10.7B experts"),
    "shadowml/Mixolar-4x7b": ("solar", "four SOLAR 10.7B experts"),
}
TEMPLATE = {     # study C of plan v3, read by hand from declared bases, configurations and names
    "mixtral": ("eight Mixtral experts", """abacusai/Smaug-Mixtral-v0.1 argilla/notux-8x7b-v1 NousResearch/Nous-Hermes-2-Mixtral-8x7B-DPO
        OpenBuddy/openbuddy-mixtral-7bx8-v18.1-32k VAGOsolutions/SauerkrautLM-Mixtral-8x7B-Instruct ycros/BagelMIsteryTour-v2-8x7B"""),
    "llama-1": ("Vicuna 1.3 is built on LLaMA 1", "lmsys/vicuna-7b-v1.3"),
    "llama-2": ("Code Llama 34B, or Llama-2 7B with added layers", "oobabooga/CodeBooga-34B-v0.1 TencentARC/LLaMA-Pro-8B-Instruct"),
    "llama-3": ("Llama-3 70B or 8B by name or declared base", """abhishek/autotrain-llama3-70b-orpo-v1 abhishek/autotrain-llama3-70b-orpo-v2
        Weyaxi/Einstein-v6.1-Llama3-8B"""),
    "phi-2": ("Phi-2 layout", "Artples/L-MChat-Small Josephgflowers/Cinder-Phi-2-V1-F16-gguf rhysjones/phi-2-orange-v2"),
    "phi-3": ("Phi-3 vocabulary", """Ba2han/Llama-Phi-3_DoRA failspy/Phi-3-medium-4k-instruct-abliterated-v3 microsoft/Phi-3-medium-128k-instruct
        microsoft/Phi-3-medium-4k-instruct vonjack/Phi-3-mini-4k-instruct-LLaMAfied"""),
    "qwen-1.5": ("Qwen1.5 or CodeQwen1.5 layout", "Azure99/blossom-v5-32b NTQAI/Nxcode-CQ-7B-orpo"),
    "yi": ("two Yi-34B experts", "cloudyu/Yi-34Bx2-MoE-60B-DPO Weyaxi/Bagel-Hermes-2x34B"),
    "command-r": ("Cohere", "CohereForAI/aya-23-8B CohereForAI/c4ai-command-r-plus CohereForAI/c4ai-command-r-v01"),
    "stablelm": ("StableLM 3B layout", "euclaise/ReMask-3B"),
    "internlm-2": ("InternLM2 vocabulary (92,544)", "fblgit/UNA-ThePitbull-21.4B-v2"),
    "gemma": ("Gemma 7B layout", "SeaLLMs/SeaLLM-7B-v2.5"),
    "solar": ("SOLAR 10.7B layout, 48 layers", """jeonsworld/CarbonVillain-en-10.7B-v4 kekmodel/StopCarbon-10.7B-v5 saishf/Fimbulvetr-Kuro-Lotus-10.7B
        Sao10K/Fimbulvetr-11B-v2 vicgalle/CarbonBeagle-11B vicgalle/CarbonBeagle-11B-truthy vicgalle/ConfigurableBeagle-11B"""),
}
EXCEPTIONS.update({m: (f, why) for f, (why, ms) in TEMPLATE.items() for m in ms.split() if m not in EXCEPTIONS})
NAMES = [("pythia|dolly", "pythia"), ("redpajama", "redpajama"), ("neox", "gpt-neox"), ("gpt-neo-", "gpt-neo"),
         ("gpt-j", "gpt-j"), ("gpt-sw3", "gpt-sw3"), ("gpt2|ssh_355m", "gpt-2"), ("bloom", "bloom"),
         (r"opt-\d", "opt"), ("falcon", "falcon"), ("gemma", "gemma"), ("olmo", "olmo"),
         ("stablelm", "stablelm"), ("starcoder", "starcoder-2"), ("decilm", "decilm"), ("deepseek", "deepseek"),
         ("tinyllama", "tinyllama"), ("smol_llama", "smol-llama"), ("solar", "solar"), ("qwen2", "qwen-2"),
         ("qwen1.5", "qwen-1.5"), (r"llama-3", "llama-3"), ("llama-2", "llama-2")]


def by_config(c):
    s = c.get("sig")
    if not s:
        return None
    kind, width, layers, _, vocab, *_ = s
    if vocab in (128256, 128258):
        return "llama-3", "Llama-3 vocabulary"
    if kind == "llama" and vocab in (64000, 64002):
        return "yi", "Yi vocabulary"
    if kind in ("mistral", "mixtral") and width == 4096:
        return "mistral-7b", "Mistral 7B layout"
    if kind == "llama" and (width, layers) in ((4096, 32), (5120, 40)) and 32000 <= vocab <= 32003:
        return "llama-2", "Llama-2 layout; original LLaMA models are listed as exceptions"
    return None


def fetch(models):
    from huggingface_hub import HfApi, HfFileSystem
    api, fs = HfApi(), HfFileSystem()

    def call(f, *a):
        for _ in range(15):
            try:
                return f(*a)
            except Exception as e:
                if "429" not in str(e):
                    raise
                time.sleep(25)

    def one(m):
        o = dict(model=m)
        try:
            card = call(api.model_info, m).card_data
            o["card_base"] = card.get("base_model") if card else None
        except Exception as e:
            o["card_error"] = type(e).__name__
        try:
            j = json.loads(call(fs.cat_file, f"{m}/config.json"))
            g = lambda *k: next((j[x] for x in k if x in j), None)
            o["sig"] = [j.get("model_type"), g("hidden_size", "n_embd", "d_model"),
                        g("num_hidden_layers", "n_layer", "num_layers"), g("num_attention_heads", "n_head"),
                        g("vocab_size"), g("intermediate_size"), g("num_local_experts", "num_experts")]
            o["name"] = j.get("_name_or_path")
        except Exception as e:
            o["config_error"] = type(e).__name__
        return o

    with ThreadPoolExecutor(6) as ex:
        return list(ex.map(one, models))


def main(source, cache, dest):
    models = [r["model"] for r in csv.DictReader(open(source)) if r["state"] == "match"]
    if not os.path.exists(cache):
        json.dump(fetch(models), open(cache, "w"), indent=0)
    conf = {c["model"]: c for c in json.load(open(cache))}
    info = {r["model"]: r for r in csv.DictReader(open("results/shared_models_weights.csv"))}
    out, open_cases = [], []
    for m in models:
        hit = EXCEPTIONS.get(m)
        why = "exception"
        if not hit:
            hit, why = by_config(conf[m]), "configuration"
        if not hit:
            hit = next(((f, "name matches " + p) for p, f in NAMES if re.search(p, m.lower())), None)
            why = "name"
        if not hit and info[m]["architecture"] == "MistralForCausalLM" and info[m]["params_b"] == "7.242":
            hit, why = ("mistral-7b", "Mistral 7B layout and size; configuration not public"), "layout"
        if not hit:
            open_cases.append((m, conf[m]))
            continue
        out.append(dict(model=m, family=hit[0], evidence=why, reason=hit[1], hub_date=info[m]["hub_date"],
                        mmlu=info[m]["mmlu"], main_set=float(info[m]["mmlu"]) >= 35))
    if open_cases:
        print("NO FAMILY YET:", *open_cases, sep="\n  ")
        raise SystemExit(1)
    with open(dest, "w", newline="") as f:
        w = csv.DictWriter(f, out[0].keys())
        w.writeheader()
        w.writerows(out)
    main = [r for r in out if r["main_set"]]
    print(len(out), "models,", len({r["family"] for r in out}), "families; main set", len(main), "models,",
          len({r["family"] for r in main}), "families")
    print("main set:", Counter(r["family"] for r in main).most_common())
    print("how decided:", dict(Counter(r["evidence"] for r in out)))


if __name__ == "__main__":
    if sys.argv[1:] == ["template"]:                       # study C of plan v3
        main("results/template_models.csv", "data/meta/template_configs.json", "results/template_families.csv")
    else:
        main("results/shared_models_mmlu_runs.csv", "data/meta/model_configs.json", "results/model_families_v2.csv")
