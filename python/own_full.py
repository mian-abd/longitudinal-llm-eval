"""The full run of our own: 27 models, two benchmarks, both versions, both prompts. Design: notes/design_v6.md, sections 6d and 9.

Usage: python python/own_full.py plan                                   what would be asked, and the most it can cost; asks nothing
       python python/own_full.py run --benchmark bird --limit USD       asks; without frozen rules (notes/rules_own_frozen.md), above the agreed limit or with changed prices it does not start
       python python/own_full.py prices                                 before the first request, or when a price has changed: who stays at today's prices; writes results/own_day.csv
       python python/own_full.py buy --benchmarks bird,agieval --limit USD --why REASON   the one decision: what is bought, and the amount the owner agreed to; writes results/own_bought.csv, to be committed
       python python/own_full.py close                                  nothing more is bought (--never BENCHMARK --why REASON for one that was never asked); only now a sample is drawn and replies are graded; to be committed
       python python/own_full.py drop --benchmark agieval --why REASON  gives up a benchmark that can get no verdict (too few replies, no repair of the reader), before anything is graded
       python python/own_full.py state                                  how many replies are there, lost or cut off; never a share of right answers
       python python/own_full.py try --limit USD                        two pilot questions for every model with the settings of the full run
       python python/own_full.py sample --benchmark bird                 replies for the blind second reading, without model, prompt, key or our own reading
       python python/own_full.py check --benchmark bird                  compares that reading with ours: errors by prompt, written to results/own_check_bird_1.csv
       python python/own_full.py grade --benchmark bird                  what is right, for the tests; refuses unless the buying is closed, the check has passed with the reader as it is now, and every program is the frozen one
       python python/own_full.py sums                                   the checksums that the frozen rules must hold
       python python/own_full.py selftest                               fake server on this computer, no key, no cost

Order: the questions are dealt at random, once and for all models, into ten parts of equal make-up. No model starts a part before all models have finished the one before, so
wherever the money ends, all models have met the same questions. Inside a part every model gets its prompts in its own random order, so no prompt is asked earlier than the
other. A run that was stopped goes on where it left off; a request that failed is asked again in the next run.

Missing replies: a question that a model never answered in one of its cells leaves that model in all arms; a model with more than 5% of its replies missing leaves. If the money
ends early, the first parts count, as many as at least 24 models from 15 makers have answered to 95%. R/own_tests.R does both.

Prices: the pilot's list decides who is asked. On the day of buying `prices` reads the list again. A model leaves if its full run would now cost more than 5 dollars (the pilot's estimate
times the larger of the two price ratios), or if its provider is still gone a day later. Nobody enters, whatever got cheaper.
"""
import collections, csv, hashlib, json, math, os, random, re, sys, threading, time, unicodedata
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import own_prompts as P
import own_run as O

ROOM, PARTS, REPEAT, DEAR, DIR, RULES = 16384, 10, 200, 5, "data/runs/own/full", "notes/rules_own_frozen.md"
DAY, FLOOR, MAKERS = "results/own_day.csv", 24, 15                                                         # prices on the day of buying; the fewest models and makers
BOUGHT = "results/own_bought.csv"                                                                        # what is bought, in one decision; once it is closed nothing more is bought, and only then a reply is graded
MUST = ("python/own_prompts.py", "python/own_run.py", "python/own_full.py", "results/own_models.csv", "results/own_limits.csv", "results/own_price.csv", "data/derived/own/bird_record.csv", "data/derived/own/agieval_record.csv",
        "R/own_tests.R", "R/revision_measures.R", "R/linking_functions.R")                                # the last three: the tests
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
    for p, u in zip(out, units(Q, b, out)):
        p["unit"] = u
    return out


def units(Q, b, S):
    """What the standard error treats as one: a database of BIRD; in AGIEval a question together with every other one whose old or new text is the same up to spaces and punctuation."""
    if b == "bird":
        return [p["part"] for p in S]
    at, up = {}, list(range(len(S)))
    def top(i):
        while up[i] != i:
            i = up[i]
        return i
    for n, p in enumerate(S):
        for v, k in {k3(i)[1:]: k3(i) for i in p["ids"]}.items():
            t = v[0], re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", O.ASK[b, "B"](Q[k])[-1]["content"])).lower(); up[top(n)] = top(at.setdefault(t, n))
    return [f"q{top(n)}" for n in range(len(S))]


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
    """The models of the pilot whose full run costs at most 5 dollars, by a rule that looks at no score (log D-054): 27 of 40, from 17 makers. Each with 16,384 tokens per reply, or as
    many as its provider allows, and never above its listed price: the pilot's, or that of the day of buying once results/own_day.csv is written."""
    most = {r["model"]: int(r["most"]) for r in csv.DictReader(open("results/own_limits.csv"))}
    M = [dict(m, max_tokens=min(ROOM, most[m["model"]]), cap=1) for m in csv.DictReader(open("results/own_models.csv")) if everyone or dollars()[m["model"]] <= DEAR]
    if everyone or not os.path.exists(DAY):
        return M
    day = {r["model"]: r for r in csv.DictReader(open(DAY))}
    return [dict(m, usd_per_m_in=day[m["model"]]["usd_per_m_in"], usd_per_m_out=day[m["model"]]["usd_per_m_out"]) for m in M if day[m["model"]]["stays"] == "1"]


def listed(m):
    """What the model's provider asks for now, in dollars per million tokens read and written, or nothing if it is gone."""
    from own_models import get
    e = next((e for e in get(f"models/{m['model']}/endpoints")["endpoints"] if e["tag"] == m["provider"]), None)
    return e and (float(e["pricing"]["prompt"]) * 1e6, float(e["pricing"]["completion"]) * 1e6)


def prices(look=None, now=None):
    """Who stays at the prices of today. stays: 1, 0, or "waits" for a provider that is gone: it leaves if it is still gone a day later. A model that has left does not come back, and a
    price only goes up here, so that no request can cost more than was set aside for it."""
    global DAY
    now, look, f = now or time.time(), look or listed, DAY; old = {r["model"]: r for r in csv.DictReader(open(f))} if os.path.exists(f) else {}; DAY = ""; M = models(); DAY = f; usd, out = dollars(), []
    with ThreadPoolExecutor(8) as ex:
        L = list(ex.map(look, M))
    for m, l in zip(M, L):
        p0 = float(m["usd_per_m_in"]), float(m["usd_per_m_out"]); o = old.get(m["model"], {"stays": "1", "usd_per_m_in": p0[0], "usd_per_m_out": p0[1], "gone_since": ""}); p = [float(o["usd_per_m_in"]), float(o["usd_per_m_out"])]
        if o["stays"] == "0":
            out.append(o); continue
        since = "" if l else o["gone_since"] or str(int(now)); p = [max(a, b) for a, b in zip(p, l or p)]; cost = usd[m["model"]] * max(p[0] / p0[0], p[1] / p0[1])
        stays = "0" if cost > DEAR or since and now - int(since) >= 86400 else "waits" if since else "1"
        out.append({"model": m["model"], "stays": stays, "usd_per_m_in": round(p[0], 6), "usd_per_m_out": round(p[1], 6), "usd_at_most": round(cost, 2), "gone_since": since, "why": "" if stays == "1" else "too dear now" if cost > DEAR else "provider gone"})
    with open(f, "w", newline="") as h:
        w = csv.DictWriter(h, ["model", "stays", "usd_per_m_in", "usd_per_m_out", "usd_at_most", "gone_since", "why"]); w.writeheader(); w.writerows(out)
    S = [r for r in out if r["stays"] == "1"]; fam = {m["model"]: m["family"] for m in M}
    print(f"{len(S)} models from {len({fam[r['model']] for r in S})} makers stay; not: {[(r['model'], r['stays'], r['why']) for r in out if r['stays'] != '1']}; dearer than in the pilot: {[r['model'] for r in S if float(r['usd_at_most']) > usd[r['model']] + .005]}")
    return out


def buy(bs, limit, why):
    """The one decision: which benchmarks, the amount the owner agreed to, and the reason. After the first answer only the amount may be raised, and only until the buying is closed."""
    old = list(csv.DictReader(open(BOUGHT))) if os.path.exists(BOUGHT) else []; assert why.strip() and limit > 0 and set(bs) <= {"bird", "agieval"} and "bird" in bs, bs
    if old and old[0]["closed"]:
        sys.exit("the buying is closed: nothing more is bought")
    if replies() and {r["benchmark"] for r in old} != set(bs):
        sys.exit("what is bought was decided before the first answer")
    write_bought([{"benchmark": b, "limit_usd": limit, "decided": time.strftime("%Y-%m-%d"), "closed": "", "no_verdict": "", "why": why} for b in ("bird", "agieval") if b in bs])


def write_bought(R):
    with open(BOUGHT, "w", newline="") as f:
        w = csv.DictWriter(f, ["benchmark", "limit_usd", "decided", "closed", "no_verdict", "why"]); w.writeheader(); w.writerows(R)


def bought(closed):
    """What is bought, {benchmark: limit}; once closed, only what was asked. Stops unless the decision is committed, and unless it is closed (or still open) as asked."""
    R = list(csv.DictReader(open(BOUGHT))) if os.path.exists(BOUGHT) and committed(BOUGHT) else sys.exit(f"{BOUGHT} is missing or not committed: decide first what is bought")
    if bool(R[0]["closed"]) != closed:
        sys.exit("the buying is not closed yet: no sample and no grade before that" if closed else "the buying is closed: nothing more is bought")
    return {r["benchmark"]: float(r["limit_usd"]) for r in R if not r["no_verdict"]}


def close(never="", why=""):
    """No more answers. A bought benchmark that was never asked, because the money or the models ran out, must be named with the reason: it gets no verdict, and the other one can still be graded."""
    B = bought(False); n = collections.Counter(r["id"].split("|")[0] for r in replies())
    if [b for b in B if not n[b]] != [b for b in B if b == never and why] or not any(n[b] for b in B):
        sys.exit(f"nothing asked yet for {[b for b in B if not n[b]]}; to close all the same: close --never BENCHMARK --why REASON")
    write_bought([dict(r, closed=time.strftime("%Y-%m-%d"), no_verdict="never asked: " + why if r["benchmark"] == never else "") for r in csv.DictReader(open(BOUGHT))]); print("closed:", dict(n), "replies")


def drop(b, why):
    """A bought benchmark whose replies are too few for a verdict, or whose reader failed and cannot be repaired, is given up, so that the other one can go on. Only before anything is graded."""
    B = bought(True)
    if b not in B or not why.strip() or passed(b, len(rounds(b))) or O.glob.glob(DIR + "/graded_*.csv"):
        sys.exit(f"{b} cannot be given up: it was not asked, its reader has passed, something is graded, or there is no reason")
    write_bought([dict(r, no_verdict="given up: " + why) if r["benchmark"] == b else r for r in csv.DictReader(open(BOUGHT))])


def enough(M):
    return len(M) >= FLOOR and len({m["family"] for m in M}) >= MAKERS


def prompts(Q, ids):
    return {i: O.ASK[i.split("|")[0], i.split("|")[1]](Q[tuple(i.split("|")[x] for x in (0, 2, 3))]) for i in ids}


def repeats(S, M):
    """The five cheapest models that reason before answering and the five cheapest that do not get 200 questions a second time (old form with the old prompt, new form with the new
    one): how much does a reply change when nothing changes? The questions are spread over the parts and asked together with them. Second replies end in |2 and enter no score and no verdict."""
    g = random.Random(20270101); usd = dollars(); who = {x for k in "01" for x in sorted((m["model"] for m in M if m["reasoning"] == k), key=lambda m: (usd[m], m))[:5]}
    return who, [[i + "|2" for p in g.sample([p for p in s if len(p["ids"]) > 1 and p["label"] != "removed"], REPEAT // PARTS) for i in p["ids"][:2]] for s in S]


k3 = lambda i: tuple(i.split("|")[x] for x in (0, 2, 3))                                                  # question of a prompt: benchmark, version, number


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
    """Models whose provider now asks for more than the list of the day of buying, or is gone. Such a model would break the promise that a request cannot cost more than was set aside."""
    def one(m):
        now = listed(m); return None if now and now[0] <= float(m["usd_per_m_in"]) + 1e-3 and now[1] <= float(m["usd_per_m_out"]) + 1e-3 else (m["model"], now)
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
    Q, M = O.load(), models(); assert limit > 0
    if url == O.URL:
        frozen(); B = bought(False)
        if b not in B or limit > B[b]:
            sys.exit(f"{b} with a limit of {limit} dollars was not agreed: {B}")
        if not os.path.exists(DAY) or not committed(DAY) or any(r["stays"] == "waits" for r in csv.DictReader(open(DAY))):
            sys.exit(f"{DAY} is missing, not committed, or waits for a provider: run prices first")
        if not enough(M):
            sys.exit(f"only {len(M)} models are left: the rules ask for {FLOOR} from {MAKERS} makers")
        c = changed_prices(M)
        if c:
            sys.exit(f"prices or providers changed since {DAY} was written, run prices again: {c}")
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


def readings(b, seen={}):
    """A checksum of what our reader finds in every reply of this benchmark. A round of second reading is bound to it: a repair that changes no reading here leaves the round valid."""
    F = sorted(O.glob.glob(DIR + "/*.jsonl")); key = b, sha("python/own_prompts.py"), tuple((f, os.path.getsize(f)) for f in F)
    if key not in seen:
        Q = O.load(); seen[key] = hashlib.sha256(json.dumps(sorted([r["model"], r["id"], ours(Q, r)] for r in replies() if r["id"].startswith(b))).encode()).hexdigest()
    return seen[key]


def failures(b):
    """Rounds that did not pass when they were compared. A round that had passed and has to be repeated because the reader was repaired since does not count."""
    for d in rounds(b)[:-1]:
        if not os.path.exists(CHECK.format(b, d.rsplit("_", 1)[1])):
            sys.exit(f"the result of an earlier round is missing: {d}")
    return sum(any(r["passed"] != "1" for r in csv.DictReader(open(f))) for f in O.glob.glob(CHECK.format(b, "*")))


def sample(b):
    """For each prompt SIZE replies that a program cannot vouch for and PLAIN that it can, shuffled, in parts for the readers. Cut-off replies are wrong by rule and are not read. No round is
    thrown away. A failed round is followed by another one on other replies only if the reader has been repaired; a passed one only if a repair has changed readings here. One exception, once: if only the width of the interval failed, a second
    sample of the same size is drawn and both are judged together. After three failed rounds there is no verdict on this benchmark."""
    if b not in bought(True):
        sys.exit(f"{b} was not bought, or never asked")
    old = rounds(b); n = len(old) + 1; pool = 0
    if old:
        if not os.path.exists(CHECK.format(b, n - 1)) or passed(b, n - 1):
            sys.exit(f"round {n - 1} has not been compared yet, or has passed")
        if failures(b) >= 3:
            sys.exit("three rounds have failed: no verdict on this benchmark")
        z = list(csv.DictReader(open(CHECK.format(b, n - 1))))
        if z[0]["reader"] == readings(b):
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
    g.shuffle(out); json.dump({"all": N, "pool": pool, "reader": readings(b), "who": [{k: v for k, v in r.items() if k != "text"} for r in out]}, open(d + "/who.json", "w")); json.dump([r["text"] for r in out], open(d + "/text.json", "w"), ensure_ascii=False)
    part, size, f = [], 0, 0
    for i, r in enumerate(out):
        t = r["text"]; t = t if len(t) <= 4200 else t[:1500] + "\n[... middle left out ...]\n" + t[-2500:]; part.append(f"=== REPLY {i} ===\n{t}\n"); size += len(t)
        if size > 60000 or i == len(out) - 1:
            open(f"{d}/part_{f}.txt", "w").write("".join(part)); part, size, f = [], 0, f + 1
    print(b, "round", n, "; replies by prompt and by whether a program can vouch for them", N, "; to read", len(out), "in", f, "parts")


def passed(b, n):
    """Did round n pass, with the reader as it is now?"""
    f = CHECK.format(b, n); return os.path.exists(f) and all(r["passed"] == "1" and r["reader"] == readings(b) for r in csv.DictReader(open(f)))


def errors(Q, b, d):
    """One round: for every reply (prompt, can a program vouch for it, signed error, was it read otherwise). A long reply is shown to the readers without its middle; where they then
    disagree with us, somebody reads the whole reply first (again.txt, answers in again.json, again without our reading)."""
    J = json.load(open(d + "/who.json")); T = json.load(open(d + "/text.json")); H = {}; W = J["who"]
    if J["reader"] != readings(b):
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
            elif N[str(k)]:                                                                           # replies of this kind exist and nobody has read one: no pass
                bad = 1.0
        tot[p] = (bad, net, var); out.append([b, n, J["pool"], p, sum(N.values()), len(mine), sum(x[3] for x in mine), sum(abs(x[2]) for x in mine), round(100 * bad, 3), round(100 * net, 3)])
    dif, half = 100 * (tot["B"][1] - tot["A"][1]), 164.5 * math.sqrt(tot["A"][2] + tot["B"][2]); good = max(tot["A"][0], tot["B"][0]) <= .01 and abs(dif) + half < 1
    with open(CHECK.format(b, n), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["benchmark", "round", "pooled_with", "prompt", "replies", "read", "read_otherwise", "errors", "error_percent", "net_percent", "B_minus_A", "half_width_90", "passed", "reader"])
        w.writerows([r + [round(dif, 3), round(half, 3), int(good), readings(b)] for r in out])
    if show:
        print(open(CHECK.format(b, n)).read())
    return good


def may_grade(b):
    """The buying is closed, the second reading is over for everything bought and has passed here with the reader as it is now, every program, that of the tests included, is the frozen one, and the rules are at least a day old."""
    done = lambda x: rounds(x) and (passed(x, len(rounds(x))) or failures(x) >= 3)
    if any(not done(x) for x in bought(True)) or not passed(b, len(rounds(b))):
        sys.exit("the second reading has not been done for everything bought, or has not passed with the reader as it is now")
    frozen()
    if committed(RULES) >= time.strftime("%Y-%m-%d"):
        sys.exit("no result on the day the rules were frozen")


def grade(b):
    """One row for each reply: right by our reader, right by the official one, cut off. If only the key of a question changed, the same reply is also graded with the key of the other
    version. A second table says which reply stands for which question, version and prompt. The files stay in data/ and nothing is printed but counts."""
    may_grade(b)
    Q = O.load(); R = [r for r in replies() if r["id"].startswith(b)]; J, S = [], parts(pairs(Q, b)); other = {k3(x): k3(y) for s in S for p in s if p["label"] == "key" for x, y in (p["ids"], p["ids"][::-1])}
    G = O.gold_rows(Q, sorted({k3(r["id"]) for r in R} | set(other.values()))) if b == "bird" else {}
    for r in R:
        _, p, v, n = r["id"].split("|")[:4]; q = Q[b, v, n]; t = P.unthink(r["text"])
        r["reads"] = (ours(Q, r), (P.read_bird_old if p == "A" else P.read_bird_new)(r["text"]) if b == "bird" else (P.read_agi_old if p == "A" else P.read_agi_new)(t, q["part"])); r["key"] = (b, v, n)
    if b == "bird":
        J = sorted({(k, s) for r in R for k in (r["key"], other.get(r["key"])) if k for s in r["reads"]})     # the same query for the same question is run once
        with ProcessPoolExecutor(8) as ex:
            Z = dict(zip(J, ex.map(O.grade, [(Q[k]["db_id"], s, G[k]) for k, s in J], chunksize=16)))
        for j in [j for j in J if Z[j][1] == "time"]:                                                         # once more alone, so that no verdict hangs on how busy the computer was
            Z[j] = O.grade((Q[j[0]]["db_id"], j[1], G[j[0]]))
    with open(f"{DIR}/graded_{b}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["model", "id", "prompt", "version", "question", "second", "cut_off", "right", "right_official", "right_other_key", "right_other_key_official"])
        for r in R:
            _, p, v, n = r["id"].split("|")[:4]; cut = r["finish"] == "length"; ok = lambda k, s: int(not cut and bool(Z[k, s][0] if b == "bird" else s == Q[k]["label"])); o = other.get(r["key"])
            w.writerow([r["model"], r["id"], p, v, n, int(r["id"].endswith("|2")), int(cut)] + [ok(r["key"], s) for s in r["reads"]] + [ok(o, s) if o else "" for s in r["reads"]])
    with open(f"{DIR}/pairs_{b}.csv", "w", newline="") as f:                                                  # one row for each question of the old version; a cell without an id takes the reply of the identical text
        w = csv.writer(f); w.writerow(["part", "label", "block", "unit", "A_old", "B_new", "B_old", "A_new"])
        for n, s in enumerate(S):
            for p in s:
                i = {"_".join(x.split("|")[1:3]): x for x in p["ids"]}; w.writerow([n + 1, p["label"], p["part"], p["unit"]] + [i.get(c, "") for c in ("A_old", "B_new", "B_old", "A_new")])
    print(b, len(R), "replies graded")


# --- self-test ----------------------------------------------------------------------------------------------------------------------------------------
def selftest(only=None):
    """only: bird or agieval, to run the two long parts side by side."""
    global DIR, CHECK, SIZE, PLAIN, RULES, committed, DAY, BOUGHT
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import tempfile
    real_day, DAY = DAY, "no such file"; Q, seen, M = O.load(), [], {m["model"]: m for m in models()}
    B, A = pairs(Q, "bird"), pairs(Q, "agieval"); count = lambda P: dict(collections.Counter(p["label"] for p in P))
    assert count(B) == {"identical": 956, "prompt": 410, "key": 165} and count(A) == {"identical": 320, "prompt": 215, "key": 9, "removed": 38}, (count(B), count(A))
    assert sum(len(p["ids"]) for p in B) == 3882 and sum(len(p["ids"]) for p in A) == 1594 and all(len(set(p["ids"])) == len(p["ids"]) == {"identical": 2, "key": 2, "prompt": 4, "removed": 2}[p["label"]] for p in A + B)
    for P in (A, B):
        S = parts(P); assert S == parts(P) and sorted(i for s in S for p in s for i in p["ids"]) == sorted(i for p in P for i in p["ids"])
        for l in count(P):
            n = [sum(p["label"] == l for p in s) for s in S]; assert max(n) - min(n) <= 4, (l, n)
    assert sorted(m["max_tokens"] for m in M.values())[:5] == [4000, 5120, 5120, 8192, 16384]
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
        assert len(M) == 27 and len({m["family"] for m in M.values()}) == 17 and enough(M.values()) and len(who) == 10 and [len(x) for x in two] == [REPEAT // PARTS * 2] * PARTS and all(i[:-2] in {j for p in parts(A)[n] for j in p["ids"]} for n, x in enumerate(two) for i in x)
        assert {r["id"] for r in R} == ids | set(two[0]) and len(R) == 26 * len(ids) + (10 - gone) * len(two[0]) and all(r["thought"] == "x" and r["served"] == r["model"] for r in R), (len(R), len(ids))
        assert abs(O.spent[0] - paid()) < 1e-6 and abs(paid() - sum(r["cost"] for r in R)) < 1e-6
        n = len(seen); run("agieval", 400, url, "test", 2, 1); assert all(q["model"] == "openai/gpt-oss-20b" for q in seen[n:])                                     # nothing twice
        first = [q["messages"] for q in seen if q["model"] == "qwen/qwen4-35b-a3b"][:len(ids) // 2]; T = {json.dumps(v): i for i, v in prompts(Q, ids).items()}; first = [x for x in first if json.dumps(x) in T]; a = sum(T[json.dumps(x)].split("|")[1] == "A" for x in first)
        assert .3 < a / len(first) < .7, a                                                                                                                          # both prompts from the start
        keep = RULES, committed, BOUGHT; CHECK = d + "/check_{}_{}.csv"; RULES = d + "/rules.md"; S1 = {f: sha(f) for f in MUST}; S1["prompts"] = prompt_sum(); rules = lambda S: "".join(f"| `{h}` | `{f}` |\n" for f, h in S.items()); day = ["2026-01-01"]; committed = lambda f: day[0]; right = lambda i: Q[tuple(i.split("|")[x] for x in (0, 2, 3))]                          # from here on: replies whose reading and marks are known
        def refused(why, act):
            try:
                act()
            except SystemExit as e:
                assert why in str(e), e; return
            raise AssertionError(why)
        BOUGHT, full = d + "/bought.csv", DIR; refused("decide first", lambda: bought(False)); DIR = d + "/none"; buy(["bird"], 50, "x"); buy(["bird", "agieval"], 65, "x"); assert bought(False) == {"bird": 65, "agieval": 65}                 # free to change before the first answer
        DIR = full; refused("before the first answer", lambda: buy(["bird"], 50, "x")); buy(["agieval", "bird"], 70, "x"); assert bought(False)["bird"] == 70; refused("nothing asked yet for ['bird']", close); refused("nothing asked yet", lambda: close("bird")); refused("nothing asked yet", lambda: close("agieval", "x")); one = open(BOUGHT).read(); close("bird", "too few models"); assert bought(True) == {"agieval": 70}; refused("never asked", lambda: sample("bird")); open(BOUGHT, "w").write(one); refused("not closed yet", lambda: sample("agieval")); refused("not closed yet", lambda: may_grade("agieval"))
        DIR = d + "/none"; buy(["agieval", "bird"], 70, "x"); os.remove(BOUGHT); write_bought([{"benchmark": "agieval", "limit_usd": 9, "decided": "2026-01-01", "closed": "", "no_verdict": ""}]); DIR = full; close(); refused("is closed", lambda: buy(["agieval", "bird"], 90, "x")); refused("is closed", lambda: bought(False)); refused("was not bought", lambda: sample("bird")); assert bought(True) == {"agieval": 9}
        DAY = d + "/day.csv"; ask = {m["model"]: (float(m["usd_per_m_in"]), float(m["usd_per_m_out"])) for m in M.values()}; up = dict(ask); a, b, c, e = "openai/gpt-oss-20b", "nvidia/nemotron-3.5-lightning", "z-ai/glm-5.3-flash", "google/gemma-3-4b-it"
        up[a] = (ask[a][0] * 1.5, ask[a][1]); up[b] = (ask[b][0], ask[b][1] * 1.5); up[c] = None; up[e] = (0.0, 0.0); T0 = 1_800_000_000                       # a little dearer; too dear; gone; cheaper
        D = {r["model"]: r for r in prices(lambda m: up[m["model"]], T0)}; assert [D[x]["stays"] for x in (a, b, c, e)] == ["1", "0", "waits", "1"] and float(D[a]["usd_per_m_in"]) > ask[a][0] and float(D[e]["usd_per_m_in"]) == ask[e][0], D
        assert len(models()) == 25 and enough(models()) and next(m for m in models() if m["model"] == a)["usd_per_m_in"] == str(D[a]["usd_per_m_in"])
        up[b] = ask[b]; D = {r["model"]: r for r in prices(lambda m: up[m["model"]], T0 + 3600)}; assert D[b]["stays"] == "0" and D[c]["stays"] == "waits"          # who has left does not come back; one hour is not a day
        D = {r["model"]: r for r in prices(lambda m: up[m["model"]], T0 + 90000)}; assert D[c]["stays"] == "0" and D[c]["why"] == "provider gone" and len(models()) == 25
        os.remove(DAY); up[c] = None; prices(lambda m: up[m["model"]], T0); up[c] = ask[c]; D = {r["model"]: r for r in prices(lambda m: up[m["model"]], T0 + 90000)}; assert D[c]["stays"] == "1" and D[c]["gone_since"] == ""; DAY = "no such file"
        for b, S0 in (("agieval", A), ("bird", B)):
            if only and b != only:
                continue
            DIR = f"{d}/known_{b}"; os.makedirs(DIR); write_bought([{"benchmark": b, "limit_usd": 9, "decided": "2026-01-01", "closed": "2026-01-02", "no_verdict": "", "why": "x"}]); I = [i for p in S0 for i in p["ids"]]; SIZE, PLAIN, coin = {b: 150}, {b: 150}, random.Random(5); open(RULES, "w").write(rules(S1))
            with open(DIR + "/nvidia__nemotron-3.5-lightning.jsonl", "w", encoding="utf-8") as f:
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
            f1, keep_file = CHECK.format(b, 1), open(CHECK.format(b, 1)).read(); mine = readings(b)
            refused("repair it first", lambda: sample(b)); open(f1, "w").write(keep_file.replace(mine, "0" * 64))                                        # drawing again until it passes is not possible; after a repair it is
            sample(b); W2 = json.load(open(f"{DIR}/blind_{b}_2/who.json"))["who"]; X = json.load(open(f"{DIR}/blind_{b}_2/text.json")); assert not {w["id"] for w in W} & {w["id"] for w in W2} and len(W2) == 600, len(W2)      # other replies
            truth = {str(n): ours(Q, dict(w, text=t)) for n, (w, t) in enumerate(zip(W2, X))}; json.dump(truth, open(f"{DIR}/blind_{b}_2/read_0.json", "w"))
            if b == "agieval":                                                                        # only the width fails: once, a second sample is judged together with the first; then never again without a repair
                SIZE, PLAIN = {b: 40}, {b: 40}; full = DIR; DIR = d + "/narrow"; os.makedirs(DIR); open(DIR + "/nvidia__nemotron-3.5-lightning.jsonl", "w").write(open(full + "/nvidia__nemotron-3.5-lightning.jsonl").read()); cf = CHECK; CHECK = d + "/narrow_{}_{}.csv"
                for m in (1, 2):
                    sample(b); D = f"{DIR}/blind_{b}_{m}"; J = json.load(open(D + "/who.json")); assert J["pool"] == m - 1
                    for x in range(1, m + 1):                                                         # a reader repaired after a sample was drawn is not judged on it, nor on the round it is pooled with
                        w = f"{DIR}/blind_{b}_{x}/who.json"; w0 = open(w).read(); open(w, "w").write(w0.replace(mine, "0" * 64)); json.dump({str(i): "" for i in range(len(J["who"]))}, open(D + "/read_0.json", "w")) if x == 1 else None
                        refused("changed after this sample", lambda: check(b, False)); open(w, "w").write(w0)
                    json.dump({str(i): ours(Q, dict(w, text=t)) for i, (w, t) in enumerate(zip(J["who"], json.load(open(D + "/text.json"))))}, open(D + "/read_0.json", "w")); assert not check(b, False)
                assert [r["read"] for r in csv.DictReader(open(CHECK.format(b, 2)))] == ["160", "160"]; refused("repair it first", lambda: sample(b)); open(CHECK.format(b, 3), "w").write(open(CHECK.format(b, 2)).read().replace(mine, "0" * 64)); os.makedirs(f"{DIR}/blind_{b}_3")
                refused("three rounds", lambda: sample(b)); f = CHECK.format(b, 1); t = open(f).read(); os.remove(f); refused("earlier round is missing", lambda: failures(b)); open(f, "w").write(t)
                DIR, CHECK, SIZE, PLAIN = d + "/tiny", d + "/tiny_{}_{}.csv", {b: 60}, {b: 60}; os.makedirs(DIR); open(DIR + "/nvidia__nemotron-3.5-lightning.jsonl", "w").write("".join(open(full + "/nvidia__nemotron-3.5-lightning.jsonl").readlines()[:60]))
                for m in (1, 2):                                                                      # everything is read and fails; then nothing is left to read, and that does not pass
                    sample(b); D = f"{DIR}/blind_{b}_{m}"; J = json.load(open(D + "/who.json"))["who"]; assert bool(J) == (m == 1); json.dump({str(i): "" for i in range(len(J))}, open(D + "/read_0.json", "w")); assert not check(b, False)
                    f = CHECK.format(b, m); t = open(f).read(); open(f, "w").write(t.replace(readings(b), "0" * 64)) if m == 1 else None
                one = open(BOUGHT).read(); refused("everything bought", lambda: may_grade(b)); drop(b, "no repair"); refused("not been done", lambda: may_grade(b)); refused("never asked", lambda: sample(b)); refused("cannot be given up", lambda: drop(b, "again")); open(BOUGHT, "w").write(one)
                DIR, CHECK, SIZE, PLAIN = full, cf, {b: 150}, {b: 150}
                D = f"{DIR}/blind_{b}_2"; T0 = open(D + "/text.json").read(); X0 = json.loads(T0); i = next(i for i, w in enumerate(W2) if truth[str(i)] == right(w["id"])["label"]); X0[i] = "长" * 5000 + "\n" + X0[i]; json.dump(X0, open(D + "/text.json", "w"))
                json.dump(dict(truth, **{str(i): ""}), open(D + "/read_0.json", "w")); refused("read whole first", lambda: check(b, False)); assert X0[i] in open(D + "/again.txt").read(); json.dump({str(i): truth[str(i)]}, open(D + "/again.json", "w"))      # a long reply is read whole before it counts
            assert check(b, False); z = list(csv.DictReader(open(CHECK.format(b, 2)))); assert all(r["errors"] == "0" and r["B_minus_A"] == "0.0" and r["passed"] == "1" for r in z), z                 # the same reading passes
            for t in ("", "The programs will be written later.\n", rules({f: h for f, h in S1.items() if f != "R/own_tests.R"}), rules(dict(S1, **{"R/revision_measures.R": "0" * 64}))):
                open(RULES, "w").write(t); refused("is not the file that was frozen", lambda: grade(b))   # nothing, only words, the tests are missing, another program
            open(RULES, "w").write(rules(S1)); day[0] = time.strftime("%Y-%m-%d"); refused("day the rules", lambda: grade(b)); day[0] = "2026-01-01"                         # not on the day of the freeze
            keep_file = open(CHECK.format(b, 2)).read(); open(CHECK.format(b, 2), "w").write(keep_file.replace(mine, "0" * 64)); refused("reader as it is now", lambda: grade(b)); open(CHECK.format(b, 2), "w").write(keep_file)      # not with another reader
            one = open(BOUGHT).read(); x = "bird" if b == "agieval" else "agieval"; open(BOUGHT, "a").write(f"{x},9,2026-01-01,2026-01-02,,x\n"); refused("everything bought", lambda: grade(b))      # the other benchmark has not been read
            bad = [CHECK.format(x, i) for i in (7, 8, 9)]; os.makedirs(f"{DIR}/blind_{x}_9")
            for n, f in enumerate(bad):
                refused("everything bought", lambda: may_grade(b)); open(f, "w").write(open(CHECK.format(b, 2)).read().replace(",1," + mine, ",0," + mine))
            may_grade(b); [os.remove(f) for f in bad]; open(BOUGHT, "w").write(one)      # it has failed three times: no verdict there, and this one goes on
            grade(b); z = list(csv.DictReader(open(f"{DIR}/graded_{b}.csv")))
            pr = list(csv.DictReader(open(f"{DIR}/pairs_{b}.csv"))); by = {r["id"]: r for r in z}; assert collections.Counter(p["label"] for p in pr) == count(S0) and {x for p in pr for x in (p["A_old"], p["B_new"], p["B_old"], p["A_new"]) if x} == set(by) and {p["part"] for p in pr} == {str(n + 1) for n in range(PARTS)} and len({p["unit"] for p in pr}) == {"bird": 11, "agieval": 548}[b]
            assert all(p["A_old"].split("|")[1:3] == ["A", "old"] and (not p["B_new"] or p["B_new"].split("|")[1:3] == ["B", "new"]) and bool(p["B_old"]) == (p["label"] in ("prompt", "removed")) and bool(p["A_new"]) == (p["label"] == "prompt") for p in pr)
            K = {x for p in pr if p["label"] == "key" for x in (p["A_old"], p["B_new"])}; assert all((r["right_other_key"] != "") == (r["id"] in K) for r in z); G = O.gold_rows(Q, [k3(x) for x in K]) if b == "bird" else {}                       # the key of the other version
            for p in pr:
                if p["label"] == "key":
                    for x, y in ((p["A_old"], p["B_new"]), (p["B_new"], p["A_old"])):
                        r0 = by[x]; same = G[k3(x)] == G[k3(y)] if b == "bird" else Q[k3(x)]["label"] == Q[k3(y)]["label"]; assert not (r0["right"] == "1" and (r0["right_other_key"] == "1") != same) and not (r0["right"] == "0" and r0["right_other_key"] == "1" and same), r0
            assert len(z) == len(I) and all(r["right"] == str(int(n % 3 > 0 and n % 10 != 9)) for n, r in enumerate(z)), [(n, r) for n, r in enumerate(z) if r["right"] != str(int(n % 3 > 0 and n % 10 != 9))][:3]
            if b == "bird":                                                                           # a repair for the other benchmark that changes readings here, twice: read again each time, and only failed rounds count
                for m in (3, 4):
                    f = CHECK.format(b, m - 1); t = open(f).read(); open(f, "w").write(t.replace(mine, "0" * 64)); refused("reader as it is now", lambda: may_grade(b)); sample(b); D = f"{DIR}/blind_{b}_{m}"
                    json.dump({str(i): ours(Q, dict(w, text=t)) for i, (w, t) in enumerate(zip(json.load(open(D + "/who.json"))["who"], json.load(open(D + "/text.json"))))}, open(D + "/read_0.json", "w")); assert check(b, False) and failures(b) == 1; may_grade(b)
        text = rules(S1); open(RULES, "w").write(text); frozen()                                 # the frozen files pass, any change does not
        for f in S1:
            open(RULES, "w").write(text.replace(S1[f], "0" * 64))
            try:
                frozen(); raise AssertionError(f"{f} may change")
            except SystemExit as e:
                assert "frozen" in str(e)
        RULES, committed, BOUGHT = keep; DAY = "no such file"
        DIR = d + "/small"; run("agieval", .1, url, "test", 2, 1); assert O.stop.is_set() and paid() <= .1 and 0 < len(replies()) < len(R), (O.stop.is_set(), paid(), len(replies()), len(R))                         # the limit holds
        trick[0] = "nvidia/nemotron-3.5-lightning"; DIR = d + "/dear"; run("agieval", 400, url, "test", 2, 1); assert O.stop.is_set() and len(replies()) < len(R)                    # a price that has changed stops the run
    assert all(q["provider"]["max_price"] == {"prompt": float(M[q["model"]]["usd_per_m_in"]), "completion": float(M[q["model"]]["usd_per_m_out"])} and q["provider"]["allow_fallbacks"] is False and q["temperature"] == 0 and q["max_tokens"] == M[q["model"]]["max_tokens"] for q in seen)
    DAY = real_day
    if not os.path.exists(RULES):
        try:
            run("agieval", 1); raise AssertionError("started without frozen rules")
        except SystemExit as e:
            assert "not frozen" in str(e)
    print("SELFTEST PASS")


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda n: a[a.index(n) + 1] if n in a else sys.exit(f"{n} is missing")
    {"plan": plan, "state": state, "selftest": lambda: selftest(a[1] if len(a) > 1 else None), "prices": prices, "buy": lambda: buy(opt("--benchmarks").split(","), float(opt("--limit")), opt("--why")), "drop": lambda: drop(opt("--benchmark"), opt("--why")), "close": lambda: close(*((opt("--never"), opt("--why")) if "--never" in a else ())), "run": lambda: run(opt("--benchmark"), float(opt("--limit"))), "try": lambda: trial(float(opt("--limit"))), "sample": lambda: sample(opt("--benchmark")),
     "check": lambda: check(opt("--benchmark")), "grade": lambda: grade(opt("--benchmark")), "sums": lambda: print("".join(f"| `{h}` | `{f}` |\n" for f, h in [(f, sha(f)) for f in MUST] + [("prompts", prompt_sum())]))}[a[0]]()
