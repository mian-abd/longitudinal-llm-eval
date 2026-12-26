"""Choose the models for the second pair from OpenRouter's public list (no key needed).

Usage: python3 python/pair2_models.py
Rule: notes/analysis_rules_pair2.md. For each model the cheapest working provider is fixed, so
every question goes to the same one. Output: results/pair2_models.csv
"""
import csv, datetime, json, re, urllib.request
from concurrent.futures import ThreadPoolExecutor

SPECIAL = re.compile(r"guard|hy-mt|schematron|ui-tars|morph-|relace|sonar|codestral|coder|\d{4}-\d{2}-\d{2}$")
FAMILY = [("mistral", r"^mistralai/|dolphin-mistral|unslopnemo|cydonia|skyfall"), ("llama", r"^meta-llama/|l3-|mythomax|llama"),
          ("qwen", r"^qwen/"), ("gemma", r"^google/"), ("openai", r"^openai/"), ("deepseek", r"^deepseek/"),
          ("cohere", r"^cohere/"), ("amazon", r"^amazon/")]


def get(u):
    r = urllib.request.Request("https://openrouter.ai/api/v1/" + u, headers={"User-Agent": "python"})
    return json.load(urllib.request.urlopen(r, timeout=60))["data"]


def provider(m):
    ok = [e for e in get(f"models/{m['id']}/endpoints")["endpoints"]
          if e.get("status", 0) == 0 and not e["tag"].endswith("/flex") and "temperature" in (e.get("supported_parameters") or [])]
    return min(ok, key=lambda e: (float(e["pricing"]["completion"]), float(e["pricing"]["prompt"]), e["tag"]), default=None)


ms = [m for m in get("models") if m["architecture"]["output_modalities"] == ["text"] and ":" not in m["id"]
      and not m["id"].startswith(("~", "openrouter/")) and 0 < float(m["pricing"]["completion"]) <= 2e-6
      and "reasoning" not in m.get("supported_parameters", []) and not SPECIAL.search(m["id"])]
with ThreadPoolExecutor(8) as ex:
    ps = list(ex.map(provider, ms))
rows = []
for m, p in zip(ms, ps):
    if p is None:
        print("no working provider:", m["id"]); continue
    fam = next((f for f, r in FAMILY if re.search(r, m["id"])), m["id"].split("/")[0])
    rows.append([m["id"], fam, datetime.datetime.fromtimestamp(m["created"], datetime.timezone.utc).date(), p["tag"], p.get("quantization") or "",
                 round(float(p["pricing"]["prompt"]) * 1e6, 4), round(float(p["pricing"]["completion"]) * 1e6, 4), m.get("hugging_face_id") or ""])
rows.sort()
with open("results/pair2_models.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["model", "family", "listed", "provider", "precision", "usd_per_m_in", "usd_per_m_out", "weights"]); w.writerows(rows)
cost = lambda i, o: sum(700 * (i * r[5] + o * r[6]) / 1e6 for r in rows)
print(len(rows), "models,", len({r[1] for r in rows}), "families; estimated cost: direct $%.2f, step by step $%.2f" % (cost(130, 10), cost(150, 280)))
