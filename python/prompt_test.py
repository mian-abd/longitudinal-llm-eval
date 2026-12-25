"""Does the prompt difference affect 4-option and 10-option questions equally? (log Q-003)

Usage: .venv-lm/bin/python python/prompt_test.py ORG/MODEL [N_O]

Runs one model from data/models on this Mac. Both prompts are rebuilt exactly as the two
leaderboards wrote them and checked against archived ones (data/runs/prompt_samples).
Every O question is asked with its 4 MMLU options and its 10 MMLU-Pro options, every U
question once, each under both prompts. The answer is the most likely option letter.
Output: data/runs/prompt_test/ORG__MODEL.csv with IDs, options scored and correctness only.
"""
import copy, csv, gzip, json, os, random, sys, time
from collections import defaultdict

import pyarrow.parquet as pq
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

L = "ABCDEFGHIJ"
PRO = "data/items/mmlu_pro_versions/241199e1/data/"


def form(q, options):
    return q + "\n" + "".join(f"{l}. {o}\n" for l, o in zip(L, options)) + "Answer:"


def prompts():
    dev = defaultdict(list)
    for r in map(json.loads, open("data/items/mmlu_dev.jsonl")):
        dev[r["subject"]].append(r)
    mmlu = {s: f"The following are multiple choice questions (with answers) about {s.replace('_', ' ')}.\n\n"
            + "".join(form(r["question"].strip(), r["choices"]) + f" {L[r['answer']]}\n\n" for r in rs)
            for s, rs in dev.items()}
    val = pq.read_table(PRO + "validation-00000-of-00001.parquet").to_pylist()
    pro = "".join(form(r["question"], r["options"]) + f" {r['answer']}\n\n" for r in val if r["category"] == "math")
    a = json.load(open("data/runs/prompt_samples/v2.json"))
    assert a["arguments"]["gen_args_0"]["arg_0"] == pro + form(a["doc"]["question"], a["doc"]["options"])
    for s in ("philosophy", "high_school_macroeconomics"):
        a = json.load(open(f"data/runs/prompt_samples/v1_{s}.json"))[0]
        assert a["full_prompt"] == mmlu[s] + a["example"], s
    return mmlu, pro


def main(name, n_o=1500):
    mmlu, pro = prompts()
    old = {r["row_idx"]: r for r in map(json.loads, open("data/items/mmlu_test.jsonl"))}
    new = {r["question_id"]: r for r in pq.read_table(PRO + "test-00000-of-00001.parquet").to_pylist()}
    ids = {int(r["pro_id"]): int(r["mmlu_id"].split(":")[1]) for r in csv.DictReader(open("results/mmlu_pro_item_map.csv"))
           if r["mmlu_id"].startswith("test:")}
    grp = defaultdict(list)
    for r in csv.DictReader(open("results/anchor_shift_questions.csv")):
        grp[r["group"]].append(int(r["pro_id"]))
    pick = [(q, "U") for q in sorted(grp["U"])] + [(q, "O") for q in random.Random(20261225).sample(sorted(grp["O"]), n_o)]
    jobs = defaultdict(list)                           # prompt text -> questions
    for q, g in pick:
        a, b = old[ids[q]], new[q]
        for p, pre in (("mmlu", mmlu[a["subject"]]), ("pro", pro)):
            jobs[p, pre].append((q, g, 4, form(a["question"].strip(), a["choices"]), a["answer"]))
            if g == "O":
                jobs[p, pre].append((q, g, 10, form(b["question"], b["options"]), L.index(b["answer"])))
    path = "data/models/" + name.replace("/", "__")
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float16).to("mps").eval()   # closer to float32 than bfloat16
    enc = lambda s: tok(s, add_special_tokens=False)["input_ids"]
    letters = [enc("Answer: " + l)[-1] for l in L]
    assert len(set(letters)) == 10 and all(len(enc("Answer: " + l)) == len(enc("Answer:")) + 1 for l in L)
    out, t0 = [], time.time()
    with torch.inference_mode():
        for (p, pre), qs in jobs.items():
            head, ids_ = enc(pre), [enc(pre + x[3]) for x in qs]
            k = min(next((i for i, (u, v) in enumerate(zip(head, z)) if u != v), len(head)) for z in ids_)
            cache = model(torch.tensor([head[:k]], device="mps"), use_cache=True).past_key_values
            order = sorted(range(len(qs)), key=lambda i: len(ids_[i]))
            i = 0
            while i < len(order):
                size = max(1, min(24, 9000 // len(ids_[order[min(i + 23, len(order) - 1)]])))   # memory cap
                part = order[i:i + size]; i += size
                rest = [ids_[j][k:] for j in part]; w = -(-max(map(len, rest)) // 32) * 32
                x = torch.tensor([r + [0] * (w - len(r)) for r in rest], device="mps")
                mask = torch.tensor([[1] * (k + len(r)) + [0] * (w - len(r)) for r in rest], device="mps")
                c = copy.deepcopy(cache); c.batch_repeat_interleave(len(part))
                h = model.model(input_ids=x, attention_mask=mask, past_key_values=c, use_cache=True).last_hidden_state
                last = h[torch.arange(len(part)), torch.tensor([len(r) - 1 for r in rest], device="mps")]
                if torch.mps.driver_allocated_memory() > 9e9:
                    torch.mps.empty_cache()
                lp = torch.log_softmax(model.lm_head(last).float(), -1)[:, letters].cpu()
                for j, s in zip(part, lp):
                    q, g, n, _, ans = qs[j]
                    s = s[:len(new[q]["options"]) if n == 10 else 4]
                    out.append([q, g, p, n, int(s.argmax() == ans), L[int(s.argmax())], *(round(float(v), 4) for v in s)])
            torch.mps.empty_cache()
    os.makedirs("data/runs/prompt_test", exist_ok=True)
    with open(f"data/runs/prompt_test/{name.replace('/', '__')}.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["pro_id", "group", "prompt", "options", "correct", "pred", *("lp_" + l for l in L)])
        w.writerows([*r, *[""] * (16 - len(r))] for r in sorted(out))
    # Check against the archived runs for the two combinations the leaderboards ran.
    f1 = {r["model"]: r["run"] for r in csv.DictReader(open("results/shared_models_mmlu_runs.csv"))}[name]
    f2 = {r["model"]: r["run"] for r in csv.DictReader(open("results/shared_models_runs.csv"))}[name]
    rd = lambda t, r, key: {int(z[key]): z for z in csv.DictReader(gzip.open(f"data/runs/{t}/{name.replace('/', '__')}__{r}.csv.gz", "rt"))}
    v1, v2 = rd("mmlu", f1, "row_idx"), rd("mmlu_pro", f2, "question_id")
    for label, want, ref in (("MMLU prompt, 4 options", ("mmlu", 4), lambda q: v1[ids[q]]), ("MMLU-Pro prompt, 10 options", ("pro", 10), lambda q: v2[q])):
        z = [(r, ref(r[0])) for r in out if (r[2], r[3]) == want]
        d = sorted(max(abs(float(a["lp_" + l]) - v) for l, v in zip(L, r[6:])) for r, a in z)
        print(f"{name} {label}: {len(z)} questions, same pick {100 * sum(r[5] == a['pred'] for r, a in z) / len(z):.1f}%, "
              f"accuracy {100 * sum(r[4] for r, _ in z) / len(z):.1f} here, {100 * sum(int(a['correct']) for _, a in z) / len(z):.1f} archived, "
              f"median score difference {d[len(d) // 2]:.3f}")
    print(f"{len(out)} answers in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1], *map(int, sys.argv[2:3]))
