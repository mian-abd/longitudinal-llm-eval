"""The full run of our own: 35 models, two benchmarks, both versions, both prompts. Design: notes/design_v6.md, sections 6d and 9.

Usage: python python/own_full.py plan                                   what would be asked, and the most it can cost; asks nothing
       python python/own_full.py run --benchmark bird --limit USD       asks; without --limit, without frozen rules (notes/rules_own_frozen.md) or with changed prices it does not start
       python python/own_full.py state                                  how many replies are there, lost or cut off; never a share of right answers
       python python/own_full.py try --limit USD                        two pilot questions for every model with the settings of the full run
       python python/own_full.py sample --benchmark bird                 replies for the blind second reading, without model, prompt, key or our own reading
       python python/own_full.py check --benchmark bird                  compares that reading with ours: errors by prompt, written to results/own_check_bird.csv
       python python/own_full.py grade --benchmark bird                  what is right, for the analysis; refuses unless the check has passed with the reader as it is now
       python python/own_full.py sums                                   the checksums that the frozen rules must hold
       python python/own_full.py selftest                               fake server on this computer, no key, no cost

Order: the questions are dealt at random, once and for all models, into ten parts of equal make-up. No model starts a part before all models have finished the one before, so
wherever the money ends, all models have met the same questions. Inside a part every model gets its prompts in its own random order, so no prompt is asked earlier than the
other. A run that was stopped goes on where it left off; a request that failed is asked again in the next run.

Missing replies: a question that a model never answered in one of its cells leaves that model in both arms; a model with more than 5% of its replies missing leaves. If the money
ends early, only parts count that all models have finished.
"""
import collections, csv, hashlib, json, math, os, random, re, sys, threading, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_prompts as P
import own_run as O

ROOM, PARTS, REPEAT, DEAR, DIR, RULES, ANALYSIS = 16384, 10, 200, 20, "data/runs/own/full", "notes/rules_own_frozen.md", "notes/rules_own_analysis.md"
MUST = ("python/own_prompts.py", "python/own_run.py", "python/own_full.py", "results/own_models.csv", "results/own_limits.csv", "results/own_price.csv", "data/derived/own/bird_record.csv", "data/derived/own/agieval_record.csv")
TOO_SLOW = {"518", "701", "1131"}                                                                        # BIRD: the correct query needs more than 30 seconds (log R-084)
SIZE, PLAIN, CHECK = {"bird": 300, "agieval": 600}, {"bird": 300, "agieval": 50}, "results/own_check_{}_{}.csv"       # replies per prompt for the second reading: those a program cannot vouch for, and those it can
RECORD = {"bird": "data/derived/own/bird_record.csv", "agieval": "data/derived/own/agieval_record.csv"}


# --- what is asked --------------------------------------------------------------------------------------------------------------------------------------
def pairs(Q, b):
    """Every question of the old version with all its prompts: old form with the old prompt and new form with the new prompt; if the wording changed, both forms with both prompts."""
    out = []
    for r in csv.DictReader(open(RECORD[b])):
        name = lambda v: "" if r[v] == "" else str(int(float(r[v]))) if b == "bird" else f"{r['part']}:{int(float(r[v]))}"
        o, n = name("old"), name("new")
        if o == "" or (b, "old", o) not in Q or b == "bird" and o in TOO_SLOW:
            continue
        assert n == "" and r["label"] == "removed" or Q[b, "new", n]["change"] == r["label"]
        c = [("A", "old", o)] + ([("B", "new", n)] if n else [])
        if r["label"] in ("prompt", "removed"):
            c += [("B", "old", o)] + ([("A", "new", n)] if n else [])
        out.append({"label": r["label"], "part": Q[b, "old", o]["part"], "ids": ["|".join((b,) + x) for x in c]})
    return out


def parts(P, seed=20261231):
    """Ten parts: the questions of each kind of change and each database or subject are shuffled and dealt out one after the other."""
    g, by, S, k = random.Random(seed), collections.defaultdict(list), [[] for _ in range(PARTS)], 0
    for p in P:
        by[p["label"], p["part"]].append(p)
    for key in sorted(by):
        g.shuffle(by[key])
        for p in by[key]:
            S[k % PARTS].append(p); k += 1
    return S


def dollars():
    """What the pilot says each model's full run would cost."""
    return {r["model"]: float(r["bird_usd"]) + float(r["agieval_usd"]) for r in csv.DictReader(open("results/own_price.csv"))}


def models(everyone=False):
    """The models of the pilot whose full run costs at most 20 dollars, by a rule that looks at no score (log D-053): 35 of 40, all 20 makers. Each with 16,384 tokens per reply, or as
    many as its provider allows, and never above its listed price."""
    most = {r["model"]: int(r["most"]) for r in csv.DictReader(open("results/own_limits.csv"))}
    return [dict(m, max_tokens=min(ROOM, most[m["model"]]), cap=1) for m in csv.DictReader(open("results/own_models.csv")) if everyone or dollars()[m["model"]] <= DEAR]


def prompts(Q, ids):
    return {i: O.ASK[i.split("|")[0], i.split("|")[1]](Q[tuple(i.split("|")[x] for x in (0, 2, 3))]) for i in ids}


def repeats(S, M):
    """The five cheapest models that reason before answering and the five cheapest that do not get 200 questions a second time (old form with the old prompt, new form with the new
    one): how much does a reply change when nothing changes? The questions are spread over the parts and asked together with them. Second replies end in |2 and enter no score and no verdict."""
    g = random.Random(20270101); usd = dollars(); who = {x for k in "01" for x in sorted((m["model"] for m in M if m["reasoning"] == k), key=lambda m: (usd[m], m))[:5]}
    return who, [[i + "|2" for p in g.sample([p for p in s if len(p["ids"]) > 1 and p["label"] != "removed"], REPEAT // PARTS) for i in p["ids"][:2]] for s in S]


# --- guards -------------------------------------------------------------------------------------------------------------------------------------------
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()


def prompt_sum():
    """One checksum over all prompts of the full run, so also over the question files, the databases and the search for values from which they are built."""
    Q = O.load(); h = hashlib.sha256()
    for b in ("bird", "agieval"):
        for i, m in sorted(prompts(Q, [i for p in pairs(Q, b) for i in p["ids"]]).items()):
            h.update(json.dumps([i, m], ensure_ascii=False).encode())
    return h.hexdigest()


def committed(f):
    """The day of the last commit of a file, or nothing if the file is not committed as it stands."""
    return "" if os.popen(f"git status --porcelain -- {f}").read().strip() else os.popen(f"git log -1 --format=%cs -- {f}").read().strip()


def told(f):
    """The checksums written in a rules file: {name: checksum}. The file must be committed."""
    if not os.path.exists(f):
        sys.exit(f"{f} does not exist: the rules for our own runs are not frozen")
    if not committed(f):
        sys.exit(f"{f} is not committed as it stands")
    return {n: h for h, n in re.findall(r"`?([0-9a-f]{64})`?[ |]+`?([\w./-]+)`?", open(f).read())}


def frozen():
    """The rules must hold the right checksum of every program and list that decides what is asked and how it is read, and of all prompts."""
    t = told(RULES)
    for f in MUST:
        if t.get(f) != sha(f):
            sys.exit(f"{f} is not the file that was frozen")
    if t.get("prompts") != prompt_sum():
        sys.exit("the prompts are not the ones that were frozen")


def changed_prices(M):
    """Models whose provider now asks for more than the list of the pilot, or is gone. Such a model would break the promise that a request cannot cost more than was set aside."""
    from own_models import get
    def one(m):
        e = next((e for e in get(f"models/{m['model']}/endpoints")["endpoints"] if e["tag"] == m["provider"]), None)
        now = e and (float(e["pricing"]["prompt"]) * 1e6, float(e["pricing"]["completion"]) * 1e6)
        return None if now and now[0] <= float(m["usd_per_m_in"]) + 1e-3 and now[1] <= float(m["usd_per_m_out"]) + 1e-3 else (m["model"], now)
    with ThreadPoolExecutor(8) as ex:
        return [x for x in ex.map(one, M) if x]


def paid():
    """All that this run was ever charged, lost and failed requests included."""
    return sum(json.loads(l)["paid"] for d in ("", "/failed") for f in O.glob.glob(f"{DIR}{d}/*.jsonl") for l in open(f, encoding="utf-8"))


# --- asking -------------------------------------------------------------------------------------------------------------------------------------------
def one_model(m, T, url, k, limit, width, seed):
    """All prompts of one part for one model, in its own random order. A reply is saved as it arrives."""
    name = m["model"].replace("/", "__"); path, bad = f"{DIR}/{name}.jsonl", f"{DIR}/failed/{name}.jsonl"
    done = {json.loads(l)["id"] for l in open(path, encoding="utf-8")} if os.path.exists(path) else set()
    todo = sorted(set(T) - done); random.Random(f"{seed}|{m['model']}").shuffle(todo); lost = []

    def one(i):
        if O.stop.is_set() or len(lost) >= 25 and len(lost) > len(todo) / 5:                               # a provider that fails this often is left for the next run
            return
        t = time.time(); a, cost = O.ask(m, T[i], url, k, limit); row = {"id": i, "paid": cost, "seconds": round(time.time() - t, 1), "when": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        if a is None and not cost:
            return
        ok = a is not None and "failed" not in a
        if ok:
            c, u = a["choices"][0], a.get("usage") or {}; g = c.get("message") or {}
            row.update({"text": g.get("content") or "", "thought": g.get("reasoning") or "", "finish": c.get("finish_reason"), "native": c.get("native_finish_reason"), "provider": a.get("provider"), "served": a.get("model"),
                        "cost": a["cost_counted"], "in": u.get("prompt_tokens"), "out": u.get("completion_tokens"), "reasoning": (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0})
            due = (row["in"] or 0) * float(m["usd_per_m_in"]) / 1e6 + (row["out"] or 0) * float(m["usd_per_m_out"]) / 1e6
            if a["cost_counted"] > 1.05 * due + 1e-5:                                                      # dearer than the list, although that was forbidden: the money promise no longer holds
                O.stop.set(); print(f"stopping: {m['model']} was charged {a['cost_counted']:.5f} where the list says {due:.5f}", flush=True)
        else:
            row["failed"] = (a or {}).get("failed", "stopped"); lost.append(row["failed"])
        with O.lock, open(path if ok else bad, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with ThreadPoolExecutor(width) as ex:
        list(ex.map(one, todo))
    if lost:
        print(f"   {m['model']}: failed {len(lost)} of {len(todo)}, {lost[0][:200]}", flush=True)


def run(b, limit, url=O.URL, k=None, width=8, only=None):
    """limit: for this folder in all, so also for what earlier runs were charged."""
    Q, M = O.load(), models(); assert len(M) == 35 and limit > 0
    if url == O.URL:
        frozen(); c = changed_prices(M)
        if c:
            sys.exit(f"prices or providers changed since the pilot, look first: {c}")
        k = k or O.key()
    os.makedirs(DIR + "/failed", exist_ok=True); O.stop.clear(); O.held[0] = 0.0; O.spent[0] = paid(); S = parts(pairs(Q, b)); before, start = O.used(k) if url == O.URL else 0, O.spent[0]; who, twice = repeats(S, M)
    slow = {r["model"]: float(r["seconds"]) for r in csv.DictReader(open("results/own_price.csv"))}
    for n, s in enumerate(S[:only]):
        T, T2 = prompts(Q, [i for p in s for i in p["ids"]]), prompts(Q, twice[n]); t = time.time()
        with ThreadPoolExecutor(len(M)) as ex:
            list(ex.map(lambda m: one_model(m, dict(T, **T2) if m["model"] in who else T, url, k, limit, width * (3 if slow[m["model"]] > 12 else 1), f"{b}{n}"), M))
        if url == O.URL:
            time.sleep(8); O.spent[0] = max(O.spent[0], start + O.used(k) - before)
        print(f"{b}, part {n + 1} of {PARTS}: {len(s)} questions, {len(T)} prompts per model, {(time.time() - t) / 60:.1f} minutes, {O.spent[0]:.2f} dollars in all", flush=True)
        if O.stop.is_set():
            break
    state(b)


def replies():
    return [dict(json.loads(l), model=os.path.basename(f)[:-6].replace("__", "/")) for f in sorted(O.glob.glob(DIR + "/*.jsonl")) for l in open(f, encoding="utf-8")]


def trial(limit):
    """Two questions of the pilot for every model, with the settings of the full run: does every provider take them, and does nobody charge more than the list?"""
    global DIR
    DIR = "data/runs/own/try"; Q, M = O.load(), models(True); os.makedirs(DIR + "/failed", exist_ok=True); T = O.tasks(Q); T = {i: T[i] for i in (min(i for i in T if i.startswith("bird|A")), min(i for i in T if i.startswith("agieval|B")))}
    O.stop.clear(); O.held[0] = 0.0; O.spent[0] = sum(r["paid"] for r in O.everything())
    with ThreadPoolExecutor(40) as ex:
        list(ex.map(lambda m: one_model(m, T, O.URL, O.key(), limit, 2, "try"), M))
    R = replies(); L = {m["model"]: m for m in M}; due = sum((r["in"] * float(L[r["model"]]["usd_per_m_in"]) + r["out"] * float(L[r["model"]]["usd_per_m_out"])) / 1e6 for r in R)
    print(f"{len(R)} replies from {len({r['model'] for r in R})} models; charged {sum(r['cost'] for r in R):.4f}, list {due:.4f}; {O.spent[0]:.3f} dollars for the pilot in all")


def state(b=None):
    """Counts only. Nothing here looks at what is right."""
    Q = O.load()
    for x in [b] if b else ["bird", "agieval"]:
        S = parts(pairs(Q, x)); want = [i for s in S for p in s for i in p["ids"]]; R = [r for r in replies() if r["id"].startswith(x)]; two = [r for r in R if r["id"].endswith("|2")]; R = [r for r in R if not r["id"].endswith("|2")]; n = collections.Counter(r["model"] for r in R)
        assert len({(r["model"], r["id"]) for r in R}) == len(R) and {r["id"] for r in R} <= set(want)
        gaps = sorted(((len(want) - n[m["model"]], m["model"]) for m in models()), reverse=True)
        print(f"{x}: {len(R)} of {len(gaps) * len(want)} replies; {sum(g == 0 for g, _ in gaps)} models complete; most missing: {[f'{m} {g}' for g, m in gaps[:5] if g]}")
        print(f"   asked a second time: {len(two)} of {20 * REPEAT}")
        for p in "AB":
            r = [y for y in R if y["id"].split("|")[1] == p]; print(f"   prompt {p}: {len(r)}; cut off {sum(y['finish'] == 'length' for y in r)}; no text {sum(not y['text'].strip() for y in r)}")


def plan():
    Q, M = O.load(), models()
    for b in ("bird", "agieval"):
        P = pairs(Q, b); S = parts(P); T = prompts(Q, [i for p in P for i in p["ids"]]); print(b, len(P), "questions", dict(collections.Counter(p["label"] for p in P)), len(T), "prompts per model,", len(M) * len(T), "in all; questions per part", [len(s) for s in S])
        print("   identical questions per part", [sum(p["label"] == "identical" for p in s) for s in S], "; if every reply were as long as it may be:", round(sum(O.worst(m, x) for m in M for x in T.values())), "dollars")


# --- the second reading, and what is right -------------------------------------------------------------------------------------------------------------
def plain(b, t, db=None):
    """Can a program vouch for our reading? AGIEval: the reply is a letter and nothing else. BIRD: one closed block with one query, read whole, and no other query around it."""
    t = P.unthink(t)
    if b == "agieval":
        return re.fullmatch(r"\W*(?:答案[是为]?)?\W*[A-D]\W*", t or "") is not None
    x = re.findall(r"```sql\s(.*?)```", t, re.S); w = lambda s: " ".join(s.split()).rstrip("; ")
    return len(x) == 1 and t.count("```") == 2 and ";" not in w(x[0]) and w(P.read_sql(t, db)) == w(x[0]) and not re.search(r"\bSELECT\b.*\bFROM\b", re.sub(r"```.*?```", " ", t, flags=re.S), re.I | re.S)


def ours(Q, r):
    b, _, v, n = r["id"].split("|")[:4]; return P.read_sql(r["text"], Q[b, v, n]["db_id"]) if b == "bird" else P.read_agi_strict(P.unthink(r["text"]))


def rounds(b):
    """The rounds of second reading so far, in order."""
    return sorted(O.glob.glob(f"{DIR}/blind_{b}_*"), key=lambda d: int(d.rsplit("_", 1)[1]))


def sample(b):
    """For each prompt SIZE replies that a program cannot vouch for and PLAIN that it can, shuffled, in parts for the readers. Cut-off replies are wrong by rule and are not read. No round is
    thrown away. A failed round is followed by another one on other replies only if the reader has been repaired. One exception, once: if only the width of the interval failed, a second
    sample of the same size is drawn and both are judged together. After three rounds there is no verdict on this benchmark."""
    old = rounds(b); n = len(old) + 1; pool = 0
    if old:
        if not os.path.exists(CHECK.format(b, n - 1)) or passed(b, n - 1):
            sys.exit(f"round {n - 1} has not been compared yet, or has passed")
        if n > 3:
            sys.exit("three rounds have failed: no verdict on this benchmark")
        z = list(csv.DictReader(open(CHECK.format(b, n - 1))))
        if z[0]["reader"] == sha("python/own_prompts.py"):
            if z[0]["pooled_with"] != "0" or max(float(x["error_percent"]) for x in z) > 1 or abs(float(z[0]["B_minus_A"])) >= 1:
                sys.exit("the reader has not changed since it failed: repair it first")
            pool = n - 1
    seen = {(w["model"], w["id"]) for d in old for w in json.load(open(d + "/who.json"))["who"]}; Q, g, out, N = O.load(), random.Random(f"20270102|{b}|{n}"), [], {}; d = f"{DIR}/blind_{b}_{n}"; os.makedirs(d)
    R = [r for r in replies() if r["id"].startswith(b) and not r["id"].endswith("|2") and r["finish"] != "length"]
    for p in "AB":
        x = {True: [], False: []}
        for r in R:
            if r["id"].split("|")[1] == p:
                x[plain(b, r["text"], Q[(b,) + tuple(r["id"].split("|")[2:4])].get("db_id"))].append(r)
        N[p] = {str(k): len(v) for k, v in x.items()}
        for k, m in ((False, SIZE[b]), (True, PLAIN[b])):
            y = [r for r in x[k] if (r["model"], r["id"]) not in seen]; out += [{"model": r["model"], "id": r["id"], "plain": k, "text": P.unthink(r["text"])} for r in g.sample(y, min(m, len(y)))]
    g.shuffle(out); json.dump({"all": N, "pool": pool, "reader": sha("python/own_prompts.py"), "who": [{k: v for k, v in r.items() if k != "text"} for r in out]}, open(d + "/who.json", "w")); json.dump([r["text"] for r in out], open(d + "/text.json", "w"), ensure_ascii=False)
    part, size, f = [], 0, 0
    for i, r in enumerate(out):
        t = r["text"]; t = t if len(t) <= 4200 else t[:1500] + "\n[... middle left out ...]\n" + t[-2500:]; part.append(f"=== REPLY {i} ===\n{t}\n"); size += len(t)
        if size > 60000 or i == len(out) - 1:
            open(f"{d}/part_{f}.txt", "w").write("".join(part)); part, size, f = [], 0, f + 1
    print(b, "round", n, "; replies by prompt and by whether a program can vouch for them", N, "; to read", len(out), "in", f, "parts")


def passed(b, n):
    """Did round n pass, with the reader as it is now?"""
    f = CHECK.format(b, n); return os.path.exists(f) and all(r["passed"] == "1" and r["reader"] == sha("python/own_prompts.py") for r in csv.DictReader(open(f)))


def errors(Q, b, d):
    """One round: for every reply (prompt, can a program vouch for it, signed error, was it read otherwise). A long reply is shown to the readers without its middle; where they then
    disagree with us, somebody reads the whole reply first (again.txt, answers in again.json, again without our reading)."""
    J = json.load(open(d + "/who.json")); T = json.load(open(d + "/text.json")); H = {}; W = J["who"]
    if J["reader"] != sha("python/own_prompts.py"):
        sys.exit("the reader was changed after this sample was drawn: compare it as it was, repair it afterwards")
    k3 = lambda w: (b,) + tuple(w["id"].split("|")[2:4])
    for f in O.glob.glob(d + "/read_*.json"):
        for k, v in json.load(open(f)).items():
            assert int(k) not in H; H[int(k)] = v.strip()
    assert sorted(H) == list(range(len(T))), "not every reply was read exactly once"; mine = [ours(Q, dict(w, text=t)) for w, t in zip(W, T)]
    G = O.gold_rows(Q, sorted({k3(w) for w in W})) if b == "bird" else {}; ok = lambda s, w: O.grade((Q[k3(w)]["db_id"], s, G[k3(w)]))[0] if b == "bird" else s == Q[k3(w)]["label"]
    e = lambda i: int(ok(mine[i], W[i])) - int(ok(H[i], W[i])) if mine[i] != H[i] else 0
    long = [i for i, t in enumerate(T) if len(t) > 4200 and e(i)]; f = d + "/again.json"
    if long:
        whole = json.load(open(f)) if os.path.exists(f) else {}
        if set(whole) != {str(i) for i in long}:
            open(d + "/again.txt", "w").write("".join(f"=== REPLY {i} ===\n{T[i]}\n" for i in long)); sys.exit(f"{len(long)} long replies have to be read whole first: {d}/again.txt")
        H.update({int(i): v.strip() for i, v in whole.items()})
    return J, [(w["id"].split("|")[1], w["plain"], e(i), mine[i] != H[i]) for i, w in enumerate(W)]


def check(b, show=True):
    """The readers' files read_*.json hold {"number": answer}; a letter, or a query, or "" for none or several. Only errors that change right or wrong count. Shares are weighted back to
    all replies of the prompt. Passed: at most 1% in each prompt, and the 90% interval of (B minus A) of the signed errors inside one point either way. One comparison for each round."""
    Q, d = O.load(), rounds(b)[-1]; n = int(d.rsplit("_", 1)[1])
    if os.path.exists(CHECK.format(b, n)):
        sys.exit(f"round {n} has been compared; its result stands")
    J, X = errors(Q, b, d); X = X + errors(Q, b, d.rsplit("_", 1)[0] + f"_{J['pool']}")[1] if J["pool"] else X; out, tot = [], {}
    for p in "AB":
        N = J["all"][p]; bad = net = var = 0.0; mine = [x for x in X if x[0] == p]
        for k in (False, True):
            x = [e for _, v, e, _ in mine if v == k]
            if x:
                w = N[str(k)] / sum(N.values()); q = (sum(map(abs, x)) + .5) / (len(x) + 1); bad += w * sum(map(abs, x)) / len(x); net += w * sum(x) / len(x); var += w * w * q * (1 - q) / len(x)
        tot[p] = (bad, net, var); out.append([b, n, J["pool"], p, sum(N.values()), len(mine), sum(x[3] for x in mine), sum(abs(x[2]) for x in mine), round(100 * bad, 3), round(100 * net, 3)])
    dif, half = 100 * (tot["B"][1] - tot["A"][1]), 164.5 * math.sqrt(tot["A"][2] + tot["B"][2]); good = max(tot["A"][0], tot["B"][0]) <= .01 and abs(dif) + half < 1
    with open(CHECK.format(b, n), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["benchmark", "round", "pooled_with", "prompt", "replies", "read", "read_otherwise", "errors", "error_percent", "net_percent", "B_minus_A", "half_width_90", "passed", "reader"])
        w.writerows([r + [round(dif, 3), round(half, 3), int(good), sha("python/own_prompts.py")] for r in out])
    if show:
        print(open(CHECK.format(b, n)).read())
    return good


def may_grade(b):
    """The second reading has passed with the reader as it is now, the rules are at least a day old, and the program that computes the results is written and frozen as well."""
    if not rounds(b) or not passed(b, len(rounds(b))):
        sys.exit("the second reading has not been done, or has not passed with the reader as it is now")
    S = told(ANALYSIS)
    if len(re.findall(r"[0-9a-f]{64}", open(ANALYSIS).read())) != len(S) or not any(n.endswith((".R", ".py")) and n not in MUST for n in S):        # an empty file, or one that cannot be read, freezes nothing
        sys.exit(f"{ANALYSIS} must name the program of the analysis, each line with the checksum first and then the file")
    for name, h in S.items():
        if not os.path.exists(name) or sha(name) != h:
            sys.exit(f"{name} is not the program that was frozen")
    if max(committed(RULES), committed(ANALYSIS)) >= time.strftime("%Y-%m-%d"):
        sys.exit("no result on the day the rules were frozen")


def grade(b):
    """One row for each reply: right by our reader, right by the official one, cut off. The file stays in data/ and nothing is printed but counts."""
    may_grade(b)
    Q = O.load(); R = [r for r in replies() if r["id"].startswith(b)]; J, G = [], O.gold_rows(Q, sorted({tuple(r["id"].split("|")[x] for x in (0, 2, 3)) for r in R})) if b == "bird" else {}
    for r in R:
        _, p, v, n = r["id"].split("|")[:4]; q = Q[b, v, n]; t = P.unthink(r["text"])
        r["reads"] = (ours(Q, r), (P.read_bird_old if p == "A" else P.read_bird_new)(r["text"]) if b == "bird" else (P.read_agi_old if p == "A" else P.read_agi_new)(t, q["part"])); r["key"] = (b, v, n)
    if b == "bird":
        J = sorted({(k,) + (s,) for r in R for k in [r["key"]] for s in r["reads"]})                         # the same query for the same question is run once
        with ProcessPoolExecutor(8) as ex:
            Z = dict(zip(J, ex.map(O.grade, [(Q[k]["db_id"], s, G[k]) for k, s in J], chunksize=16)))
        for j in [j for j in J if Z[j][1] == "time"]:                                                         # once more alone, so that no verdict hangs on how busy the computer was
            Z[j] = O.grade((Q[j[0]]["db_id"], j[1], G[j[0]]))
    with open(f"{DIR}/graded_{b}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "id", "prompt", "version", "question", "second", "cut_off", "right", "right_official"])
        for r in R:
            _, p, v, n = r["id"].split("|")[:4]; cut = r["finish"] == "length"
            w.writerow([r["model"], r["id"], p, v, n, int(r["id"].endswith("|2")), int(cut)] + [int(not cut and (Z[r["key"], s][0] if b == "bird" else s == Q[r["key"]]["label"])) for s in r["reads"]])
    print(b, len(R), "replies graded")


# --- self-test ----------------------------------------------------------------------------------------------------------------------------------------
def selftest():
    global DIR, CHECK, SIZE, PLAIN, RULES, ANALYSIS, committed
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import tempfile
    Q, seen, M = O.load(), [], {m["model"]: m for m in models()}
    B, A = pairs(Q, "bird"), pairs(Q, "agieval"); count = lambda P: dict(collections.Counter(p["label"] for p in P))
    assert count(B) == {"identical": 956, "prompt": 410, "key": 165} and count(A) == {"identical": 320, "prompt": 215, "key": 9, "removed": 38}, (count(B), count(A))
    assert sum(len(p["ids"]) for p in B) == 3882 and sum(len(p["ids"]) for p in A) == 1594 and all(len(set(p["ids"])) == len(p["ids"]) == {"identical": 2, "key": 2, "prompt": 4, "removed": 2}[p["label"]] for p in A + B)
    for P in (A, B):
        S = parts(P); assert S == parts(P) and sorted(i for s in S for p in s for i in p["ids"]) == sorted(i for p in P for i in p["ids"])
        for l in count(P):
            n = [sum(p["label"] == l for p in s) for s in S]; assert max(n) - min(n) <= 4, (l, n)
    assert sorted(m["max_tokens"] for m in M.values())[:6] == [4000, 5120, 5120, 8192, 8192, 16384]
    same = {json.dumps(m) for m in prompts(Q, [i for p in A[:40] for i in p["ids"]]).values()}; assert len(same) == sum(len(p["ids"]) for p in A[:40])

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            q = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            with O.lock:
                seen.append(q); n = len(seen)
            m = M[q["model"]]; dear = q["model"] == trick[0]
            if q["model"] == "openai/gpt-oss-20b":
                code, z = 404, b"no such model"
            elif n % 29 == 0:
                code, z = 429, b"slow down"
            else:
                code, z = 200, json.dumps({"model": q["model"], "choices": [{"message": {"content": "A", "reasoning": "x"}, "finish_reason": "length" if n % 50 == 0 else "stop"}], "usage": {"cost": (5 * float(m["usd_per_m_in"]) + 300 * float(m["usd_per_m_out"])) / 1e6 * (2 if dear else 1), "prompt_tokens": 5, "completion_tokens": 300}}).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(z))); self.end_headers(); self.wfile.write(z)

        def log_message(self, *a):
            pass

    class Server(ThreadingHTTPServer):
        request_queue_size = 512
    trick = [""]; s = Server(("127.0.0.1", 0), H); threading.Thread(target=s.serve_forever, daemon=True).start(); url = f"http://127.0.0.1:{s.server_port}/"
    with tempfile.TemporaryDirectory() as d:
        DIR = d + "/full"; run("agieval", 400, url, "test", 2, 1); R = replies(); ids = {i for p in parts(A)[0] for i in p["ids"]}; who, two = repeats(parts(A), list(M.values())); gone = "openai/gpt-oss-20b" in who
        assert len(M) == 35 and len({m["family"] for m in M.values()}) == 20 and len(who) == 10 and [len(x) for x in two] == [REPEAT // PARTS * 2] * PARTS and all(i[:-2] in {j for p in parts(A)[n] for j in p["ids"]} for n, x in enumerate(two) for i in x)
        assert {r["id"] for r in R} == ids | set(two[0]) and len(R) == 34 * len(ids) + (10 - gone) * len(two[0]) and all(r["thought"] == "x" and r["served"] == r["model"] for r in R), (len(R), len(ids))
        assert abs(O.spent[0] - paid()) < 1e-6 and abs(paid() - sum(r["cost"] for r in R)) < 1e-6
        n = len(seen); run("agieval", 400, url, "test", 2, 1); assert all(q["model"] == "openai/gpt-oss-20b" for q in seen[n:])                                     # nothing twice
        first = [q["messages"] for q in seen if q["model"] == "qwen/qwen4-35b-a3b"][:len(ids) // 2]; T = {json.dumps(v): i for i, v in prompts(Q, ids).items()}; first = [x for x in first if json.dumps(x) in T]; a = sum(T[json.dumps(x)].split("|")[1] == "A" for x in first)
        assert .3 < a / len(first) < .7, a                                                                                                                          # both prompts from the start
        keep = RULES, ANALYSIS, committed; CHECK = d + "/check_{}_{}.csv"; RULES, ANALYSIS = d + "/rules.md", d + "/analysis.md"; day = ["2026-01-01"]; committed = lambda f: day[0]; right = lambda i: Q[tuple(i.split("|")[x] for x in (0, 2, 3))]                          # from here on: replies whose reading and marks are known
        for b, S0 in (("agieval", A), ("bird", B)):
            DIR = f"{d}/known_{b}"; os.makedirs(DIR); I = [i for p in S0 for i in p["ids"]]; SIZE, PLAIN, coin = {b: 150}, {b: 150}, random.Random(5); open(ANALYSIS, "w").write("")
            with open(DIR + "/x-ai__grok-4.3.jsonl", "w", encoding="utf-8") as f:
                for n, i in enumerate(I):
                    q = right(i); good = n % 3 > 0; simple = coin.random() < .5; a = (q["label"] if good else "ABCD"["BCDA".index(q["label"])]) if b == "agieval" else (q["SQL"] if good else "SELECT 'no'")
                    t = (a if simple else f"我们逐一分析。\n答案：{a}\n") if b == "agieval" else (f"```sql\n{a}\n```" if simple else f"First SELECT x FROM y.\n```sql\n{a}\n```\nDone.")
                    f.write(json.dumps({"id": i, "text": t, "finish": "length" if n % 10 == 9 else "stop"}, ensure_ascii=False) + "\n")
            try:
                grade(b); raise AssertionError("graded without the second reading")
            except SystemExit:
                pass
            sample(b); W = json.load(open(f"{DIR}/blind_{b}_1/who.json"))["who"]; X = json.load(open(f"{DIR}/blind_{b}_1/text.json")); truth = {str(n): ours(Q, dict(w, text=t)) for n, (w, t) in enumerate(zip(W, X))}
            assert not any(w["model"] in open(f).read() or w["id"] in open(f).read() for f in O.glob.glob(f"{DIR}/blind_{b}_1/part_*.txt") for w in W[:3]) and {w["plain"] for w in W} == {True, False}
            for w, k in zip(W, truth):                                                                # round 1: a reader that disagrees on every reply under B
                if w["id"].split("|")[1] == "B":
                    truth[k] = "" if truth[k] else "A"
            json.dump(truth, open(f"{DIR}/blind_{b}_1/read_0.json", "w")); assert not check(b, False); z = list(csv.DictReader(open(CHECK.format(b, 1)))); assert z[0]["errors"] == "0" and int(z[1]["errors"]) > 100, z
            for again, why in ((lambda: check(b, False), "its result stands"), (lambda: grade(b), "has not passed")):
                try:
                    again(); raise AssertionError(why)
                except SystemExit as e:
                    assert why in str(e), e
            f1, keep_file = CHECK.format(b, 1), open(CHECK.format(b, 1)).read(); mine = sha("python/own_prompts.py")
            def refused(why, act):
                try:
                    act()
                except SystemExit as e:
                    assert why in str(e), e; return
                raise AssertionError(why)
            refused("repair it first", lambda: sample(b)); open(f1, "w").write(keep_file.replace(mine, "0" * 64))                                        # drawing again until it passes is not possible; after a repair it is
            sample(b); W2 = json.load(open(f"{DIR}/blind_{b}_2/who.json"))["who"]; X = json.load(open(f"{DIR}/blind_{b}_2/text.json")); assert not {w["id"] for w in W} & {w["id"] for w in W2} and len(W2) == 600, len(W2)      # other replies
            truth = {str(n): ours(Q, dict(w, text=t)) for n, (w, t) in enumerate(zip(W2, X))}; json.dump(truth, open(f"{DIR}/blind_{b}_2/read_0.json", "w"))
            if b == "agieval":                                                                        # only the width fails: once, a second sample is judged together with the first; then never again without a repair
                SIZE, PLAIN = {b: 40}, {b: 40}; full = DIR; DIR = d + "/narrow"; os.makedirs(DIR); open(DIR + "/x-ai__grok-4.3.jsonl", "w").write(open(full + "/x-ai__grok-4.3.jsonl").read()); cf = CHECK; CHECK = d + "/narrow_{}_{}.csv"
                for m in (1, 2):
                    sample(b); D = f"{DIR}/blind_{b}_{m}"; J = json.load(open(D + "/who.json")); assert J["pool"] == m - 1
                    for x in range(1, m + 1):                                                         # a reader repaired after a sample was drawn is not judged on it, nor on the round it is pooled with
                        w = f"{DIR}/blind_{b}_{x}/who.json"; w0 = open(w).read(); open(w, "w").write(w0.replace(mine, "0" * 64)); json.dump({str(i): "" for i in range(len(J["who"]))}, open(D + "/read_0.json", "w")) if x == 1 else None
                        refused("changed after this sample", lambda: check(b, False)); open(w, "w").write(w0)
                    json.dump({str(i): ours(Q, dict(w, text=t)) for i, (w, t) in enumerate(zip(J["who"], json.load(open(D + "/text.json"))))}, open(D + "/read_0.json", "w")); assert not check(b, False)
                assert [r["read"] for r in csv.DictReader(open(CHECK.format(b, 2)))] == ["160", "160"]; refused("repair it first", lambda: sample(b)); open(CHECK.format(b, 3), "w").write(open(CHECK.format(b, 2)).read().replace(mine, "0" * 64)); os.makedirs(f"{DIR}/blind_{b}_3")
                refused("three rounds", lambda: sample(b)); DIR, CHECK, SIZE, PLAIN = full, cf, {b: 150}, {b: 150}
                D = f"{DIR}/blind_{b}_2"; T0 = open(D + "/text.json").read(); X0 = json.loads(T0); i = next(i for i, w in enumerate(W2) if truth[str(i)] == right(w["id"])["label"]); X0[i] = "长" * 5000 + "\n" + X0[i]; json.dump(X0, open(D + "/text.json", "w"))
                json.dump(dict(truth, **{str(i): ""}), open(D + "/read_0.json", "w")); refused("read whole first", lambda: check(b, False)); assert X0[i] in open(D + "/again.txt").read(); json.dump({str(i): truth[str(i)]}, open(D + "/again.json", "w"))      # a long reply is read whole before it counts
            assert check(b, False); z = list(csv.DictReader(open(CHECK.format(b, 2)))); assert all(r["errors"] == "0" and r["B_minus_A"] == "0.0" and r["passed"] == "1" for r in z), z                 # the same reading passes
            plan = "python/own_record.py"; h = sha(plan)                                              # stands in for the program of the analysis
            for t in ("", "The program will be written later.\n", f"| `{plan}` | `{h}` |\n", f"{sha(MUST[1])} {MUST[1]}\n", f"{h} {plan}\n| `R/own_tests.R` | `{h}` |\n", f"{h} results/own_limits.csv\n"):
                open(ANALYSIS, "w").write(t)                                                          # nothing, only words, the name first, no program of the analysis, one of two unreadable, a table
                try:
                    grade(b); raise AssertionError(f"graded with the analysis file {t!r}")
                except SystemExit as e:
                    assert "must name the program" in str(e), e
            for n in (1, 2, 3):                                                                       # not on the day of the freeze, not with another analysis, not with another reader
                day[0] = time.strftime("%Y-%m-%d") if n == 1 else "2026-01-01"; open(ANALYSIS, "w").write(("0" * 64 if n == 2 else sha(plan)) + " " + plan); keep_file = open(CHECK.format(b, 2)).read()
                if n == 3:
                    open(CHECK.format(b, 2), "w").write(keep_file.replace(sha("python/own_prompts.py"), "0" * 64))
                try:
                    grade(b); raise AssertionError(f"graded, case {n}")
                except SystemExit as e:
                    assert ["day the rules", "not the program", "reader as it is now"][n - 1] in str(e), e
                open(CHECK.format(b, 2), "w").write(keep_file)
            open(ANALYSIS, "w").write(sha(plan) + " " + plan); grade(b); z = list(csv.DictReader(open(f"{DIR}/graded_{b}.csv")))
            assert len(z) == len(I) and all(r["right"] == str(int(n % 3 > 0 and n % 10 != 9)) for n, r in enumerate(z)), [(n, r) for n, r in enumerate(z) if r["right"] != str(int(n % 3 > 0 and n % 10 != 9))][:3]
        S1 = {f: sha(f) for f in MUST}; S1["prompts"] = prompt_sum(); text = "".join(f"| `{h}` | `{f}` |\n" for f, h in S1.items()); open(RULES, "w").write(text); frozen()                                 # the frozen files pass, any change does not
        for f in S1:
            open(RULES, "w").write(text.replace(S1[f], "0" * 64))
            try:
                frozen(); raise AssertionError(f"{f} may change")
            except SystemExit as e:
                assert "frozen" in str(e)
        RULES, ANALYSIS, committed = keep
        DIR = d + "/small"; run("agieval", .4, url, "test", 2, 1); assert O.stop.is_set() and paid() <= .4 and 0 < len(replies()) < len(R)                         # the limit holds
        trick[0] = "x-ai/grok-4.3"; DIR = d + "/dear"; run("agieval", 400, url, "test", 2, 1); assert O.stop.is_set() and len(replies()) < len(R)                    # a price that has changed stops the run
    assert all(q["provider"]["max_price"] == {"prompt": float(M[q["model"]]["usd_per_m_in"]), "completion": float(M[q["model"]]["usd_per_m_out"])} and q["provider"]["allow_fallbacks"] is False and q["temperature"] == 0 and q["max_tokens"] == M[q["model"]]["max_tokens"] for q in seen)
    if not os.path.exists(RULES):
        try:
            run("agieval", 1); raise AssertionError("started without frozen rules")
        except SystemExit as e:
            assert "not frozen" in str(e)
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda n: a[a.index(n) + 1] if n in a else sys.exit(f"{n} is missing")
    {"plan": plan, "state": state, "selftest": selftest, "run": lambda: run(opt("--benchmark"), float(opt("--limit"))), "try": lambda: trial(float(opt("--limit"))), "sample": lambda: sample(opt("--benchmark")),
     "check": lambda: check(opt("--benchmark")), "grade": lambda: grade(opt("--benchmark")), "sums": lambda: print("".join(f"| `{h}` | `{f}` |\n" for f, h in [(f, sha(f)) for f in MUST] + [("prompts", prompt_sum())]))}[a[0]]()
