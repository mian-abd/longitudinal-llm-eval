"""Choose the 40 models for our own runs from OpenRouter's public list (no key needed). Rule: notes/design_v6.md, section 6d.

Usage: python3 python/own_models.py          Output: results/own_models.csv
Rule, fixed before any run: general chat models that write text, accept a temperature and may write 8,192 tokens if they
reason before answering, 4,000 if they do not. Left out: aliases and batch
versions, models for code, search, translation, safety or pictures only, and models built on another maker's model. Price = 3,000 tokens read and
1,000 written. Per maker the two cheapest different models (a dated copy of the same model does not count), then the 20 makers with the lowest
sum. The cheapest provider that was up 95% of the last day, accepts a temperature and does not run the model below 8 bits is fixed per model.
"""
import collections, csv, datetime, json, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

SPECIAL = re.compile(r"guard|code|coder|devstral|-mt\d?-|-vl|vision|ui-tars|search|research|sonar|safety|embed|rerank|audio|image|lyria|mk1|deepseek-r1-distill|multi-agent|-rp-|contributor|preview")
OTHERS = {"aion-labs", "thedrummer", "cognitivecomputations", "nousresearch", "sao10k", "gryphe", "tngtech", "perplexity", "openrouter", "scaledown", "morph", "relace",
          "inference-net", "perceptron", "elorian", "fireworks", "sakana", "juice", "undi95", "alpindale", "anthracite-org", "mancer", "switchpoint", "radixark", "nex-agi"}
SAME = {"meta-llama": "meta", "bytedance": "bytedance-seed"}
LOW = re.compile(r"(?:4|fp6|int6)$")                                       # fp4, int4, nf4, mxfp4, nvfp4, fp6, int6
READ, WRITE = 3000, 1000


def get(u):
    r = urllib.request.Request("https://openrouter.ai/api/v1/" + u, headers={"User-Agent": "python"})
    return json.load(urllib.request.urlopen(r, timeout=60))["data"]


def price(p):
    return READ * float(p["prompt"]) + WRITE * float(p["completion"])


def provider(m):
    need = 8192 if "reasoning" in m["supported_parameters"] else 4000
    ok = [e for e in get(f"models/{m['id']}/endpoints")["endpoints"] if e.get("status", 0) == 0 and not re.search(r"/(flex|spot|batch)", e["tag"]) and "temperature" in (e.get("supported_parameters") or [])
          and not LOW.search(e.get("quantization") or "unknown") and (e.get("uptime_last_1d") or 0) >= 95 and (e.get("max_completion_tokens") or 10 ** 6) >= need and (e.get("context_length") or 0) >= 32768]
    return min(ok, key=lambda e: (price(e["pricing"]), e["tag"]), default=None)


def main():
    ms = [m for m in get("models") if m["architecture"]["output_modalities"] == ["text"] and "text" in m["architecture"]["input_modalities"] and ":" not in m["id"] and not m["id"].startswith("~")
          and m["id"].split("/")[0] not in OTHERS and not SPECIAL.search(m["id"].split("/")[1]) and "temperature" in (m.get("supported_parameters") or []) and float(m["pricing"]["completion"]) > 0 and not m.get("expiration_date")]
    with ThreadPoolExecutor(12) as ex:
        ps = list(ex.map(provider, ms))
    by = collections.defaultdict(list)
    for m, p in zip(ms, ps):
        if p:
            maker = m["id"].split("/")[0]
            by[SAME.get(maker, maker)].append((price(p["pricing"]), m["id"], m, p))
    two = {}
    for maker, v in by.items():
        take, names = [], set()
        for x in sorted(v, key=lambda x: x[:2]):
            name = re.sub(r"-(\d{4}|\d{2}-\d{2}|\d{2}-\d{4}|\d{4}-\d{2}-\d{2})$", "", x[1])
            if name not in names:
                take.append(x); names.add(name)
        if len(take) >= 2:
            two[maker] = take[:2]
    makers = sorted(two, key=lambda k: (sum(x[0] for x in two[k]), k)); print(len(ms), "models fit;", len(two), "makers with two:", {k: round(1000 * sum(x[0] for x in two[k]), 2) for k in makers})
    with open("results/own_models.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "family", "listed", "provider", "precision", "usd_per_m_in", "usd_per_m_out", "max_tokens", "reasoning", "weights"])
        for k in makers[:20]:
            for _, i, m, p in two[k]:
                w.writerow([i, k, datetime.datetime.fromtimestamp(m["created"], datetime.timezone.utc).date(), p["tag"], p.get("quantization") or "", round(float(p["pricing"]["prompt"]) * 1e6, 4), round(float(p["pricing"]["completion"]) * 1e6, 4), min(8192, p.get("max_completion_tokens") or 8192), int("reasoning" in m["supported_parameters"]), m.get("hugging_face_id") or ""])


if __name__ == "__main__":
    main()
