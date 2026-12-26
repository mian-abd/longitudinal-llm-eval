"""Get one model's MMLU-Pro answers from the second Open LLM Leaderboard archive.

Usage: .venv/bin/python python/fetch_v2_mmlu_pro.py ORG/MODEL [RUN]

The archive is gated: accept its terms on Hugging Face, then `hf auth login`.
RUN defaults to the one chosen in results/shared_models_runs.csv (or, for study C,
results/template_models.csv), which reproduces the published score. The file is about 330 MB, mostly repeated prompts, and is
deleted after reading. Every record is checked (id, question, options and their
order, answer) against the MMLU-Pro releases on disk; one release must fit with no
mismatch at all. The recorded result is also checked against the option scores.
Output: data/runs/mmlu_pro/ORG__MODEL__RUN.csv.gz with one row per question:
question_id, category, n_options, correct, pred, tied, lp_A..lp_J. `tied` means the
top option score was shared; the leaderboard then took the first such option.
Run settings go to data/runs/mmlu_pro/ORG__MODEL__RUN.json.
"""
import csv, glob, gzip, hashlib, json, os, shutil, sys
from collections import Counter, defaultdict

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download
from huggingface_hub.errors import EntryNotFoundError

LETTERS = "ABCDEFGHIJ"
TASK = "leaderboard_mmlu_pro"


def prompt(r):
    return r["question"] + "\n" + "".join(
        f"{l}. {o}\n" for l, o in zip(LETTERS, r["options"])) + "Answer:"


def squash(s):
    return "".join(s.split())


def releases():
    for d in sorted(glob.glob("data/items/mmlu_pro_versions/*")):
        t = pq.read_table(glob.glob(d + "/data/test*.parquet")[0]).to_pylist()
        yield os.path.basename(d), {r["question_id"]: (r["question"], r["options"], r["answer"]) for r in t}


def main(model, run=None):
    name = model.replace("/", "__")
    repo, raw = f"open-llm-leaderboard/{name}-details", f"data/runs/raw_v2/{name}"
    get = lambda f: hf_hub_download(repo, f"{name}/{f}", repo_type="dataset", local_dir=raw)
    chosen = {r["model"]: r for r in csv.DictReader(open("results/shared_models_runs.csv"))}.get(model)
    if chosen is None:                                     # study C: models run through a chat template
        r = {r["model"]: r for r in csv.DictReader(open("results/template_models.csv"))}[model]
        chosen = dict(run=r["pro_run"], published=r["mmlu_pro"], release=None)
    default = run is None
    run = run or chosen["run"]
    j = json.load(open(get(f"results_{run}.json")))
    try:
        path = get(f"samples_{TASK}_{run}.jsonl")          # name used from July 2024
    except EntryNotFoundError:
        path = get(f"samples_{TASK}_{run}.json")

    out, docs, bad, ties, template = [], {}, Counter(), 0, bool(j.get("chat_template"))
    shots, count = defaultdict(Counter), Counter()
    for line in open(path, encoding="utf-8"):
        a = json.loads(line)
        d, n = a["doc"], len(a["doc"]["options"])
        docs[d["question_id"]] = (d["question"], d["options"], d["answer"])
        args = [a["arguments"][f"gen_args_{i}"] for i in range(len(a["arguments"]))]
        full, end = args[0]["arg_0"], prompt(d)
        bad["target"] += a["target"] != d["answer"]
        bad["prompt"] += any(x["arg_0"] != full for x in args)
        if template:      # the template wraps the question and may trim spaces; nothing long may follow it
            whole, part = squash(full), squash(end)
            at = whole.rfind(part)
            bad["prompt"] += at < 0 or len(whole) - at - len(part) > 200
        else:
            bad["prompt"] += not full.endswith(end)
        bad["choices"] += [x["arg_1"].strip() for x in args] != list(LETTERS[:n])
        before = full[:full.rfind(d["question"].strip())] if template else full[:-len(end)]
        shots[d["category"]][hashlib.sha256(before.encode()).hexdigest()[:8]] += 1
        count[before.count("\nAnswer:")] += 1
        lp = [float(x[0]) for x in a["filtered_resps"]]
        pred, ok = max(range(n), key=lp.__getitem__), int(a["acc"])
        tied = lp.count(max(lp)) > 1
        ties += tied
        bad["result"] += ok != (LETTERS[pred] == d["answer"])
        out.append([d["question_id"], d["category"], n, ok, LETTERS[pred], int(tied),
                    *lp, *[""] * (10 - n)])
    fits = [i for i, r in releases() if r == docs]
    score, reported = 100 * sum(o[3] for o in out) / len(out), 100 * j["results"][TASK]["acc,none"]
    blocks = {h for c in shots.values() for h in c}
    print(f"{model} {run}: score {score:.3f}, published {chosen['published']}, {len(out)} questions, "
          f"release {fits[0] if fits else 'NONE FITS'}, {ties} tied, problems {dict(+bad)}, "
          f"examples per prompt {dict(count)}, distinct example blocks {len(blocks)}")
    assert len(out) == len(docs) == 12032 and not sum(bad.values()) and fits
    assert abs(score - reported) < 0.001
    assert not default or (chosen["release"] in (*fits, None) and abs(score - float(chosen["published"])) < 0.01)
    os.makedirs("data/runs/mmlu_pro", exist_ok=True)
    dest = f"data/runs/mmlu_pro/{name}__{run}"
    with gzip.open(dest + ".csv.gz", "wt", newline="") as g:
        w = csv.writer(g)
        w.writerow(["question_id", "category", "n_options", "correct", "pred", "tied",
                    *("lp_" + l for l in LETTERS)])
        w.writerows(sorted(out))
    keep = {k: j.get(k) for k in ("model_name", "git_hash", "transformers_version", "date",
                                  "chat_template", "system_instruction")}
    keep.update(config=j["config"], task=j["configs"][TASK], score=score, release=fits[0], tied=ties,
                example_blocks=sorted(blocks))
    json.dump(keep, open(dest + ".json", "w"), indent=1)
    shutil.rmtree(raw)
    print("PASS")


if __name__ == "__main__":
    main(*sys.argv[1:3])
