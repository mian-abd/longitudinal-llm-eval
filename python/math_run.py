"""Study G: hard maths problems in their original and two changed forms (MATH-Perturb), with working shown.

Rules: notes/analysis_rules_v5.md. Same models and providers as study D.
Usage: .venv/bin/python python/math_run.py pilot [--limit USD]     original forms only, cannot compare forms
       .venv/bin/python python/math_run.py full --limit USD         every form, 39 models; writes data/runs/math.csv
       .venv/bin/python python/math_run.py selftest                 fake server on this Mac, no key, no cost
Replies: data/runs/math/ (pilot) and data/runs/math_full/ (full run), MODEL.jsonl (not in Git), saved as they arrive, so a stopped run continues."""
import collections, csv, glob, json, os, random, sys
from concurrent.futures import ThreadPoolExecutor

import math_check as C
import modern_run as G
import pair2_run as P

G.DIR = "data/runs/math"
P.TOKENS["letters"] = 3000
P.ASK["letters"] = ""                                                           # the instruction is part of each item: STEPS or ONLY
STEPS = "Reason step by step. Put your final answer in \\boxed{}."
ONLY = "Reply with only the final answer in \\boxed{}. Do not show any working."
NOT_ASKED = {"amazon/nova-lite-v1", "amazon/nova-micro-v1", "deepseek/deepseek-chat-v3-0324"}   # replies blocked by the provider; far too slow
LEFT_OUT = {"1229"}                                                            # its key can only be matched as text
PILOT = ["meta-llama/llama-3.2-3b-instruct", "meta-llama/llama-3.1-8b-instruct", "google/gemma-3-4b-it", "google/gemma-3-27b-it", "mistralai/mistral-nemo", "mistralai/ministral-8b-2512",
         "microsoft/phi-4", "amazon/nova-lite-v1", "openai/gpt-4o-mini", "openai/gpt-4.1-mini", "qwen/qwen-2.5-72b-instruct", "deepseek/deepseek-chat-v3-0324"]


def grade(text, key):
    """What is stored as the 'letter': the key itself if the answer matches it, else the answer as given, None if there is none."""
    a = C.extract(text)
    return key if a is not None and C.same(a, key) else a


G.letter = grade


def items(what):
    R = [json.loads(l) for l in open("data/math_perturb/items.jsonl")]
    R = [r for r in R if r["id"] not in LEFT_OUT]
    random.Random(20261226).shuffle(R)
    if what == "pilot":
        return [(r["id"] + ":original", r["original"][0] + "\n\n" + STEPS, r["original"][1], r["original"][1]) for r in R[:100]]
    forms = (("original", "original", STEPS), ("again", "original", STEPS), ("simple", "simple", STEPS), ("hard", "hard", STEPS), ("answer_only", "original", ONLY))
    its = [(f"{r['id']}:{f}", r[c][0] + "\n\n" + ask, r[c][1], r[c][1]) for r in R for f, c, ask in forms]
    random.Random(20261227).shuffle(its)                                       # forms mixed, so a provider that drifts affects all alike
    return its


def models(what):
    if what == "pilot":
        return PILOT
    return [r["model"] for r in csv.DictReader(open("results/modern_accuracy.csv")) if r["used"] == "TRUE" and r["model"] not in NOT_ASKED]


def write_csv():
    """Never prints anything about scores."""
    with open("data/runs/math.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "id", "correct", "letter", "finish", "provider", "cost", "out"])
        for p in sorted(glob.glob(G.DIR + "/*.jsonl")):
            for r in {r["id"]: r for r in map(json.loads, open(p))}.values():      # the newest reply
                w.writerow([os.path.basename(p)[:-6].replace("__", "/")] + [r[c] for c in ("id", "correct", "letter", "finish", "provider", "cost", "out")])


def main(what, limit, url=P.URL, k=None):
    M = {m["model"]: m for m in csv.DictReader(open("results/pair2_models.csv"))}
    its = items(what); os.makedirs(G.DIR, exist_ok=True); k = k or P.key()
    P.spent[0] = sum(json.loads(l)["cost"] for f in glob.glob(G.DIR + "/*.jsonl") for l in open(f))
    with ThreadPoolExecutor(len(models(what))) as ex:
        list(ex.map(lambda m: G.run_model(M[m], its, url, k, limit), models(what)))
    if what == "full":
        write_csv(); print(f"spent {P.spent[0]:.3f} dollars"); return
    n = tot = right = none = cut = out = 0
    for m in PILOT:
        f = f"{G.DIR}/{m.replace('/', '__')}.jsonl"
        R = list({r["id"]: r for r in map(json.loads, open(f))}.values()) if os.path.exists(f) else []
        if R:
            c = lambda g: sum(map(g, R))
            print(f"{m:42s} {len(R):4d} right {100 * c(lambda r: r['correct']) / len(R):5.1f}%  no answer {c(lambda r: r['letter'] is None):3d}  cut off {c(lambda r: r['finish'] == 'length'):3d}  tokens {c(lambda r: r['out'] or 0) / len(R):6.0f}  dollars {c(lambda r: r['cost']):.4f}")
            n += len(R); right += c(lambda r: r["correct"]); none += c(lambda r: r["letter"] is None); out += c(lambda r: r["out"] or 0)
    print(f"{n} replies, {100 * right / max(n, 1):.1f}% right, {100 * none / max(n, 1):.1f}% without an answer, {out / max(n, 1):.0f} tokens; spent {P.spent[0]:.3f} dollars")


def selftest():
    import tempfile, threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    C.selftest(); its = items("pilot"); assert len(its) == 100 and len({i[0] for i in its}) == 100
    full = items("full"); assert len(full) == 1390 == len({i[0] for i in full}) and len(models("full")) == 39
    gold, n = {i[1]: i[2] for i in its}, collections.Counter()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); q = b["messages"][0]["content"]
            with P.lock: n[b["model"]] += 1; i = n[b["model"]]
            assert b["temperature"] == 0 and b["max_tokens"] == 3000 and b["provider"]["allow_fallbacks"] is False
            t = "It is \\boxed{" + (gold[q] if i % 2 else "12345.678") + "}"
            self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({"provider": "x", "choices": [{"message": {"content": t}, "finish_reason": "stop"}], "usage": {"cost": .001, "completion_tokens": 9}}).encode())
    s = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{s.server_port}/"
    with tempfile.TemporaryDirectory() as d:
        G.DIR = d + "/a"; main("pilot", 9, url, "test"); assert abs(P.spent[0] - 1.2) < 1e-6
        R = [json.loads(l) for f in glob.glob(G.DIR + "/*.jsonl") for l in open(f)]; assert len(R) == 1200 and sum(r["correct"] for r in R) == 600
        main("pilot", 9, url, "test"); assert sum(n.values()) == 1200                       # nothing is asked twice
        G.DIR = d + "/b"; main("pilot", .3, url, "test"); assert .3 <= P.spent[0] < .4 and P.stop.is_set()   # the limit holds
    print("RUN SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["selftest"]:
        selftest()
    elif a[:1] == ["full"]:
        G.DIR, G.WORKERS, P.TIMEOUT = "data/runs/math_full", 12, 400; main("full", float(a[a.index("--limit") + 1]))
    elif a[:1] == ["pilot"]:
        main("pilot", min(float(a[a.index("--limit") + 1]) if "--limit" in a else 3.0, 3.0))
    else:
        sys.exit(__doc__)
