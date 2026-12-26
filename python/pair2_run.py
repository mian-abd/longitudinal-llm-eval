"""Ask the models of the second pair, through OpenRouter. Rules: notes/analysis_rules_pair2.md.

Usage: python3 python/pair2_run.py pilot|direct|steps [--limit USD]
       python3 python/pair2_run.py selftest        fake server on this Mac, no key, no cost

Needs OPENROUTER_API_KEY in .env (never printed or stored elsewhere). Every reply is saved as it
arrives in data/runs/pair2/MODE/MODEL.jsonl, so a stopped run continues where it left off.
Stops when the total recorded cost of all runs reaches the limit (default 9 dollars).
Afterwards writes data/runs/pair2/MODE.csv: IDs, correctness, number found, cost. No text.
"""
import csv, glob, json, os, random, re, sys, threading, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "https://openrouter.ai/api/v1/chat/completions"
TIMEOUT = 120                                                                  # seconds for one reply
DIR = "data/runs/pair2"
ASK = {"direct": "Reply with only the final answer as a number. Do not show any working.",
       "steps": "Solve the problem step by step. End with a line of the form 'Answer: <number>'."}
TOKENS = {"direct": 24, "steps": 1200}
PILOT = ["meta-llama/llama-3.2-3b-instruct", "mistralai/mistral-nemo", "google/gemma-3-12b-it",
         "openai/gpt-4o-mini", "qwen/qwen-2.5-72b-instruct"]
NUM = re.compile(r"-?\$?\d[\d,]*(?:\.\d+)?")
lock, spent, stop = threading.Lock(), [0.0], threading.Event()


def value(t):
    return float(t.replace(",", "").replace("$", ""))


def read(text, mode):
    """The number a reply gives: after the last 'Answer:', else the last (steps) or first (direct)."""
    text = (text or "").replace("**", "")
    if mode == "steps" and re.search(r"answer\s*:", text, re.I):
        n = NUM.findall(re.split(r"answer\s*:", text, flags=re.I)[-1])
        if n:
            return value(n[0])
    n = NUM.findall(text)
    return value(n[0] if mode == "direct" else n[-1]) if n else None


def problems():
    by = {}
    for r in map(json.loads, open("data/items/gsm_symbolic_main.jsonl")):
        by.setdefault(r["original_id"], []).append(r)
    gold = lambda a: value(a.split("####")[-1].strip())
    assert len(by) == 100 and all(len(v) == 50 for v in by.values())
    out, rng = [], random.Random(20261225)
    for k in sorted(by):
        v = sorted(by[k], key=lambda r: r["instance"])
        q, g = v[0]["original_question"], gold(v[0]["original_answer"])
        out += [(f"{k}:original1", q, g), (f"{k}:original2", q, g)]
        out += [(f"{k}:copy{r['instance']}", r["question"], gold(r["answer"])) for r in rng.sample(v, 5)]
    return out


def key():
    for line in open(".env"):
        if line.startswith("OPENROUTER_API_KEY="):
            return line.split("=", 1)[1].strip().strip("'\"")
    sys.exit("OPENROUTER_API_KEY is not in .env")


def ask(m, mode, item, url, k):
    body = {"model": m["model"], "temperature": 0, "max_tokens": TOKENS[mode], "usage": {"include": True},
            "provider": {"order": [m["provider"]], "allow_fallbacks": False},
            "messages": [{"role": "user", "content": item[1] + ("\n\n" + ASK[mode] if ASK[mode] else "")}]}
    for t in range(6):
        if stop.is_set():
            return None
        try:
            r = urllib.request.Request(url, json.dumps(body).encode(), {"Authorization": "Bearer " + k, "Content-Type": "application/json"})
            a = json.load(urllib.request.urlopen(r, timeout=TIMEOUT))
            if a.get("choices") and not a["choices"][0].get("error"):
                return a
            err = a.get("error") or a["choices"][0].get("error")
        except urllib.error.HTTPError as e:
            err = f"{e.code} {e.read()[:600]!r}"
            if e.code == 403 and "provider_name" in err:                      # the provider refused this question, not our key
                break
            if e.code in (401, 402, 403) and "in-flight" not in err:         # in-flight: credit is only reserved, wait
                stop.set(); print("stopping:", err); return None
            if e.code in (400, 404):
                break
        except (OSError, ValueError) as e:
            err = type(e).__name__
        time.sleep(min(2 ** t, 20) + random.random())
    return {"failed": str(err)[:200]}


def run_model(m, mode, items, url, k, limit):
    path = f"{DIR}/{mode}/{m['model'].replace('/', '__')}.jsonl"
    done = {json.loads(l)["id"] for l in open(path)} if os.path.exists(path) else set()
    todo, bad = [i for i in items if i[0] not in done], []

    def one(item):
        a = ask(m, mode, item, url, k)
        if a is None:
            return
        if "failed" in a:
            bad.append(a["failed"]); return
        c, u = a["choices"][0], a.get("usage") or {}
        text = c["message"].get("content") or ""
        n = read(text, mode)
        row = {"id": item[0], "text": text, "number": n, "correct": int(n is not None and abs(n - item[2]) < 1e-6),
               "finish": c.get("finish_reason"), "provider": a.get("provider"), "cost": u.get("cost") or 0, "out": u.get("completion_tokens")}
        with lock:
            spent[0] += row["cost"]
            if spent[0] >= limit and not stop.is_set():
                stop.set(); print(f"stopping: {spent[0]:.2f} dollars reached the limit")
            open(path, "a").write(json.dumps(row) + "\n")
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(one, todo))
    rows = [json.loads(l) for l in open(path)] if os.path.exists(path) else []
    o = [r["correct"] for r in rows if ":original1" in r["id"]]
    print(f"{m['model']}: {len(rows)}/{len(items)} replies, originals {100 * sum(o) / max(len(o), 1):.0f}% correct, "
          f"no number {sum(r['number'] is None for r in rows)}, cut off {sum(r['finish'] == 'length' for r in rows)}, "
          f"failed {len(bad)} {bad[:1]}", flush=True)


def main(what, limit=9.0, url=URL, k=None):
    models = list(csv.DictReader(open("results/pair2_models.csv")))
    items = problems()
    for f in glob.glob(f"{DIR}/*/*.jsonl"):
        spent[0] += sum(json.loads(l)["cost"] for l in open(f))
    k = k or key()
    if what == "pilot":                                       # originals only: blind to the comparison
        models = [m for m in models if m["model"] in PILOT]; assert len(models) == 5
        items, modes = [i for i in items if i[0].endswith("original1")], ("direct", "steps")
    else:
        modes = (what,)
    for mode in modes:
        os.makedirs(f"{DIR}/{mode}", exist_ok=True)
        with ThreadPoolExecutor(12 if mode == "steps" else 16) as ex:   # steps reserve more credit
            list(ex.map(lambda m: run_model(m, mode, items, url, k, limit), models))
        with open(f"{DIR}/{mode}.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["model", "id", "correct", "number", "finish", "provider", "cost", "out"])
            for p in sorted(glob.glob(f"{DIR}/{mode}/*.jsonl")):
                for r in map(json.loads, open(p)):
                    w.writerow([os.path.basename(p)[:-6].replace("__", "/")] + [r[c] for c in ("id", "correct", "number", "finish", "provider", "cost", "out")])
    print(f"total spent so far: {spent[0]:.2f} dollars")


def selftest():
    global DIR
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import tempfile
    for t, m, n in (("42", "direct", 42), ("$1,234.50", "direct", 1234.5), ("no idea", "direct", None), ("3+4=7\nAnswer: 7", "steps", 7),
                    ("**Answer:** $18", "steps", 18), ("so 5 apples, 12 in total", "steps", 12), ("-3", "direct", -3), ("Answer: 20.", "steps", 20)):
        assert read(t, m) == n, (t, read(t, m))
    p = problems(); assert len(p) == 700 and len({i[0] for i in p}) == 700
    gold, seen = {}, []
    for i in p:
        gold.setdefault(i[1], i[2])

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); seen.append(b)
            if len(seen) % 17 == 0:
                self.send_response(429); self.end_headers(); return
            q = b["messages"][0]["content"].rsplit("\n\n", 1)[0]
            a = {"choices": [{"message": {"content": f"Answer: {gold[q]}"}, "finish_reason": "stop"}], "provider": "fake", "usage": {"cost": 0.001, "completion_tokens": 3}}
            self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(a).encode())

        def log_message(self, *a):
            pass
    s = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_port}/"
    with tempfile.TemporaryDirectory() as d:
        DIR = d
        main("pilot", 9, url, "test"); r = list(csv.DictReader(open(d + "/steps.csv")))
        assert len(r) == 500 and all(x["correct"] == "1" for x in r) and abs(spent[0] - 1.0) < 1e-6
        n = len(seen); spent[0] = 0; main("pilot", 9, url, "test"); assert len(seen) == n         # nothing asked twice
        spent[0] = 0; main("direct", 1.2, url, "test"); assert 1.2 <= spent[0] < 1.3              # stops at the limit
    assert all(b["provider"]["allow_fallbacks"] is False and b["temperature"] == 0 for b in seen)
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]
    selftest() if a == ["selftest"] else main(a[0], float(a[a.index("--limit") + 1]) if "--limit" in a else 9.0)
